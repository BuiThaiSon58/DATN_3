"""Rebuild seven content-only annotation files from the surviving RQ2 worksheet.

No historical pair labels are guessed, no approval metadata or audit log is made.
Build refuses to overwrite existing files; --check is read-only.
"""
import argparse
import copy
import hashlib
import json
from collections import Counter

from experiments.rq2.annotation.validation.validate_rq2_annotation import BASE, RULES, SUPPORT, load, require

NAMES = ('blinded_worklist.jsonl', 'pair_support_review.jsonl', 'unit_support_draft.jsonl',
         'needs_review.jsonl', 'inference_audit.json', 'inference_rules.jsonl', 'annotation_guideline.md')
LABELS = {'FULL', 'PARTIAL', 'NONE', 'NEEDS_REVIEW'}
TYPES = {'DIRECT_SUPPORT', 'RECONSTRUCTED_SUPPORT', 'DERIVED_SUPPORT', 'PARTIAL_SUPPORT', 'NONE', 'NEEDS_REVIEW'}


def merge_review_note(existing, note):
    """Keep source-check notes in the unit without creating a second decision."""
    require(isinstance(existing, str), 'Unit review_note must be text')
    require(note is None or isinstance(note, str), 'Existing decision note must be text or null')
    if note is None or not note.strip() or note.strip() in existing:
        return existing
    return existing + ('\n\n' if existing else '') + note


def remove_decision_fields(issues, applications, units):
    """Pure migration: move notes, never close issues or change selected sets."""
    issues, applications, units = copy.deepcopy((issues, applications, units))
    indexed = {(u['query_id'], u['unit_id']): u for u in units}
    require(len(indexed) == len(units), 'Duplicate unit while preserving decision notes')
    for row in [*issues, *applications]:
        key = (row['query_id'], row['unit_id'])
        require(key in indexed, f'Unknown unit while preserving note: {key}')
        note = row.pop('human_decision', None)
        indexed[key]['review_note'] = merge_review_note(indexed[key]['review_note'], note)
    return issues, applications, units


def require_no_decision_field(value):
    if isinstance(value, dict):
        require('human_decision' not in value, 'human_decision was removed; use unit review_note')
        for item in value.values():
            require_no_decision_field(item)
    elif isinstance(value, list):
        for item in value:
            require_no_decision_field(item)


def grouped_jsonl(rows):
    lines, previous = [], None
    for row in rows:
        query = row.get('query_id')
        if previous is not None and query != previous:
            lines.append('')
        lines.append(json.dumps(row, ensure_ascii=False, separators=(',', ':')))
        previous = query
    return '\n'.join(lines) + '\n'


def sources():
    return (load(SUPPORT / 'annotate.json'), load(SUPPORT / 'evidence.json'),
            load(BASE / 'query_requirements.jsonl'), load(RULES))


def build(form, evidence, requirements, registry):
    reqs = {q['query_id']: q for q in requirements}
    evidence = {q['query_id']: q['candidates'] for q in evidence['queries']}
    work, pairs, drafts, issues, applications = [], [], [], [], []
    for query in form['queries']:
        qid = query['query_id']
        candidates = evidence[qid]
        by_display = {c['display_id']: c for c in candidates}

        def chunk_ids(displays):
            return [by_display[display]['chunk_id'] for display in displays]

        for unit in query['units']:
            uid = unit['unit_id']
            key = {'query_id': qid, 'unit_id': uid}
            definition = {field: unit[field] for field in ('unit_id', 'unit_type', 'description')}
            basis = {b['candidate']: b for b in unit['suggested_basis']}
            for candidate in candidates:
                display, cid = candidate['display_id'], candidate['chunk_id']
                work.append({
                    'query_id': qid, 'query_text': query['query_text'],
                    'query_type': reqs[qid]['query_type'], 'answer_operation': reqs[qid]['answer_operation'],
                    'required_unit': definition, 'display_id': display, 'chunk_id': cid,
                    'chunk_type': candidate['chunk_type'], 'text': candidate['text'],
                    'document_id': candidate['source_file'].removesuffix('.pdf'),
                    'source_file': candidate['source_file'], 'source_location': {'page': candidate['page']},
                    'context': candidate['context'], 'document_metadata': candidate['document'],
                })
                hint = basis.get(display, {})
                pair = {
                    **key, 'display_id': display, 'chunk_id': cid,
                    'proposed_label': None, 'support_type': None,
                    'support_reason': hint.get('support_reason', ''),
                    'review_note': hint.get('review_note'),
                    'pdf_needed': any(q.get('pdf_needed', False) and display in q.get('candidates', []) for q in unit['questions']),
                    'suggested_singleton_support': [display] in unit['suggested_support_sets'],
                }
                for field in ('provided_information', 'missing_information', 'partial_reason'):
                    if field in hint:
                        pair[field] = hint[field]
                pairs.append(pair)
            draft_sets = [chunk_ids(group) for group in unit['suggested_support_sets']]
            human_sets = unit['support_sets']
            drafts.append({**key, 'support_sets': draft_sets,
                           'human_support_sets': None if human_sets is None else [chunk_ids(group) for group in human_sets],
                           'review_note': unit['note']})

            for index, question in enumerate(unit['questions'], 1):
                selected = [by_display[c] for c in question.get('candidates', [])]
                issue = {
                    'review_id': f'{qid}_{uid}_REVIEW_{index:02}', **key,
                    'chunk_ids': [c['chunk_id'] for c in selected],
                    'category': 'SOURCE_OR_SUPPORT_CHECK', 'issue': question['issue'],
                    'pdf_needed': question.get('pdf_needed', False),
                    'source_locations': [{'chunk_id': c['chunk_id'], 'source_file': c['source_file'], 'page': c['page']} for c in selected],
                }
                # Read the surviving source worksheet, but do not emit its old decision field.
                drafts[-1]['review_note'] = merge_review_note(
                    drafts[-1]['review_note'], question.get('human_note', question.get('human_decision')))
                if question.get('observed_basis'):
                    issue['observed_basis'] = question['observed_basis']
                issues.append(issue)
            if not draft_sets and human_sets is None:
                issues.append({
                    'review_id': f'{qid}_{uid}_NO_DRAFT_SET', **key, 'chunk_ids': [],
                    'category': 'NO_DRAFT_SUPPORT_SET',
                    'issue': 'Chưa có nhóm hỗ trợ đầy đủ trong gợi ý hiện còn. Kiểm tra 30 ứng viên và các cách kết hợp; không coi danh sách nháp rỗng là kết luận thiếu bằng chứng.',
                    'pdf_needed': False,
                })
            for index, proposal in enumerate(unit['combination_proposals'], 1):
                app = copy.deepcopy(proposal)
                group = chunk_ids(app.pop('candidates'))
                app.update(key)
                app['application_id'] = f'{qid}_{uid}_APPLICATION_{index:02}'
                app['chunk_ids'] = group
                app['proposed_joint_set'] = list(group)
                app['included_in_draft_support_sets'] = group in draft_sets
                drafts[-1]['review_note'] = merge_review_note(drafts[-1]['review_note'], app.pop('human_decision', None))
                for operand in app.get('operands', []):
                    operand['chunk_id'] = by_display[operand.pop('candidate')]['chunk_id']
                applications.append(app)
    return {
        'blinded_worklist.jsonl': work, 'pair_support_review.jsonl': pairs,
        'unit_support_draft.jsonl': drafts, 'needs_review.jsonl': issues,
        'inference_audit.json': applications, 'inference_rules.jsonl': registry['rules'],
    }


def check(contents=None):
    expected = build(*sources())
    actual = contents if contents is not None else {name: load(SUPPORT / name) for name in expected}
    require_no_decision_field(actual['needs_review.jsonl'])
    require_no_decision_field(actual['inference_audit.json'])
    require(actual['blinded_worklist.jsonl'] == expected['blinded_worklist.jsonl'], 'Worklist differs from surviving evidence/requirements')
    require(actual['inference_rules.jsonl'] == expected['inference_rules.jsonl'], 'Rules differ from frozen registry')
    require((SUPPORT / 'annotation_guideline.md').read_bytes() == (BASE / 'rules/annotation_guideline.md').read_bytes(), 'Guideline copies differ')
    pool = {(r['query_id'], r['required_unit']['unit_id'], r['chunk_id']) for r in actual['blinded_worklist.jsonl']}
    require(len(pool) == len(actual['blinded_worklist.jsonl']) == 4650, 'Invalid or duplicate worklist keys')
    require(len({r['query_id'] for r in actual['blinded_worklist.jsonl']}) == 81, 'Wrong query count')
    require(all(n == 30 for n in Counter((r['query_id'], r['required_unit']['unit_id']) for r in actual['blinded_worklist.jsonl']).values()), 'Expected 30 candidates per unit')
    seen = set()
    for row in actual['pair_support_review.jsonl']:
        key = (row['query_id'], row['unit_id'], row['chunk_id'])
        require(key in pool and key not in seen, f'Invalid pair {key}')
        seen.add(key)
        require(row['proposed_label'] is None or row['proposed_label'] in LABELS, f'Invalid proposed label {key}')
        require(row['support_type'] is None or row['support_type'] in TYPES, f'Invalid support type {key}')
    require(seen == pool, 'Pair population differs')
    expected_units = {(r['query_id'], r['unit_id']) for r in expected['unit_support_draft.jsonl']}
    units = actual['unit_support_draft.jsonl']
    require(len(units) == 155 and {(u['query_id'], u['unit_id']) for u in units} == expected_units, 'Invalid/duplicate unit keys')
    for unit in units:
        require(isinstance(unit.get('review_note'), str), 'Unit review_note must be text')
        for groups in (unit['support_sets'], unit['human_support_sets']):
            if groups is None:
                continue
            require(isinstance(groups, list), 'Support sets must be lists or null for an unfilled human choice')
            seen_groups = []
            for group in groups:
                require(isinstance(group, list) and group and len(set(group)) == len(group), 'Invalid support group')
                require(all((unit['query_id'], unit['unit_id'], cid) in pool for cid in group), 'Support group outside frozen pool')
                require(not any(set(group) <= g or g <= set(group) for g in seen_groups), 'Duplicate/non-minimal support groups')
                seen_groups.append(set(group))
    review_ids = [i['review_id'] for i in actual['needs_review.jsonl']]
    require(len(set(review_ids)) == len(review_ids), 'Duplicate review IDs')
    for issue in actual['needs_review.jsonl']:
        require((issue['query_id'], issue['unit_id']) in expected_units, 'Review of unknown unit')
        require(all((issue['query_id'], issue['unit_id'], cid) in pool for cid in issue['chunk_ids']), 'Review outside pool')
    registry = {(r['rule_id'], r['rule_version']) for r in actual['inference_rules.jsonl']}
    for app in actual['inference_audit.json']:
        require((app['query_id'], app['unit_id']) in expected_units, 'Application of unknown unit')
        require(all((app['query_id'], app['unit_id'], cid) in pool for cid in app['chunk_ids']), 'Application outside pool')
        if app.get('rule_id'):
            require((app['rule_id'], app['rule_version']) in registry, 'Unknown rule version')
    q017 = next(u for u in units if (u['query_id'], u['unit_id']) == ('Q017', 'U1'))
    require(q017['support_sets'] == [], 'Q017 inference proposal must not be promoted during reconstruction')
    require('55.557.246.173.846' in q017['review_note'], 'Missing Q017 OCR note in unit review_note')
    return {**{name: len(rows) for name, rows in actual.items()},
            'blank_pair_labels': sum(row['proposed_label'] is None for row in actual['pair_support_review.jsonl'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Read-only structure check; no output files')
    args = parser.parse_args()
    if not args.check:
        targets = [SUPPORT / name for name in NAMES]
        require(not any(p.exists() for p in targets), 'Refusing to overwrite existing annotation files')
        inputs = [SUPPORT / 'annotate.json', SUPPORT / 'evidence.json', BASE / 'query_requirements.jsonl',
                  BASE / 'rq2_exclusions.jsonl', BASE / 'manifest.json', RULES, BASE / 'rules/annotation_guideline.md']
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
        contents = build(*sources())
        for name, rows in contents.items():
            content = grouped_jsonl(rows) if name.endswith('.jsonl') else json.dumps(rows, ensure_ascii=False, indent=2) + '\n'
            with (SUPPORT / name).open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(content)
        with (SUPPORT / 'annotation_guideline.md').open('xb') as stream:
            stream.write((BASE / 'rules/annotation_guideline.md').read_bytes())
        require(all(hashlib.sha256(p.read_bytes()).hexdigest() == digest for p, digest in before.items()), 'Existing input changed')
    print(json.dumps(check(), ensure_ascii=False))
    print('Content reconstruction only. Pair labels not guessed; no approval or experiment performed.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(str(error))
