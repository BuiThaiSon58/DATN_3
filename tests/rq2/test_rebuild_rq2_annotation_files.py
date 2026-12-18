"""Read-only reconstruction tests. No new semantic annotation or experiments."""
import copy
import json
import subprocess
import sys
import unittest
from collections import Counter

from experiments.rq2.annotation.support.rebuild_rq2_annotation_files import (NAMES, SUPPORT, build, check, grouped_jsonl,
                                         merge_review_note, remove_decision_fields, sources)
from experiments.rq2.annotation.validation.validate_rq2_annotation import ROOT, load


class ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = sources()
        cls.rows = build(*cls.source)

    def test_population_and_unique_keys(self):
        work = self.rows['blinded_worklist.jsonl']
        keys = {(r['query_id'], r['required_unit']['unit_id'], r['chunk_id']) for r in work}
        self.assertEqual(len(work), 4650)
        self.assertEqual(len(keys), 4650)
        self.assertEqual(set(Counter((r['query_id'], r['required_unit']['unit_id']) for r in work).values()), {30})

    def test_text_context_and_display_ids_not_changed(self):
        by_candidate = {(q['query_id'], c['display_id']): c for q in self.source[1]['queries'] for c in q['candidates']}
        for row in self.rows['blinded_worklist.jsonl']:
            original = by_candidate[(row['query_id'], row['display_id'])]
            for field in ('chunk_id', 'text', 'source_file', 'context'):
                self.assertEqual(row[field], original[field])

    def test_missing_pair_labels_not_guessed(self):
        rows = self.rows['pair_support_review.jsonl']
        self.assertEqual(len(rows), 4650)
        self.assertTrue(all(r['proposed_label'] is None and r['support_type'] is None for r in rows))
        self.assertEqual(sum(bool(r['support_reason']) for r in rows), 185)
        self.assertEqual(sum(r['suggested_singleton_support'] for r in rows), 81)

    def test_original_notes_and_selections_preserved(self):
        drafts = {(r['query_id'], r['unit_id']): r for r in self.rows['unit_support_draft.jsonl']}
        evidence = {q['query_id']: {c['display_id']: c['chunk_id'] for c in q['candidates']} for q in self.source[1]['queries']}
        for query in self.source[0]['queries']:
            for unit in query['units']:
                row = drafts[(query['query_id'], unit['unit_id'])]
                self.assertTrue(row['review_note'].startswith(unit['note']))
                for question in unit['questions']:
                    note = question.get('human_note', question.get('human_decision'))
                    if note:
                        self.assertIn(note, row['review_note'])
                self.assertEqual(row['support_sets'], [[evidence[query['query_id']][c] for c in group] for group in unit['suggested_support_sets']])
                if unit['support_sets'] is None:
                    self.assertIsNone(row['human_support_sets'])

    def test_q017_ocr_note_and_sum_not_promoted(self):
        app = next(r for r in self.rows['inference_audit.json'] if r['query_id'] == 'Q017')
        self.assertEqual(app['rule_version'], '1.1')
        self.assertFalse(app['included_in_draft_support_sets'])
        unit = next(r for r in self.rows['unit_support_draft.jsonl'] if r['query_id'] == 'Q017')
        self.assertEqual(unit['support_sets'], [])
        self.assertIn('55.557.246.173.846', unit['review_note'])
        self.assertIn('chưa duyệt nhãn hỗ trợ', unit['review_note'])

    def test_build_never_emits_removed_decision_field(self):
        for name in ('needs_review.jsonl', 'inference_audit.json'):
            self.assertTrue(all('human_decision' not in row for row in self.rows[name]))

    def test_note_merge_preserves_existing_and_is_idempotent(self):
        self.assertEqual(merge_review_note('Existing choice.', 'OCR result.'), 'Existing choice.\n\nOCR result.')
        self.assertEqual(merge_review_note('Existing choice.\n\nOCR result.', 'OCR result.'), 'Existing choice.\n\nOCR result.')

    def test_remove_fields_does_not_close_issues_or_approve_units(self):
        issues = [{'query_id': 'Q', 'unit_id': 'U', 'issue': 'Still uncertain', 'human_decision': 'OCR checked only.'}]
        apps = [{'query_id': 'Q', 'unit_id': 'U', 'expression': 'a+b', 'human_decision': None}]
        units = [{'query_id': 'Q', 'unit_id': 'U', 'review_note': 'Previous note.', 'support_sets': [], 'human_support_sets': None}]
        original = copy.deepcopy((issues, apps, units))
        cleaned, applications, updated = remove_decision_fields(issues, apps, units)
        self.assertEqual((issues, apps, units), original)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned[0]['issue'], 'Still uncertain')
        self.assertNotIn('human_decision', cleaned[0])
        self.assertNotIn('human_decision', applications[0])
        self.assertEqual(applications[0]['expression'], 'a+b')
        self.assertIn('OCR checked only.', updated[0]['review_note'])
        self.assertEqual(updated[0]['support_sets'], [])
        self.assertIsNone(updated[0]['human_support_sets'])

    def test_validator_rejects_reintroduced_decision_field(self):
        for name in ('needs_review.jsonl', 'inference_audit.json'):
            rows = copy.deepcopy(self.rows)
            rows[name][0]['human_decision'] = None
            with self.assertRaisesRegex(ValueError, 'human_decision was removed'):
                check(rows)

    def test_validator_accepts_open_issues_without_decision_fields(self):
        self.assertEqual(check(copy.deepcopy(self.rows))['needs_review.jsonl'], 123)

    def test_validator_detects_lost_q017_ocr_note(self):
        rows = copy.deepcopy(self.rows)
        next(u for u in rows['unit_support_draft.jsonl'] if u['query_id'] == 'Q017')['review_note'] = ''
        with self.assertRaisesRegex(ValueError, 'Missing Q017 OCR note'):
            check(rows)

    def test_rules_and_applications(self):
        self.assertEqual(len(self.rows['inference_rules.jsonl']), 7)
        self.assertEqual(self.rows['inference_rules.jsonl'], self.source[3]['rules'])
        self.assertEqual(len(self.rows['inference_audit.json']), 15)
        self.assertIn(
            ('BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES', '1.0'),
            {(r['rule_id'], r['rule_version']) for r in self.rows['inference_rules.jsonl']},
        )
        actual_apps = load(SUPPORT / 'inference_audit.json')
        self.assertEqual(len(actual_apps), 17)
        self.assertEqual(
            {a['application_id'] for a in actual_apps if a['query_id'] == 'Q026'},
            {'APPLICATION_Q026_U1_C27', 'APPLICATION_Q026_U2_C27'},
        )
        self.assertNotIn(('SUM_COMPONENTS_TO_UNIT_TOTAL', '1.0'), {(r['rule_id'], r['rule_version']) for r in self.rows['inference_rules.jsonl']})

    def test_blank_lines_only_between_queries(self):
        for name in ('blinded_worklist.jsonl', 'pair_support_review.jsonl', 'unit_support_draft.jsonl', 'needs_review.jsonl'):
            text = grouped_jsonl(self.rows[name])
            self.assertEqual(text.count('\n\n'), len({r['query_id'] for r in self.rows[name]}) - 1)
            self.assertEqual([json.loads(line) for line in text.splitlines() if line.strip()], self.rows[name])

    def test_written_files(self):
        counts = check()
        self.assertEqual(counts['blinded_worklist.jsonl'], 4650)
        self.assertTrue(all((SUPPORT / name).is_file() for name in NAMES))

    def test_rebuild_refuses_overwrite_and_preserves_files(self):
        before = {name: (SUPPORT / name).read_bytes() for name in NAMES}
        result = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'experiments.rq2.annotation.support.rebuild_rq2_annotation_files'],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Refusing to overwrite', result.stderr)
        self.assertEqual(before, {name: (SUPPORT / name).read_bytes() for name in NAMES})


if __name__ == '__main__':
    unittest.main()
