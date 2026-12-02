from collections import Counter

from evaluate import a, b, bp, load, out, p1, p2, rev, rows, save, sha


def report(name):
    return load(out / (name + '.json'))


def jsonl(name):
    return rows(out / (name + '.jsonl'))


o = report('OVERALL_COMPARISON')
m = o['metrics']
cohort = report('BEGIN_PERIOD_COMPARISON')
paired = report('PAIRED_TRANSITION_SUMMARY')
src = report('SOURCE_EVIDENCE_VALIDATION')
new = jsonl('NEW_PUBLICATIONS_127_ANALYSIS')
withdrawn = jsonl('WITHDRAWN_PUBLICATIONS_16_ANALYSIS')
exceptions = jsonl('EXPECTED_ABSTENTION_6_ANALYSIS')
losses = jsonl('CORRECT_TO_WRONG')
bad = jsonl('NEW_WRONG_PUBLICATIONS')
false = jsonl('NEW_FALSE_CORRECTIONS')
conf = report('DATE_CONFLICT_149_COMPARISON')
gold91 = report('GOLD_CORRECTED_91_COMPARISON')
sensitive = report('GOLD_SENSITIVITY_ANALYSIS')
baselines = report('BASELINE_COMPARISON')
chain = report('ARTIFACT_CHAIN_VERIFICATION')
tokens = ('ps_em', 'vpm_em')
methods = ('sgstr_v1_0', 'sgstr_v1_1')
criteria = load(a / 'ACCEPTANCE_CRITERIA_AMENDED.json')
phase2 = load(p2 / 'PHASE_2_MANIFEST.json')
tests = load(p2 / 'UNIT_TEST_REPORT.json')['total']
assert chain['status'] == 'PASS' and len(chain['inference_runs']) == 8
assert sha(p2 / 'PREDICTION_FREEZE_MANIFEST.json') == chain['prediction_freeze_manifest_sha256']
assert sha(rev / 'value_period_gold.jsonl') == criteria['reference']['adaptation_gold_sha256']
assert sha(b / 'data/development/gold/value_period_gold.jsonl') == criteria['reference']['development_gold_sha256']
assert sha(b / 'src/evaluation/evaluator.py') == chain['adaptation_evaluator_sha256']
frozen = load(p2 / 'PREDICTION_FREEZE_MANIFEST.json')
assert all(sha(p2 / k) == h for k, h in frozen['output_file_sha256'].items())


def key(x):
    return (x['split'], x['chunk_id'])


def group_stats(records):
    return {'annotation_status': dict(Counter(x['annotation_status'] for x in records)),
            'unverified_gold': sum(x['unverified_gold'] for x in records),
            'by_metric': {metric: dict(Counter(
                x['after_decision'] + ':' + x['scores'][metric]['transition']
                if x['scores'] else 'EXCLUDED' for x in records)) for metric in tokens}}


amount_cases = {(t['split'], r['chunk_id']) for t in src['tables'] for r in t['records']}
amount_unsupported = sum(len(t['records']) for t in src['tables'] if t['evaluation'] == 'AMOUNT_PAIR_WITHOUT_VERIFIED_ITEM_LINK')
wrong_from_amount = len({key(x) for x in bad} & amount_cases)
exception_pass = len(exceptions) == 6 and all(x['exception_verified'] for x in exceptions)
all_loss_exceptions = {key(x) for x in losses} <= {key(x) for x in exceptions}
groups = {'new_127': group_stats(new), 'withdrawn_16': group_stats(withdrawn), 'expected_development_6': group_stats(exceptions),
          'withdrawn_overlap_wrong_fallback': sum(x['in_locked_wrong_fallback_cohort'] for x in withdrawn),
          'new_wrong_matched_balance_pair': wrong_from_amount,
          'new_wrong_by_pdf': dict(Counter(x['source_file'] for x in bad)),
          'new_wrong_verified_gold': sum(not x['unverified_gold'] for x in bad)}
save('PUBLICATION_GROUP_SUMMARY.json', groups)

checks = {
    'A01': (tests == {'passed': 132, 'failed': 0, 'skipped': 0} and exception_pass, '132 test đạt và 29/29 fixture bắt buộc đạt.', '../phase_2_reopened_20261128/UNIT_TEST_REPORT.json'),
    'A02': (phase2['regression']['unexpected_changes'] == 0, 'Không có thay đổi ngoài BEGIN_PERIOD trong đối chiếu từng record và giả thuyết có thể so sánh.', '../phase_2_reopened_20261128/locked_regression/REGRESSION_REPORT.json'),
    'A03': (all_loss_exceptions and exception_pass, f'{len(losses)} dòng đúng chuyển sai, cả sáu thuộc ngoại lệ đã khóa và ABSTAIN vì thiếu bằng chứng.', 'EXPECTED_ABSTENTION_6_ANALYSIS.jsonl'),
    'A04': (not false, f'{len(false)} false correction mới theo hai chỉ số.', 'NEW_FALSE_CORRECTIONS.jsonl'),
    'A05': (not bad, f'{len(bad)} record bắt đầu phát hành và sai theo Gold trên PS-EM và VPM-EM. Chính sách áp dụng trên mẫu chính, gồm nhóm Gold chưa xác minh.', 'NEW_WRONG_PUBLICATIONS.jsonl'),
    'A06': (all(paired['overall'][x]['gained_verified_labels'] > 0 for x in tokens),
            f"{paired['overall']['ps_em']['gained_verified_labels']} dòng sai chuyển đúng trong nhóm nhãn có căn cứ nguồn.", 'GOLD_CORRECTED_91_COMPARISON.json'),
    'A07': (amount_unsupported == 0, f'{amount_unsupported} giả thuyết trong {src["table_findings"]["AMOUNT_PAIR_WITHOUT_VERIFIED_ITEM_LINK"]} bảng được phân giải qua đối sánh cặp số mà bằng chứng lưu chưa xác minh độc lập khoản mục và cột. Đủ trường trace chưa đủ để chứng minh phạm vi.', 'SOURCE_EVIDENCE_VALIDATION.json'),
    'A08': (all(not x.get('gold_scoring_performed', False) for x in (frozen, phase2)),
            'Snapshot và manifest inference xác định chỉ dùng bằng chứng nguồn. Danh sách ngoại lệ do bộ kiểm tra sau inference đọc.', 'ARTIFACT_CHAIN_VERIFICATION.json'),
    'A09': (len(frozen['output_file_sha256']) == 32, 'Snapshot ứng viên, khai báo dependencies, đầu vào và 32 hash đầu ra đã kiểm tra. Phase 3 dùng lại byte khớp với prediction freeze.', 'ARTIFACT_CHAIN_VERIFICATION.json'),
    'A10': (not phase2['final_accessed'] and not frozen['final_accessed'] and not chain['final_accessed'],
            'Chỉ dùng Development và hai split Adaptation. Hash Gold, release v1.0 và evaluator đối chiếu lại đều khớp.', 'ARTIFACT_CHAIN_VERIFICATION.json'),
    'A11': (all(paired['overall'][x]['net_correctness'] > 0 for x in tokens),
            'PS-EM và VPM-EM cùng có 91 sai → đúng, 6 đúng → sai, cải thiện ròng 85 dòng.', 'PAIRED_TRANSITION_SUMMARY.json'),
}
result = [{'criterion_id': c['id'], 'requirement': c['requirement'], 'observed': checks[c['id']][1],
           'supporting_artifact': checks[c['id']][2], 'result': 'PASS' if checks[c['id']][0] else 'FAIL'} for c in criteria['required']]
failed = [x['criterion_id'] for x in result if x['result'] == 'FAIL']
decision = 'RETAIN_V1_0' if failed else 'ACCEPT_V1_1'
save('ACCEPTANCE_REPORT.json', {'decision': decision, 'required_criteria': result, 'failed_criteria': failed,
     'acceptance_criteria_sha256': sha(a / 'ACCEPTANCE_CRITERIA_AMENDED.json'),
     'baseline_version_policy': 'PASS', 'baseline_support': 'BASELINE_COMPARISON.json',
     'human_final_approval': 'PENDING', 'method_freeze_manifest_created': False})


sample_names = {'development': 'Development', 'adaptation_dev': 'Adaptation dev', 'adaptation_test': 'Adaptation test',
                'adaptation_combined': 'Adaptation gộp', 'overall': 'Development + Adaptation'}


def pct(rate):
    return '—' if rate is None else f'{100*rate:.2f}%'.replace('.', ',')


def scored_ratio(p):
    return f"{p['n']}/{p['d']} ({pct(p['rate'])})"


table = []
for s, name in sample_names.items():
    for v, short in zip(methods, ('v1.0', 'v1.1')):
        p = m[s][v]['ps_em']
        assert p == m[s][v]['vpm_em']
        table.append(f"| {name} | {short} | {scored_ratio(p['extracted'])} | {scored_ratio(p['final'])} | "
                     f"{scored_ratio(p['corrected_mismatch_rate'])} | {scored_ratio(p['false_correction_rate'])} | {p['net_error_reduction']} |")

issued_table = []
for s, name in sample_names.items():
    for v, short in zip(methods, ('v1.0', 'v1.1')):
        t = m[s][v]
        p = t['ps_em']
        ds = t['decisions']
        issued_table.append(f"| {name} | {short} | {ds['KEEP_VERIFIED']} | {ds['RECONCILE']} | {ds['ABSTAIN']} | {p['correct_publications']} | "
           f"{p['wrong_publications']} | {scored_ratio(p['issuance_precision'])} | {scored_ratio(p['issuance_coverage'])} |")

mods = {'extracted': 'Extracted', 'rule_based': 'Rule-Based', 'semantic_v3_v1_0': 'Semantic V3 v1.0',
        'pre_hsv_v1_0': 'Pre-HSV v1.0', 'sgstr_v1_0': 'SG-STR v1.0', 'semantic_v3_v1_1': 'Semantic V3 v1.1',
        'pre_hsv_v1_1': 'Pre-HSV v1.1', 'sgstr_v1_1': 'SG-STR v1.1'}
baseline_table = []
for method, label in mods.items():
    cells = [label]
    for split in ('adaptation_dev', 'adaptation_test', 'adaptation_combined'):
        t = baselines['metrics'][split][method]['ps_em']
        cells.append(f"{pct(t['final']['rate'])} / {pct(t['issuance_precision']['rate'])} / {pct(t['issuance_coverage']['rate'])}")
    baseline_table.append('| ' + ' | '.join(cells) + ' |')

bp_table = []
for s in ('development', 'adaptation_dev', 'adaptation_test', 'overall'):
    for v, version in zip(methods, ('v1.0', 'v1.1')):
        x = cohort[s]['values'][v]
        c = Counter(x['counts'])
        bp_table.append(f"| {sample_names[s]} | {version} | {x['values']} | {c['RESOLVED_CORRECT']} | {c['RESOLVED_WRONG']} | "
                        f"{c['UNRESOLVED']} | {c['MISSING_HYPOTHESIS']} | {scored_ratio(x['resolution_rate'])} | {scored_ratio(x['resolution_precision'])} |")

sens_table = []
for s, n in sample_names.items():
    for subset, label in (('verified', 'Ngoài nhóm chưa xác minh'), ('unverified', 'Chưa xác minh')):
        t = sensitive[s][subset]
        sens_table.append(f"| {n} | {label} | {scored_ratio(t[methods[0]]['ps_em']['final'])} | {scored_ratio(t[methods[1]]['ps_em']['final'])} |")

text = f"""# Phase 3 SG-STR v1.1 Candidate — {decision}

Ngày 28/11/2026, giờ Việt Nam. v1.1 cải thiện 85 dòng đúng ròng trên mẫu chính, đồng thời tạo 36 công bố mới sai theo Gold đã khóa. Tiêu chí A05 cấm mọi công bố sai mới trên mẫu chính. A07 cũng chưa đạt vì dấu vết của một phần các quyết định dựa vào cặp số dư chưa chứng minh được phạm vi áp dụng. Kết quả Phase 3 đề xuất giữ SG-STR v1.0. Quyết định chính thức chờ người thực hiện khóa luận phê duyệt.

## Kiểm tra đầu vào và mẫu số

Chuỗi SHA-256 từ Phase 1, amendment, Phase 2, snapshot, Gold revision, evaluator và tám lượt inference đều khớp. Development dùng nguyên byte evaluator trong snapshot v1.0. Bản evaluator tại đường dẫn hiện tại chỉ khác ba đường dẫn đến cùng đầu vào. Adaptation dùng evaluator hiện tại đã khớp hash. Lượt chấm song song từng gặp giới hạn bộ nhớ khi đọc evidence. Các lượt còn thiếu đã được chấm tuần tự từ cùng predictions đã khóa, với log lỗi ban đầu được giữ riêng.

| Tập | Dòng inference | HUMAN_APPROVED được chấm | EXCLUDED |
|---|---:|---:|---:|
| Development | 812 | 812 | 0 |
| Adaptation dev | 1.936 | 1.926 | 10 |
| Adaptation test | 1.003 | 997 | 6 |
| Adaptation gộp | 2.939 | 2.923 | 16 |

Mọi số tham chiếu v1.0 trong yêu cầu đều khớp khi chấm lại. Adaptation test đã được quan sát trong quá trình phát triển v1.1. Final v1/v2 không được truy cập.

## Độ đúng cuối cùng và khả năng sửa

PS-EM và VPM-EM theo dòng trùng kết quả trong các phép so sánh SG-STR dưới đây. Mẫu số tỷ lệ thu hồi là số mismatch Extracted. Mẫu số tỷ lệ false correction là số dòng đúng Extracted. Giảm lỗi ròng là số dòng cuối đúng trừ số dòng Extracted đúng.

| Tập | Resolver | Extracted PS/VPM-EM | Final PS/VPM-EM | Sửa đúng / mismatch | False correction / Extracted đúng | Giảm lỗi ròng |
|---|---|---:|---:|---:|---:|---:|
{chr(10).join(table)}

| Tập | Resolver | KEEP_VERIFIED | RECONCILE | ABSTAIN | Phát hành đúng | Phát hành sai | Precision | Coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(issued_table)}

## Phân giải BEGIN_PERIOD

Báo cáo dùng 215 value/hypothesis đã khóa trong Phase 1. Báo cáo cấp record, quy tắc phân giải và reason codes nằm trong `BEGIN_PERIOD_COMPARISON.json`. TPR đo một giá trị, còn quyết định cuối cần đúng cả dòng.

| Tập | Phiên bản | Số value | Phân giải đúng | Phân giải sai theo Gold | Chưa phân giải | Thiếu giả thuyết | Tỷ lệ phân giải | Precision phân giải |
|---|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(bp_table)}

- **127 công bố mới.** Cả 127 là HUMAN_APPROVED và chuyển sang RECONCILE. 91 dòng đúng trên hai chỉ số, 36 sai theo Gold đã khóa. 36 dòng gồm 27 BID và 9 GAS. Toàn bộ 36 nằm trong cohort Gold chưa xác minh ở cấp bảng. Tệp JSONL ghi mệnh đề, ứng viên được nhận và loại, ngày, HSV/TCC và correctness cuối.
- **16 công bố bị rút.** Cả 16 là HUMAN_APPROVED, trùng đủ với 16 fallback sai trong cohort Phase 1. Cả 16 công bố sai được loại bỏ. Độ đúng cuối cùng của 16 dòng vẫn sai vì evaluator giữ Extracted khi ABSTAIN.
- **Sáu ngoại lệ Development.** R100409–R100414 chuyển từ đúng sang sai trên PS-EM và VPM-EM. Giá trị tham chiếu vẫn là 31/12/2024. Trace xác nhận UNRESOLVED và ABSTAIN toàn dòng, không có phát hành một phần.
- **149 dòng xung đột.** Không còn lý do TABLE_AS_OF_DATE_CONFLICT ở 149 dòng. 127 dòng phân giải và phát hành. Còn 22 dòng ABSTAIN với 22 value chưa phân giải và hai value thiếu giả thuyết trong tổng 151 value. 91 dòng đúng ở cấp TPR và toàn dòng, 36 dòng sai theo Gold. Không có dòng đã phân giải BEGIN_PERIOD trong nhóm 149 bị chặn ở tầng sau. Cả 91 dòng đã hiệu chỉnh Gold được phục hồi đúng toàn dòng.

## Chất lượng bằng chứng và độ nhạy Gold

55 giả thuyết trên 13 vùng bảng dựa vào cặp số dư. Sáu vùng có từ khóa khoản mục trùng với một dòng duy nhất trên báo cáo chính. Bảy vùng chưa có xác nhận độc lập khoản mục từ dấu vết đối chiếu. Ví dụ BID trang 36 lặp cặp tổng 2.501.807.043 và 2.372.955.074 qua nhiều bảng phân tích cho vay. Cặp số hỗ trợ liên hệ với khoản mục cho vay khách hàng nhưng riêng nó không định danh bảng con. Ở GAS trang 36, cặp 11.798.754.947 và 26.909.177.977 khớp tổng chi phí chờ phân bổ ngắn hạn, trong khi các dòng con có khoản mục khác. Cần dùng tiêu đề mục, quan hệ tổng–chi tiết và tiêu đề cột để xác minh phạm vi. Source audit lưu dòng OCR, trang, bbox, thứ tự, dấu số, các vị trí trùng và dấu hiệu trình bày lại. Dấu vết hiện tại chưa liên kết hai thành phần của cặp số với ngày cột của báo cáo chính. Cả 36 công bố mới sai theo Gold đi qua cơ chế cặp số dư. Kết quả chấm không xác định ngày nguồn thật của nhóm nhãn chưa xác minh.

| Tập | Nhóm Gold cố định | v1.0 đúng | v1.1 đúng |
|---|---|---:|---:|
{chr(10).join(sens_table)}

91 cải thiện thuộc nhóm có căn cứ nguồn. Số cải thiện riêng trong nhóm chưa xác minh bằng 0. Tất cả nhãn giữ nguyên trong mẫu chính. Ngoài nhóm chưa xác minh, Adaptation test cải thiện từ 716/913 lên 807/913 và giữ 10 công bố sai.

## Baselines và ablations trên Adaptation

Mỗi ô trình bày Final PS-EM / issuance precision / issuance coverage. Báo cáo JSON lưu cả VPM-EM, số đếm và mẫu số. Semantic V3 v1.0 trên Adaptation dev dùng predictions bổ sung ở Phase 2. Development dành cho cặp chính v1.0/v1.1 và Extracted. Bộ khóa Phase 2 không có cấu hình đối chứng Development tương ứng với định nghĩa đã duyệt, nên các ô đó được đánh dấu thiếu.

| Phương pháp | Adaptation dev | Adaptation test | Adaptation gộp |
|---|---:|---:|---:|
{chr(10).join(baseline_table)}

- **Resolver BEGIN_PERIOD.** SG-STR v1.0 và v1.1 giữ cùng cấu hình ở các bước downstream. Development giảm sáu dòng đúng, Adaptation dev giữ nguyên và Adaptation test tăng 91 dòng đúng.
- **Publication gate.** Semantic V3 v1.1 và Pre-HSV v1.1 cùng resolver và parent-membership contract. Adaptation test đều đúng 807/997. Bật gate giảm coverage từ 68,41% xuống 47,54%, precision giảm từ 91,94% xuống 88,40%, và số công bố sai đều 55.
- **HSV.** Pre-HSV v1.1 và SG-STR v1.1 cùng resolver và publication gate. Trên Adaptation test, HSV giữ 807/997 đúng, giảm công bố sai từ 55 xuống 46, precision tăng từ 88,40% lên 89,20%, coverage giảm từ 47,54% xuống 42,73%.

## Quyết định

| Tiêu chí | Kết quả |
|---|---|
{chr(10).join(f"| {x['criterion_id']} | {x['result']} |" for x in result)}

**{decision}**. Giữ artifacts của ứng viên để truy vết nghiên cứu. Phase 3 kết thúc ở bước đề xuất phiên bản. Chưa tạo METHOD_FREEZE_MANIFEST.json chính thức hay chạy Final Independent Evaluation.
"""
with (out / 'PHASE_3_REPORT.md').open('x', encoding='utf-8', newline='\n') as file:
    file.write(text)

inputs = [p2 / n for n in ('PHASE_2_MANIFEST.json', 'PREDICTION_FREEZE_MANIFEST.json', 'INFERENCE_MANIFEST.json', 'AMENDMENT_APPROVAL.json')]
inputs += [p1 / n for n in ('PHASE_1_FINAL_MANIFEST.json', 'BEGIN_PERIOD_CONTRACT_FINAL.md', 'BASELINE_VERSION_POLICY_FINAL.md', 'UNVERIFIED_OPENING_DATE_COHORT.json')]
inputs += [a / n for n in ('PHASE_1_AMENDMENT_MANIFEST.json', 'ACCEPTANCE_CRITERIA_AMENDED.json', 'BEGIN_PERIOD_TEST_PLAN_AMENDED.md', 'EXPECTED_EVIDENCE_ABSTENTION_COHORT.jsonl')]
inputs += [rev / 'manifest.json', b / 'src/evaluation/evaluator.py']
artifacts = [f for f in out.iterdir() if f.is_file() and f.name != 'PHASE_3_MANIFEST.json']
artifacts += [f for f in (out / 'scored').glob('*/*/*') if f.name.startswith(('gold_evaluation_', 'candidate_outcomes.', 'evaluation_summary.'))]
save('PHASE_3_MANIFEST.json', {'status': decision, 'date_local': '2026-11-28', 'timezone': 'Asia/Saigon',
     'final_approval': 'PENDING', 'failed_criteria': failed, 'method_freeze_manifest_created': False,
     'final_accessed': False, 'inference_executed': False, 'changed_gold': False, 'changed_predictions': False,
     'inputs_sha256': {str(f.relative_to(b)).replace('\\', '/'): sha(f) for f in inputs},
     'artifacts_sha256': {str(f.relative_to(out)).replace('\\', '/'): sha(f) for f in sorted(artifacts)}})
print(decision, failed)
