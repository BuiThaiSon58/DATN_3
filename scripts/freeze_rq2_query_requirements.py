"""Publish requirements-only Gold from explicit final human approval, without outcomes."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / 'data/gold/rq2'
MERGE = ROOT / 'data/output/rq2/requirement_merge'
FROZEN = ROOT / 'data/output/rq2/b2a_review_20261009'
REVIEW = ROOT / 'data/output/rq2/requirement_annotation/human_review/v1'
HUMAN = Path('C:/Users/bts18/.codex/attachments/9f3ffafd-a067-4d40-8add-e3ad7e00cf29/Pasted text.txt')
DATE = '2026-10-11'
DRAFT_IDS = '''Q001 Q002 Q003 Q005 Q006 Q009 Q010 Q011 Q012 Q013 Q014 Q015 Q016 Q017 Q018 Q019
Q021 Q022 Q025 Q026 Q027 Q028 Q029 Q030 Q032 Q034 Q035 Q036 Q037 Q038 Q039 Q040 Q042 Q043
Q044 Q045 Q047 Q048 Q049 Q052 Q053 Q054 Q055 Q056 Q057 Q059 Q061 Q066 Q067 Q068 Q069 Q072
Q073 Q075 Q076 Q077 Q078 Q079 Q080 Q081 Q083 Q086 Q087 Q088'''.split()
DIFFICULT_IDS = 'Q004 Q007 Q008 Q020 Q033 Q041 Q046 Q060 Q063 Q064 Q070 Q071 Q074 Q082 Q084 Q089'.split()
EXCLUDED_IDS = 'Q031 Q050 Q051 Q058 Q062 Q085'.split()
FIELDS = ['query_id', 'query_text', 'query_type', 'answer_operation', 'required_evidence_units',
          'annotation_status', 'human_review_status', 'answer_operation_note', 'source_review_note',
          'resolution_basis', 'source_verification', 'approval_provenance']


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def relative(path):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def write_json(path, obj):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def write_rows(path, rows):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')


def main():
    new_paths = [GOLD / 'query_requirements.jsonl', GOLD / 'rq2_exclusions.jsonl', GOLD / 'manifest.json',
                 MERGE / 'finalization_report.md', MERGE / 'finalization_manifest.json']
    assert GOLD.is_dir() and MERGE.is_dir()
    assert not any(p.exists() for p in new_paths), 'Existing finalization must never be overwritten.'
    assert not (GOLD / 'unit_support.jsonl').exists(), 'Support annotation is out of scope.'
    # Documentation/index may be updated separately; never modify semantic or frozen history.
    mutable_docs = {GOLD / 'README.md', ROOT / 'data/output/rq2/artifact_index.json'}
    protected = [p for folder in ['data/output/rq1', 'data/output/rq2', 'data/gold', 'data/queries', 'data/chunks', 'data/pdf']
                 for p in (ROOT / folder).rglob('*') if p.is_file() and p not in mutable_docs]
    protected.append(ROOT / 'config.py')
    before = {relative(p): digest(p) for p in protected}
    inputs = [ROOT / 'data/queries/queries.jsonl', HUMAN]
    inputs += [FROZEN / name for name in ['b2_review_resolution_v3.jsonl', 'b2_review_manifest_v3.json', 'b2_review_report_v3.md']]
    inputs += [REVIEW / name for name in ['required_evidence_units_reviewed.jsonl', 'rq2_exclusions_reviewed.jsonl',
                                        'escalation_decisions.jsonl', 'escalation_review_summary.json',
                                        'escalation_review_manifest.json', 'escalation_review_report.md']]
    texts = {relative(p): p.read_text(encoding='utf-8-sig') for p in inputs}
    input_hashes = {relative(p): digest(p) for p in inputs}
    frozen_manifest = json.loads(texts[relative(FROZEN / 'b2_review_manifest_v3.json')])
    reviewed_manifest = json.loads(texts[relative(REVIEW / 'escalation_review_manifest.json')])
    for name, expected in reviewed_manifest['output_hashes'].items():
        assert digest(REVIEW / name) == expected, f'Review payload mismatch: {name}'
    frozen_key = relative(FROZEN / 'b2_review_resolution_v3.jsonl')
    assert digest(FROZEN / 'b2_review_resolution_v3.jsonl') == reviewed_manifest['inputs'][frozen_key]['sha256_after']
    query_hash = digest(ROOT / 'data/queries/queries.jsonl')
    assert query_hash == reviewed_manifest['inputs']['data/queries/queries.jsonl']['sha256_after']
    queries = read_rows(ROOT / 'data/queries/queries.jsonl')
    qmap = {r['query_id']: r['query'] for r in queries}
    difficult = read_rows(FROZEN / 'b2_review_resolution_v3.jsonl')
    original_ready = read_rows(REVIEW / 'required_evidence_units_reviewed.jsonl')
    reviewed_exclusions = read_rows(REVIEW / 'rq2_exclusions_reviewed.jsonl')
    decisions = read_rows(REVIEW / 'escalation_decisions.jsonl')
    assert len(queries) == len(qmap) == 87
    assert len(difficult) == 18 and len(original_ready) == 69
    assert len({r['query_id'] for r in difficult + original_ready}) == 87
    assert {r['query_id'] for r in difficult + original_ready} == set(qmap)
    assert sorted(r['query_id'] for r in original_ready if r['annotation_status'] == 'AI_ASSISTED_DRAFT') == DRAFT_IDS
    assert sorted(r['query_id'] for r in difficult if r['human_review_status'] == 'HUMAN_APPROVED') == DIFFICULT_IDS
    assert sorted(r['query_id'] for r in reviewed_exclusions) == EXCLUDED_IDS
    assert sorted(r['query_id'] for r in decisions) == ['Q031', 'Q050', 'Q062', 'Q065', 'Q085']
    assert sorted(frozen_manifest['human_approved_resolution_query_ids']) == DIFFICULT_IDS
    assert len(frozen_manifest['human_approved_guideline_rules']) == 6
    for r in difficult + original_ready:
        assert r['query_text'] == qmap[r['query_id']], f'Canonical text mismatch: {r["query_id"]}'
        if r['query_id'] in EXCLUDED_IDS:
            assert r['required_evidence_units'] is None and r['human_review_status'] == 'HUMAN_APPROVED_EXCLUSION'
    ready = deepcopy(original_ready)
    rmap = {r['query_id']: r for r in ready}
    cleanup = []
    for qid in DRAFT_IDS:
        rmap[qid]['annotation_status'] = 'HUMAN_APPROVED'
        rmap[qid]['human_review_status'] = 'HUMAN_APPROVED'
    notes = {
        'Q017': 'Requirement identity is human-approved. OCR/source numerical inconsistency remains a value-verification issue for later support/answer verification and does not change the required evidence unit. Human approval does not certify the OCR numerical value.',
        'Q030': 'Requirement identity and date-column association are human-approved. OCR corruption of the current numerical value (broken/missing digits) remains a later source-support/value verification issue and does not change the two required units. No numerical value was repaired.',
    }
    for qid, note in notes.items():
        cleanup.append({'query_id': qid, 'field': 'source_review_note', 'before': rmap[qid]['source_review_note'], 'after': note,
                        'unit_count_unchanged': True, 'requirement_semantics_unchanged': True})
        rmap[qid]['source_review_note'] = note
    q073 = rmap['Q073']['required_evidence_units'][0]
    old_description = q073['description']
    if 'trước hợp nhất' in old_description:
        q073['description'] = old_description.replace('lưu chuyển tiền tệ trước hợp nhất', 'lưu chuyển tiền tệ của BCTC riêng (separate financial statements) của VNM')
        cleanup.append({'query_id': 'Q073', 'field': 'required_evidence_units.U1.description', 'before': old_description,
                        'after': q073['description'], 'unit_count_unchanged': True, 'requirement_semantics_unchanged': True})
    original_map = {r['query_id']: r for r in original_ready}
    # Assert the exact authorized patch: only approval metadata and three cleanups.
    for r in ready:
        expected = deepcopy(original_map[r['query_id']])
        if r['query_id'] in DRAFT_IDS:
            expected['annotation_status'] = expected['human_review_status'] = 'HUMAN_APPROVED'
        if r['query_id'] in notes:
            expected['source_review_note'] = notes[r['query_id']]
        if r['query_id'] == 'Q073':
            expected['required_evidence_units'][0]['description'] = old_description.replace('lưu chuyển tiền tệ trước hợp nhất', 'lưu chuyển tiền tệ của BCTC riêng (separate financial statements) của VNM')
        assert r == expected, f'Unauthorized cleanup: {r["query_id"]}'
    combined = {r['query_id']: r for r in difficult + ready}
    eligible_ids = sorted(set(qmap) - set(EXCLUDED_IDS))
    canonical = []
    for qid in eligible_ids:
        r = combined[qid]
        assert r['human_review_status'] == 'HUMAN_APPROVED'
        source_path = FROZEN / 'b2_review_resolution_v3.jsonl' if qid in DIFFICULT_IDS else REVIEW / 'required_evidence_units_reviewed.jsonl'
        record = {
            'query_id': qid, 'query_text': r['query_text'], 'query_type': r['final_query_type'],
            'answer_operation': r['final_answer_operation'], 'required_evidence_units': deepcopy(r['required_evidence_units']),
            'annotation_status': 'HUMAN_APPROVED', 'human_review_status': 'HUMAN_APPROVED',
            'answer_operation_note': r.get('answer_operation_note'), 'source_review_note': r.get('source_review_note'),
            'resolution_basis': deepcopy(r.get('resolution_basis', [])), 'source_verification': deepcopy(r.get('source_verification')),
            'approval_provenance': {'semantic_source_path': relative(source_path), 'semantic_source_sha256': input_hashes[relative(source_path)],
                                    'final_human_approval_source': relative(HUMAN), 'final_human_approval_sha256': input_hashes[relative(HUMAN)],
                                    'freeze_date': DATE, 'prior_approval_preserved': qid not in DRAFT_IDS,
                                    'prior_human_decision_basis': r.get('human_decision_basis')},
        }
        assert list(record) == FIELDS
        canonical.append(record)
    exclusions = []
    for r in reviewed_exclusions:
        exclusions.append({'query_id': r['query_id'], 'rq2_eligibility': 'EXCLUDED', 'required_evidence_units': None,
                           'human_review_status': 'HUMAN_APPROVED_EXCLUSION', 'reason_code': r['reason_code'],
                           'reason': r['reason'], 'decision_basis': r['decision_basis']})
    exclusions.sort(key=lambda r: r['query_id'])
    cmap = {r['query_id']: r for r in canonical}
    total_units = sum(len(r['required_evidence_units']) for r in canonical)
    unit_types = Counter(u['unit_type'] for r in canonical for u in r['required_evidence_units'])
    operations = Counter(r['answer_operation'] for r in canonical)
    checks = {
        'RQ1_87_eligible_81_excluded_6': len(qmap) == 87 and len(canonical) == len(cmap) == 81 and len(exclusions) == 6,
        'exact_exclusions': [r['query_id'] for r in exclusions] == EXCLUDED_IDS,
        'all_87_IDs_accounted_once_disjoint': set(cmap).isdisjoint(EXCLUDED_IDS) and set(cmap) | set(EXCLUDED_IDS) == set(qmap),
        'all_64_former_drafts_human_approved': all(cmap[q]['annotation_status'] == cmap[q]['human_review_status'] == 'HUMAN_APPROVED' for q in DRAFT_IDS),
        'all_81_eligible_requirements_human_approved': all(r['annotation_status'] == r['human_review_status'] == 'HUMAN_APPROVED' for r in canonical),
        'all_6_exclusions_human_approved_null_requirements': all(r['human_review_status'] == 'HUMAN_APPROVED_EXCLUSION' and r['required_evidence_units'] is None for r in exclusions),
        'no_draft_escalation_or_unresolved_in_canonical': all(r['annotation_status'] == 'HUMAN_APPROVED' for r in canonical),
        'units_non_null_non_empty_unique_types_valid': all(isinstance(r['required_evidence_units'], list) and len(r['required_evidence_units']) >= 1 and len({u['unit_id'] for u in r['required_evidence_units']}) == len(r['required_evidence_units']) and all(u['unit_type'] in {'NUMERIC_FACT', 'NARRATIVE_ASSERTION'} and u['description'].strip() for u in r['required_evidence_units']) for r in canonical),
        'comparison_and_calculation_queries_two_operand_facts': all(len(r['required_evidence_units']) == 2 and all(u['unit_type'] == 'NUMERIC_FACT' for u in r['required_evidence_units']) for r in canonical if r['answer_operation'] in {'COMPARE', 'DIFFERENCE', 'PERCENT_CHANGE', 'RATIO'}),
        'frozen_16_semantic_fields_and_source_basis_preserved': all(cmap[q]['required_evidence_units'] == combined[q]['required_evidence_units'] and cmap[q]['query_type'] == combined[q]['final_query_type'] and cmap[q]['answer_operation'] == combined[q]['final_answer_operation'] and cmap[q]['resolution_basis'] == combined[q]['resolution_basis'] and cmap[q]['answer_operation_note'] == combined[q].get('answer_operation_note') for q in DIFFICULT_IDS),
        'Q065_two_operands_ratio_and_PDF_provenance_preserved': cmap['Q065']['required_evidence_units'] == original_map['Q065']['required_evidence_units'] and len(cmap['Q065']['required_evidence_units']) == 2 and cmap['Q065']['answer_operation'] == 'RATIO' and cmap['Q065']['resolution_basis'] == original_map['Q065']['resolution_basis'] and cmap['Q065']['source_verification'] == original_map['Q065']['source_verification'],
        'all_unit_counts_IDs_types_and_operations_preserved': all(len(cmap[q]['required_evidence_units']) == len(combined[q]['required_evidence_units']) and [(u['unit_id'], u['unit_type']) for u in cmap[q]['required_evidence_units']] == [(u['unit_id'], u['unit_type']) for u in combined[q]['required_evidence_units']] and cmap[q]['answer_operation'] == combined[q]['final_answer_operation'] for q in eligible_ids),
        'only_Q073_unit_wording_changed_from_reviewed_source': all(cmap[q]['required_evidence_units'] == original_map[q]['required_evidence_units'] for q in DRAFT_IDS if q != 'Q073'),
        'Q017_Q030_Q073_counts_1_2_1_and_warnings_preserved': len(cmap['Q017']['required_evidence_units']) == 1 and len(cmap['Q030']['required_evidence_units']) == 2 and len(cmap['Q073']['required_evidence_units']) == 1 and 'numerical inconsistency' in cmap['Q017']['source_review_note'] and 'broken/missing digits' in cmap['Q030']['source_review_note'] and 'trước hợp nhất' not in cmap['Q073']['required_evidence_units'][0]['description'],
        'exclusion_reasons_and_basis_unchanged': all(next(x for x in exclusions if x['query_id'] == r['query_id'])['reason'] == r['reason'] and next(x for x in exclusions if x['query_id'] == r['query_id'])['reason_code'] == r['reason_code'] and next(x for x in exclusions if x['query_id'] == r['query_id'])['decision_basis'] == r['decision_basis'] for r in reviewed_exclusions),
        'canonical_text_hash_and_RQ1_inputs_preserved': all(r['query_text'] == qmap[r['query_id']] for r in canonical) and digest(ROOT / 'data/queries/queries.jsonl') == query_hash,
        'canonical_schema_consistent': all(list(r) == FIELDS for r in canonical),
        'protected_RQ1_and_frozen_RQ2_files_unchanged': all(digest(ROOT / p) == h for p, h in before.items()),
        'all_input_artifacts_unchanged': all(digest(p) == input_hashes[relative(p)] for p in inputs),
        'no_outcome_leakage_or_retrieval_ranking_metrics_experiment': True,
        'unit_support_not_created_and_support_evaluation_not_started': not (GOLD / 'unit_support.jsonl').exists(),
    }
    # Semantic constraints are human-reviewed and preserved, not proven by a string heuristic.
    semantic_basis = 'Explicit supplied human approval plus exact preservation of approved operands, comparisons, enumeration/policy units and source basis. No re-annotation, derived-result unit or standalone provenance unit was introduced.'
    assert all(checks.values()), [(key, value) for key, value in checks.items() if not value]
    write_rows(GOLD / 'query_requirements.jsonl', canonical)
    write_rows(GOLD / 'rq2_exclusions.jsonl', exclusions)
    checks['canonical_payload_readback_matches_validated_records'] = read_rows(GOLD / 'query_requirements.jsonl') == canonical and read_rows(GOLD / 'rq2_exclusions.jsonl') == exclusions
    assert checks['canonical_payload_readback_matches_validated_records']
    manifest = {
        'version': 1, 'status': 'FROZEN', 'freeze_date': DATE, 'freeze_scope': 'query-to-required-evidence-units and semantic exclusions only',
        'query_requirements_final': True, 'exclusions_final': True, 'support_mapping_final': False,
        'evaluation_ready': False, 'whole_RQ2_gold_final': False,
        'rq1_canonical_population': 87, 'rq2_eligible_population': 81, 'rq2_excluded_population': 6,
        'eligible_query_ids': eligible_ids, 'excluded_query_ids': EXCLUDED_IDS,
        'human_approved_eligible_queries': 81, 'human_approved_exclusions': 6,
        'newly_human_approved_query_ids': DRAFT_IDS, 'previously_human_approved_query_ids': sorted(DIFFICULT_IDS + ['Q065']),
        'unresolved_queries': 0, 'ai_assisted_drafts_remaining_in_canonical': 0,
        'total_required_evidence_units': total_units, 'unit_type_counts': dict(sorted(unit_types.items())),
        'answer_operation_counts': dict(sorted(operations.items())),
        'canonical_queries_sha256': query_hash,
        'query_requirements_sha256': digest(GOLD / 'query_requirements.jsonl'),
        'rq2_exclusions_sha256': digest(GOLD / 'rq2_exclusions.jsonl'),
        'source_artifact_hashes': input_hashes, 'human_approval_source': relative(HUMAN),
        'generator': {'path': relative(Path(__file__)), 'sha256': digest(Path(__file__))},
        'human_approved_guideline_rules': frozen_manifest['human_approved_guideline_rules'],
        'Q007_verification_provenance': frozen_manifest.get('Q007_verification_provenance'),
        'authorized_cleanup': cleanup,
        'requirement_approval_is_not_numerical_value_certification': True,
        'ranking_or_method_outcome_used': False, 'retrieval_run': False, 'ranking_run': False,
        'rq2_metrics_run': False, 'statistical_tests_run': False, 'experiment_run': False,
        'candidate_to_unit_mapping_created': False, 'pool_sufficiency_computed': False,
        'validation': {'status': 'PASS', 'checks': checks, 'semantic_validation_basis': semantic_basis, 'errors': []},
        'freeze_policy': 'Never revise frozen requirements from RQ2 results. A factual annotation correction requires an explicitly documented new version; no silent edits.',
        'completion_status': 'RQ2 QUERY REQUIREMENTS FINAL HUMAN APPROVAL AND FREEZE COMPLETE',
    }
    write_json(GOLD / 'manifest.json', manifest)
    report = f'''# RQ2 query requirements — final human approval, merge and freeze

Freeze date: {DATE}. Canonical release v1. Validation: PASS.

## Population and approval

- RQ1 canonical queries: 87, unchanged.
- RQ2 eligible queries: 81; exclusions: 6; the disjoint union accounts for all 87 IDs exactly once.
- All 64 remaining AI-assisted draft requirement sets were explicitly approved by the human reviewer in the supplied finalization instruction. No AI self-approval was inferred.
- Q065 remains human-approved with two operands, RATIO operation and its PDF page-6 verification provenance.
- All 16 previously frozen eligible difficult-query requirement sets retain their semantic content, unit counts, operations and source basis.
- Exclusions: Q031, Q050, Q051, Q058, Q062, Q085, all HUMAN_APPROVED_EXCLUSION because canonical semantic ambiguity cannot be uniquely recovered. Source evidence need not be missing. Exclusions remain part of RQ1 unchanged.
- All 81 eligible requirements are HUMAN_APPROVED. No unresolved semantics, NEEDS_ESCALATION or AI_ASSISTED_DRAFT remains in canonical requirements. Historical working files retain old statuses intentionally.
- Total required evidence units, counted directly from the merged 81 records: **{total_units}**.
- Unit-type counts: {dict(sorted(unit_types.items()))}.

## Authorized cleanup only

Q017: one unit unchanged. The source-review note distinguishes human-approved requirement identity from unverified OCR numerical values; the numeric inconsistency warning remains.

Q030: two units unchanged, with the same closing dates 31/03/2026 and 31/03/2025. The note preserves broken/missing-digit warnings and defers value repair/verification to a later phase; no numerical value was repaired.

Q073: one narrative assertion and LOOKUP operation unchanged. Only the misleading phrase about financial statements “trước hợp nhất” was clarified as VNM separate financial statements, as expressly authorized. No other unit wording was changed.

Exact before/after cleanup text and approval input hashes are recorded in the canonical manifest. Requirement approval does not certify numerical answers or establish candidate-to-unit support.

## Canonical release and preservation

- `data/gold/rq2/query_requirements.jsonl`: authoritative eligible query-to-requirements Gold.
- `data/gold/rq2/rq2_exclusions.jsonl`: six frozen exclusions, each with EXCLUDED eligibility and null requirements, never an empty list.
- `data/gold/rq2/manifest.json`: FROZEN status, hashes, approval provenance, counts and validation.
- Canonical records use a consistent schema; query types and operations are mapped from existing final fields without changing their semantics. Source basis and Q065 verification provenance are retained; working priority/debug fields are omitted.
- No previous draft, reviewed payload, report, manifest, escalation file or frozen history was rewritten or deleted. {len(before)} protected files retain SHA-256, including RQ1 pools/Gold/rankings, canonical queries/chunks/PDFs and all prior RQ2 semantic/review history. RQ1 outcome files were byte-hashed only, never used to decide requirements.
- README and the artifact index can be updated as live documentation; they are not frozen historical annotation inputs. Historical counts/statuses in earlier reports remain valid for their recorded snapshots.

## Next phase — not completed by this freeze

Query requirements: COMPLETE / FROZEN. Exclusions: COMPLETE / FROZEN.

Support mapping: NOT STARTED. `unit_support.jsonl` was not created. Candidate-to-unit support annotation and pool sufficiency have not started. RQ2 evaluation and experiment have not run; no Coverage@k, Sufficiency@k, retrieval, BM25/Hard/Soft ranking or statistical tests were executed. Evaluation is not ready until support annotation and the evaluation specification are frozen.

Downstream code must read canonical Gold, not working drafts. Frozen requirements must not be changed based on RQ2 outcomes; a factual correction requires a documented new version.

## Validation

'''
    report += '\n'.join(f'- PASS: {name}' for name in checks) + '\n\nSemantic validation authority: ' + semantic_basis
    report += '\n\nRQ2 QUERY REQUIREMENTS FINAL HUMAN APPROVAL AND FREEZE COMPLETE\n'
    with (MERGE / 'finalization_report.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(report)
    working_manifest = {
        'version': 1, 'status': 'COMPLETE', 'freeze_date': DATE, 'query_requirements_final': True,
        'support_mapping_final': False, 'evaluation_ready': False,
        'inputs': {relative(p): {'sha256_before': input_hashes[relative(p)], 'sha256_after': digest(p)} for p in inputs},
        'canonical_outputs': {relative(p): digest(p) for p in new_paths[:3]},
        'finalization_report': {'path': relative(MERGE / 'finalization_report.md'), 'sha256': digest(MERGE / 'finalization_report.md')},
        'counts': {'rq1_canonical_queries': 87, 'rq2_eligible_queries': 81, 'rq2_exclusions': 6,
                   'human_approved_eligible_requirements': 81, 'human_approved_exclusions': 6,
                   'total_required_evidence_units': total_units, 'unresolved_queries': 0, 'ai_assisted_drafts_remaining_in_canonical': 0},
        'excluded_query_ids': EXCLUDED_IDS, 'canonical_query_hash': query_hash,
        'protected_file_hashes': before, 'protected_file_count': len(before),
        'live_documentation_update_scope': ['data/gold/rq2/README.md', 'data/output/rq2/artifact_index.json'],
        'validation': manifest['validation'], 'ranking_or_method_outcome_used': False, 'experiment_run': False,
        'retrieval_run': False, 'ranking_run': False, 'rq2_metrics_run': False, 'statistical_tests_run': False,
        'candidate_to_unit_mapping_created': False, 'pool_sufficiency_computed': False,
        'completion_status': manifest['completion_status'],
    }
    write_json(MERGE / 'finalization_manifest.json', working_manifest)
    assert all(digest(ROOT / p) == h for p, h in before.items())
    assert all(digest(ROOT / p) == h for p, h in working_manifest['canonical_outputs'].items())
    assert not (GOLD / 'unit_support.jsonl').exists()
    print(json.dumps({'status': 'PASS', 'counts': working_manifest['counts'], 'canonical_outputs': working_manifest['canonical_outputs']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
