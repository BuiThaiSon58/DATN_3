"""Synthetic checks and read-only checks of the current annotation layout."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from experiments.rq2.annotation.validation.validate_rq2_annotation import BASE, ROOT, RULES, SUPPORT, load, validate


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.requirements = [{'query_id': 'Q', 'query_text': 'Synthetic question',
                              'required_evidence_units': [{'unit_id': 'U1', 'unit_type': 'NUMERIC_FACT', 'description': 'Synthetic unit'}]}]
        self.unit = dict(self.requirements[0]['required_evidence_units'][0], support_sets=None, note='',
                         suggested_support_sets=[['C01']], combination_proposals=[])
        self.form = {'queries': [{'query_id': 'Q', 'query_text': 'Synthetic question', 'units': [self.unit]}]}
        self.evidence = {'queries': [{'query_id': 'Q', 'candidates': [
            {'display_id': f'C{i:02}', 'chunk_id': f'chunk_{i}'} for i in range(1, 31)]}]}
        self.pool = [{'query_id': 'Q', 'candidates': copy.deepcopy(self.evidence['queries'][0]['candidates'])}]
        self.rules = {'rules': [{'rule_id': 'RULE', 'rule_version': '1.1', 'expression': 'a+b',
                                 'applicability_conditions': ['Synthetic condition'], 'usage_scope': ['UNIT_DERIVATION']} ]}

    def check(self):
        return validate(self.form, self.evidence, self.rules, self.requirements, self.pool)

    def test_unfilled_is_valid_not_approved(self):
        self.assertEqual(self.check()['filled_units'], 0)
        self.assertIsNone(self.unit['support_sets'])

    def test_confirmed_empty_sets_are_distinct(self):
        self.unit['support_sets'] = []
        self.assertEqual(self.check()['filled_units'], 1)

    def test_and_or_groups(self):
        self.unit['support_sets'] = [['C01'], ['C02', 'C03']]
        self.assertEqual(self.check()['filled_units'], 1)

    def test_unknown_candidate_rejected(self):
        self.unit['support_sets'] = [['C31']]
        with self.assertRaisesRegex(ValueError, 'unknown candidate'):
            self.check()

    def test_repeated_candidate_rejected(self):
        self.unit['support_sets'] = [['C01', 'C01']]
        with self.assertRaisesRegex(ValueError, 'repeated candidate'):
            self.check()

    def test_empty_group_rejected(self):
        self.unit['support_sets'] = [[]]
        with self.assertRaisesRegex(ValueError, 'empty group'):
            self.check()

    def test_superset_rejected(self):
        self.unit['support_sets'] = [['C01', 'C02'], ['C01']]
        with self.assertRaisesRegex(ValueError, 'non-minimal'):
            self.check()

    def test_workflow_fields_rejected(self):
        self.unit['annotation_status'] = 'TEST_ONLY'
        with self.assertRaisesRegex(ValueError, 'workflow'):
            self.check()

    def test_requirement_change_rejected(self):
        self.unit['description'] = 'Changed'
        with self.assertRaisesRegex(ValueError, 'Requirement changed'):
            self.check()

    def test_frozen_pool_change_rejected(self):
        self.evidence['queries'][0]['candidates'][0]['chunk_id'] = 'outside_pool'
        with self.assertRaisesRegex(ValueError, 'pool membership'):
            self.check()

    def test_duplicate_display_rejected(self):
        self.evidence['queries'][0]['candidates'][1]['display_id'] = 'C01'
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.check()

    def test_unknown_rule_version_rejected(self):
        self.unit['combination_proposals'] = [{'candidates': ['C01'], 'rule_id': 'RULE', 'rule_version': '1.0'}]
        with self.assertRaisesRegex(ValueError, 'unknown rule version'):
            self.check()

    def test_answer_rule_cannot_derive_unit(self):
        self.rules['rules'][0]['usage_scope'] = ['ANSWER_COMPOSITION']
        self.unit['combination_proposals'] = [{'candidates': ['C01'], 'rule_id': 'RULE', 'rule_version': '1.1'}]
        with self.assertRaisesRegex(ValueError, 'answer composition'):
            self.check()

    def test_duplicate_json_field_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'fixture.json'
            path.write_text('{"support_sets":null,"support_sets":[]}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Duplicate JSON field'):
                load(path)


class CurrentDataTests(unittest.TestCase):
    def test_current_population_and_rules(self):
        form, evidence, rules = load(SUPPORT / 'annotate.json'), load(SUPPORT / 'evidence.json'), load(RULES)
        result = validate(form, evidence, rules, load(BASE / 'query_requirements.jsonl'),
                          load(ROOT / 'data/output/rq1/shared/v2/query_candidates_v2.jsonl'))
        self.assertEqual((result['queries'], result['units'], result['query_candidates'], result['rules']), (81, 155, 2430, 7))
        registry = {(r['rule_id'], r['rule_version']) for r in rules['rules']}
        self.assertIn(('BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES', '1.0'), registry)
        self.assertNotIn(('SUM_COMPONENTS_TO_UNIT_TOTAL', '1.0'), registry)

    def test_q017_human_ocr_note_retained(self):
        form = load(SUPPORT / 'annotate.json')
        unit = next(u for q in form['queries'] if q['query_id'] == 'Q017' for u in q['units'] if u['unit_id'] == 'U1')
        self.assertTrue(any('55.557.246.173.846' in q.get('human_note', '') for q in unit['questions']))
        evidence = load(SUPPORT / 'evidence.json')
        c21 = next(c for q in evidence['queries'] if q['query_id'] == 'Q017' for c in q['candidates'] if c['display_id'] == 'C21')
        self.assertIn('55.857.246.173.846', c21['text'])


if __name__ == '__main__':
    unittest.main()
