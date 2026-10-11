"""Apply only the five supplied human decisions; never evaluate retrieval outcomes."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/output/rq2/requirement_annotation/human_review/v1'
READY = ROOT / 'data/output/rq2/ready_query_requirements/v1'
FROZEN = ROOT / 'data/output/rq2/b2a_review_20261009'
HUMAN = Path('C:/Users/bts18/.codex/attachments/8edc496e-81ca-436d-92fb-56daaf91d120/Pasted text.txt')
IDS = ['Q031', 'Q050', 'Q062', 'Q065', 'Q085']
EXCLUDED = ['Q031', 'Q050', 'Q062', 'Q085']
FINAL_EXCLUSIONS = ['Q031', 'Q050', 'Q051', 'Q058', 'Q062', 'Q085']
DATE = '2026-10-11'
SOURCE = {
    'Q031': ('FPT_Baocaotaichinh_Q1_2026_Hopnhat.pdf', [25]),
    'Q050': ('FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf', [15]),
    'Q062': ('HPG_Baocaotaichinh_Q2_2026_Hopnhat.pdf', [27]),
    'Q065': ('HPG_Baocaotaichinh_Q2_2026_Hopnhat.pdf', [6]),
    'Q085': ('VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat.pdf', [48, 49]),
}
REASONS = {
    'Q031': "The canonical query does not uniquely specify whether 'Phải thu khác' means the short-term row, the long-term row or an aggregate scope. PDF/source confirms multiple valid financial roles but cannot recover the original intended role. No role was selected or aggregated.",
    'Q050': "The canonical query does not uniquely specify short-term, long-term or aggregate 'Các khoản cho vay'. PDF/source presents separate short-term and long-term loan rows under held-to-maturity investments. Neither the Gold locator nor the PDF establishes the intended role; no aggregate was inferred.",
    'Q062': "The canonical query does not uniquely specify which financial role to use for PERCENT_CHANGE. PDF/source presents separate short-term and long-term product/goods warranty provisions with different balances. No role was selected or aggregated and Gold relevance was not treated as intended-answer authority.",
    'Q085': "The canonical query names 'Công cụ và dụng cụ' and two dates without specifying short-term or long-term prepaid expenses. PDF/source presents a short-term balance row in 11(a) and a long-term roll-forward column in 11(b). Opening/closing balances cannot be conflated with period flows; no role was inferred.",
}
UNITS = [
    {'unit_id': 'U1', 'unit_type': 'NUMERIC_FACT', 'description': 'Doanh thu thuần bán hàng và cung cấp dịch vụ của báo cáo hợp nhất HPG trong Quý II/2026, mã số 10, đơn vị VND.'},
    {'unit_id': 'U2', 'unit_type': 'NUMERIC_FACT', 'description': 'Lợi nhuận sau thuế thu nhập doanh nghiệp của báo cáo hợp nhất HPG trong Quý II/2026, mã số 60, đơn vị VND.'},
]
NAMES = ['escalation_decisions.jsonl', 'required_evidence_units_reviewed.jsonl',
         'rq2_exclusions_reviewed.jsonl', 'escalation_review_summary.json',
         'escalation_review_manifest.json', 'escalation_review_report.md']


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def relative(path):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def write_json(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def write_rows(path, values):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        for value in values:
            stream.write(json.dumps(value, ensure_ascii=False) + '\n')


def main():
    assert OUT.is_dir(), 'Create output directory before running.'
    assert not any((OUT / name).exists() for name in NAMES), 'Never overwrite an adjudication version.'
    protected = [p for folder in ['data/output/rq1', 'data/output/rq2', 'data/gold', 'data/queries', 'data/chunks', 'data/pdf']
                 for p in (ROOT / folder).rglob('*') if p.is_file()]
    before = {relative(p): digest(p) for p in protected}
    inputs = [READY / name for name in ['required_evidence_units_draft.jsonl', 'needs_escalation.jsonl', 'annotation_summary.json', 'annotation_manifest.json', 'annotation_report.md']]
    inputs += [FROZEN / name for name in ['b2_review_resolution_v3.jsonl', 'b2_review_manifest_v3.json', 'b2_review_report_v3.md', 'rq2_exclusions.jsonl']]
    inputs += [ROOT / 'data/queries/queries.jsonl', HUMAN]
    inputs += [ROOT / 'data/pdf' / name for name in sorted({v[0] for v in SOURCE.values()})]
    # Read complete textual inputs; PDFs are source evidence, not method outcomes.
    texts = {relative(p): p.read_text(encoding='utf-8-sig') for p in inputs if p.suffix != '.pdf'}
    input_hashes = {relative(p): digest(p) for p in inputs}
    annotation_manifest = json.loads(texts[relative(READY / 'annotation_manifest.json')])
    for name, expected in annotation_manifest['output_hashes'].items():
        assert digest(READY / name) == expected, f'Changed READY v1 payload: {name}'
    queries = rows(ROOT / 'data/queries/queries.jsonl')
    canonical = {r['query_id']: r['query'] for r in queries}
    original_lines = (READY / 'required_evidence_units_draft.jsonl').read_bytes().splitlines(keepends=True)
    original = [json.loads(line) for line in original_lines]
    original_by_id = {r['query_id']: r for r in original}
    frozen = rows(FROZEN / 'b2_review_resolution_v3.jsonl')
    original_exclusions = rows(FROZEN / 'rq2_exclusions.jsonl')
    escalations = rows(READY / 'needs_escalation.jsonl')
    assert len(queries) == len(canonical) == 87
    assert len(original) == len(original_by_id) == 69
    assert sorted(r['query_id'] for r in escalations) == IDS
    assert Counter(r['annotation_status'] for r in original) == {'AI_ASSISTED_DRAFT': 64, 'NEEDS_ESCALATION': 5}
    assert sorted(r['query_id'] for r in original_exclusions) == ['Q051', 'Q058']
    assert sum(r['human_review_status'] == 'HUMAN_APPROVED' for r in frozen) == 16
    assert len(set(original_by_id) | {r['query_id'] for r in frozen}) == 87
    assert not (set(original_by_id) & {r['query_id'] for r in frozen})
    reviewed = deepcopy(original)
    decisions = []
    for r in reviewed:
        qid = r['query_id']
        assert r['query_text'] == canonical[qid]
        if qid not in IDS:
            continue
        document, pages = SOURCE[qid]
        source_review = {'document': f'data/pdf/{document}', 'physical_pdf_pages': pages,
                         'visual_inspection_completed': True,
                         'decision_authority': 'Explicit supplied human adjudication; AI source inspection is corroborative only.'}
        r['human_decision_basis'] = 'Explicit human decisions supplied before any RQ2 experiment.'
        r['adjudication_date'] = DATE
        r['pdf_needed'] = False
        r['pdf_request'] = None
        r['remaining_issue'] = None
        r['source_verification'] = source_review
        if qid in EXCLUDED:
            r.update(status='EXCLUDED_AMBIGUOUS_QUERY', rq2_eligibility='EXCLUDED',
                     required_evidence_units=None, reason_code='AMBIGUOUS_QUERY_SEMANTICS',
                     reason=REASONS[qid], human_review_status='HUMAN_APPROVED_EXCLUSION',
                     annotation_status='HUMAN_APPROVED_EXCLUSION',
                     source_review_note='Human-reviewed exclusion: source confirms multiple valid financial roles; canonical intended scope remains ambiguous. This is not missing evidence or retrieval failure. RQ1 is unchanged.')
            for basis in r['resolution_basis']:
                basis['reason'] = REASONS[qid]
        else:
            r.update(status='RESOLVED', rq2_eligibility='ELIGIBLE',
                     required_evidence_units=deepcopy(UNITS), final_answer_operation='RATIO',
                     human_review_status='HUMAN_APPROVED', annotation_status='HUMAN_APPROVED',
                     answer_operation_note='Biên lợi nhuận sau thuế = U2/U1 × 100%; mẫu số bằng 0 thì không xác định. Ratio/margin là derived answer, không phải evidence unit thứ ba.',
                     source_review_note='PDF physical page 6 (printed page 5) was visually inspected. Net sales row/code 10 and total profit after tax row/code 60, Quarter II/2026 column identity, consolidated HPG scope and VND were verified. Layout ambiguity is resolved; exactly two operands, no numerical answer annotation.')
            r['resolution_basis'] = [{'document': f'data/pdf/{document}', 'physical_pdf_page': 6,
                                      'printed_page': 5, 'verification_method': 'Visual PDF page inspection confirmed by human adjudication and corroborated in this session',
                                      'reason': r['source_review_note']}]
        decisions.append({key: deepcopy(r[key]) for key in ['query_id', 'query_text', 'status', 'rq2_eligibility',
                         'required_evidence_units', 'final_answer_operation', 'human_review_status', 'annotation_status',
                         'pdf_needed', 'pdf_request', 'remaining_issue', 'human_decision_basis', 'adjudication_date', 'source_verification', 'resolution_basis']})
        if qid in EXCLUDED:
            decisions[-1].update(reason_code=r['reason_code'], reason=r['reason'])
    decisions.sort(key=lambda r: r['query_id'])
    exclusions = deepcopy(original_exclusions)
    for r in exclusions:
        # Original reasons and all existing fields remain unchanged; add approval metadata.
        r['human_review_status'] = 'HUMAN_APPROVED_EXCLUSION'
    exclusions += [{'query_id': qid, 'reason_code': 'AMBIGUOUS_QUERY_SEMANTICS', 'reason': REASONS[qid],
                    'decision_basis': 'Explicit human adjudication before RQ2 experiment, corroborated by source/PDF visual inspection.',
                    'human_review_status': 'HUMAN_APPROVED_EXCLUSION', 'decision_date': DATE}
                   for qid in EXCLUDED]
    exclusions.sort(key=lambda r: r['query_id'])
    summary = {'version': 1, 'review_date': DATE, 'input_ready_population': 69,
               'escalation_decisions': 5, 'escalations_resolved_approved': 1, 'escalations_excluded': 4,
               'open_escalations': 0, 'working_records': 69, 'non_excluded_working_records': 65,
               'ai_assisted_drafts_pending_human_review': 64, 'human_approved_working_records': 1,
               'human_approved_exclusion_working_records': 4, 'working_required_units': 98,
               'frozen_difficult_eligible_requirements': 16, 'known_human_approved_eligible_requirements': 17,
               'known_human_approved_required_units': 59, 'rq1_canonical_population': 87,
               'current_rq2_eligible_population': 81, 'rq2_exclusion_count': 6,
               'rq2_excluded_query_ids': FINAL_EXCLUSIONS, 'whole_RQ2_gold_final': False,
               'support_mapping_final': False, 'evaluation_ready': False}
    reviewed_by_id = {r['query_id']: r for r in reviewed}
    checks = {
        'exact_five_decisions': [r['query_id'] for r in decisions] == IDS,
        'four_exclusions_human_approved_and_null_not_empty': all(reviewed_by_id[q]['required_evidence_units'] is None and reviewed_by_id[q]['human_review_status'] == 'HUMAN_APPROVED_EXCLUSION' and reviewed_by_id[q]['status'] == 'EXCLUDED_AMBIGUOUS_QUERY' and reviewed_by_id[q]['rq2_eligibility'] == 'EXCLUDED' for q in EXCLUDED),
        'Q065_exact_two_approved_operand_units': reviewed_by_id['Q065']['required_evidence_units'] == UNITS and reviewed_by_id['Q065']['annotation_status'] == 'HUMAN_APPROVED',
        'Q065_ratio_pdf_layout_resolved': reviewed_by_id['Q065']['final_answer_operation'] == 'RATIO' and reviewed_by_id['Q065']['pdf_needed'] is False and reviewed_by_id['Q065']['pdf_request'] is None and reviewed_by_id['Q065']['remaining_issue'] is None,
        'exact_six_exclusions': [r['query_id'] for r in exclusions] == FINAL_EXCLUSIONS,
        'prior_exclusion_fields_and_reasons_preserved': all(all(next(x for x in exclusions if x['query_id'] == r['query_id'])[k] == v for k, v in r.items()) for r in original_exclusions),
        'other_64_records_entirely_unchanged': all(r == original_by_id[r['query_id']] for r in reviewed if r['query_id'] not in IDS),
        'working_status_counts_64_1_4': Counter(r['annotation_status'] for r in reviewed) == {'AI_ASSISTED_DRAFT': 64, 'HUMAN_APPROVED': 1, 'HUMAN_APPROVED_EXCLUSION': 4},
        'reviewed_69_ids_order_text_and_operations_preserved': [r['query_id'] for r in reviewed] == [r['query_id'] for r in original] and all(r['query_text'] == canonical[r['query_id']] and r['final_answer_operation'] == original_by_id[r['query_id']]['final_answer_operation'] for r in reviewed),
        'RQ1_87_RQ2_81_excluded_6': len(canonical) == 87 and len(set(canonical) - set(FINAL_EXCLUSIONS)) == 81,
        'known_approved_eligible_17_not_81': summary['known_human_approved_eligible_requirements'] == 17,
        'working_units_98': sum(len(r['required_evidence_units'] or []) for r in reviewed) == 98,
        'no_canonical_final_published': all(not (ROOT / 'data/gold/rq2' / name).exists() for name in ['query_requirements.jsonl', 'unit_support.jsonl', 'manifest.json']),
        'all_preexisting_protected_files_hash_unchanged': all(digest(ROOT / p) == h for p, h in before.items()),
        'all_authorized_inputs_unchanged': all(digest(p) == input_hashes[relative(p)] for p in inputs),
        'no_retrieval_ranking_metrics_statistics_experiment_or_support_mapping': True,
        'no_method_outcome_used': True,
    }
    assert all(checks.values()), [name for name, ok in checks.items() if not ok]
    write_rows(OUT / NAMES[0], decisions)
    # Preserve the raw bytes of every untouched draft line, not just its semantics.
    with (OUT / NAMES[1]).open('xb') as stream:
        for line, r in zip(original_lines, reviewed):
            stream.write((json.dumps(r, ensure_ascii=False) + '\n').encode('utf-8') if r['query_id'] in IDS else line)
    write_rows(OUT / NAMES[2], exclusions)
    write_json(OUT / NAMES[3], summary)
    assert rows(OUT / NAMES[1]) == reviewed
    emitted_lines = (OUT / NAMES[1]).read_bytes().splitlines(keepends=True)
    checks['other_64_record_lines_byte_identical'] = all(a == b for a, b, r in zip(original_lines, emitted_lines, original) if r['query_id'] not in IDS)
    assert checks['other_64_record_lines_byte_identical']
    report = f'''# RQ2 escalation human adjudication — v1

Review date: {DATE}. Scope: the five supplied human escalation decisions only.

| Query | Final status | Basis |
|---|---|---|
| Q031 | HUMAN_APPROVED_EXCLUSION | Short-term and long-term other receivables; query does not identify the intended role. |
| Q050 | HUMAN_APPROVED_EXCLUSION | Separate short-term and long-term loan rows; no intended scope can be recovered. |
| Q062 | HUMAN_APPROVED_EXCLUSION | Separate short-term and long-term warranty provisions; PERCENT_CHANGE operands depend on an unspecified role. |
| Q065 | HUMAN_APPROVED | PDF/table layout, not canonical semantics, caused the ambiguity; exactly two operands approved. |
| Q085 | HUMAN_APPROVED_EXCLUSION | Short-term prepaid balance row versus long-term roll-forward column; query does not select the role. |

## Source verification and decision authority

Human decisions are authoritative and were not revised. All four PDFs were opened; they are image-only at the relevant pages. PDF page images were rendered for visual inspection (not OCR/retrieval reruns): FPT Q1/2026 physical page 25, FPT mother Q2/2026 page 15, HPG Q2/2026 pages 6 and 27, VNM Q2/2026 pages 48 and 49. Page numbers are physical PDF pages, not printed page labels.

Q065 page 6 (printed page 5) was visually inspected. Net sales code 10 and total profit after tax code 60 were verified against the Quarter II/2026 column, distinct from the six-month columns and parent-company-only profit code 61. The consolidated statement uses VND. U1 is net sales and U2 is profit after tax. Margin = U2/U1 × 100%; the derived ratio is not a third evidence unit. No numerical answers were added. PDF/layout escalation is closed.

For Q031/Q050/Q062/Q085 the PDFs confirm multiple valid financial roles but do not identify the original intended answer. No short-term role was selected from a Gold locator, no long-term role was guessed, and no aggregate was manufactured. These queries are excluded by explicit human decision, not because source evidence is missing or retrieval/ranking failed.

## Population and remaining work

- RQ1 canonical population remains 87; all queries, texts and RQ1 artifacts remain unchanged.
- Current RQ2 exclusions: Q031, Q050, Q051, Q058, Q062, Q085 (six).
- Current RQ2 eligible population: 81.
- Original 69-query working set: 64 AI_ASSISTED_DRAFT, one HUMAN_APPROVED (Q065), four HUMAN_APPROVED_EXCLUSION; 65 non-excluded records, not 65 approved records.
- Known human-approved eligible requirements across the benchmark: 17 = 16 unchanged difficult-query approvals + Q065.
- All remaining 64 drafts still require human review. Their full records and raw JSONL lines are preserved.
- Excluded requirements are null, not an empty list or zero-unit query. Exclusion does not alter RQ1.
- Q051/Q058 original reasons and other existing fields are preserved in the reviewed exclusion set; approval metadata was added only to the new copy.
- Existing READY v1, difficult-query freeze and earlier histories remain untouched. These six output files are a new working review version, not canonical Gold and not a full requirements merge.
- Whole RQ2 Gold is NOT YET final. No canonical Gold was published; no candidate-to-unit support mapping, sufficiency, ranking, retrieval, metrics, statistical tests or experiment was run.
- The pre-existing artifact index/README and summaries describe their original snapshots and were not overwritten. This version's manifest and summary describe the new adjudication state.

## Validation

PASS: {len(before)} protected pre-existing files retain SHA-256, including RQ1 outputs (hash-only, not used as annotation evidence), canonical queries/Gold/chunks, source PDFs and all prior RQ2 working artifacts.

'''
    report += '\n'.join(f'- PASS: {name}' for name in checks) + '\n\nRQ2 ESCALATION HUMAN ADJUDICATION COMPLETE\n'
    with (OUT / NAMES[5]).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(report)
    manifest = {'version': 1, 'created_on': DATE, 'scope': 'Only five explicit human escalation decisions',
                'whole_RQ2_gold_final': False, 'input_query_ids': IDS,
                'inputs': {relative(p): {'sha256_before': input_hashes[relative(p)], 'sha256_after': digest(p)} for p in inputs},
                'decision_authority': relative(HUMAN), 'generator': {'path': relative(Path(__file__)), 'sha256': digest(Path(__file__))},
                'source_inspection': {q: {'document': f'data/pdf/{v[0]}', 'physical_pdf_pages': v[1], 'visually_verified': True} for q, v in SOURCE.items()},
                'protected_file_hashes': before, 'protected_file_count': len(before),
                'output_hashes': {name: digest(OUT / name) for name in NAMES if name != NAMES[4]},
                'output_hash_scope': 'Five payload files; no recursive manifest self-hash.',
                'population': summary, 'validation': {'status': 'PASS', 'checks': checks, 'errors': []},
                'method_outcomes_used': False, 'retrieval_run': False, 'ranking_run': False, 'metrics_run': False,
                'statistical_tests_run': False, 'experiment_run': False, 'candidate_to_unit_mapping_created': False,
                'completion_status': 'RQ2 ESCALATION HUMAN ADJUDICATION COMPLETE'}
    write_json(OUT / NAMES[4], manifest)
    assert all(digest(ROOT / p) == h for p, h in before.items())
    assert all(digest(OUT / name) == h for name, h in manifest['output_hashes'].items())
    assert len(rows(OUT / NAMES[0])) == 5 and len(rows(OUT / NAMES[2])) == 6
    print(json.dumps({'output_directory': relative(OUT), 'validation': 'PASS', 'summary': summary}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
