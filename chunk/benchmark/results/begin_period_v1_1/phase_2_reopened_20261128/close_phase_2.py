from collections import Counter
import hashlib
import json
from pathlib import Path
import re


out = Path(__file__).resolve().parent
regression = out / 'locked_regression'
phase_1 = out.parent / 'phase_1'
amendment = out.parent / 'phase_1_amendment_reopening_20261128'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def test_result(label, name, expected):
    path = out / name
    blob = path.read_bytes()
    log = blob.decode('utf-16' if blob.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    assert re.search(rf'\b{expected} passed\b', log) and not re.search(r'\b\d+ (?:failed|skipped|errors?)\b', log)
    return {'test_suite': label, 'passed': expected, 'failed': 0, 'skipped': 0, 'log': name, 'log_sha256': sha(path)}


tests = [test_result('Lịch sử với snapshot v1.0', 'v1_0_frozen_suite.log', 110),
         test_result('BEGIN_PERIOD với snapshot ứng viên', 'v1_1_locked_source_tests.log', 22)]
reg = load(regression / 'REGRESSION_REPORT.json')
fixture = load(regression / 'FIXTURE_VERIFICATION_REPORT.json')
freeze = load(out / 'PREDICTION_FREEZE_MANIFEST.json')
assert reg['unexpected_changes'] == reg['fixture_failures'] == fixture['failed'] == fixture['not_reached'] == 0
assert (regression / 'UNEXPECTED_CHANGES.jsonl').stat().st_size == 0
assert len(fixture['record_checks']) == 29 and all(f['passed'] for f in fixture['record_checks'])
assert Counter(f['fixture'] for f in fixture['record_checks']) == {'BP13': 23, 'BP20': 6}
assert len(reg['runs']) == 3 and sum(r['input_and_output_records'] for r in reg['runs'].values()) == 3751
assert freeze['inference_runs'] == 8 and not freeze['gold_scoring_performed'] and not freeze['final_accessed']
assert sha(out / 'INFERENCE_MANIFEST.json') == freeze['inference_manifest_sha256']
assert sha(out / 'sgstr_v1_1_candidate_locked_source.tar.gz') == freeze['candidate_snapshot_sha256']
for name, digest in freeze['output_file_sha256'].items():
    assert sha(out / name) == digest, name

with (regression / 'CHANGED_RECORDS.jsonl').open(encoding='utf-8') as stream:
    changes = [json.loads(line) for line in stream]
assert len(changes) == reg['changed_records']
publish_changes = Counter(c['split'] for c in changes if c['before_decision'] != c['after_decision'])
released = Counter(c['split'] for c in changes if c['before_decision'] == 'ABSTAIN' and c['after_decision'] in ('RECONCILE', 'KEEP_VERIFIED'))
withheld = Counter(c['split'] for c in changes if c['before_decision'] in ('RECONCILE', 'KEEP_VERIFIED') and c['after_decision'] == 'ABSTAIN')
outside = sum(r['input_and_output_records'] - r['begin_period_rows'] for r in reg['runs'].values())

save(out / 'UNIT_TEST_REPORT.json', {
    'suites': tests, 'total': {'passed': sum(t['passed'] for t in tests), 'failed': 0, 'skipped': 0},
    'preliminary_mixed_version_run': {'log': 'v1_1_archived_suite.log', 'failed': 2,
      'causes': ['Thiếu prompt fixture trong thư mục thử', 'Fixture lịch sử chỉ cấp bằng chứng cho fallback v1.0'],
      'disposition': 'Bộ cũ được chạy trọn vẹn trên v1.0. Kiểm thử atomic riêng của v1.1 kiểm tra cả nguồn đã xác minh và nguồn thiếu bằng chứng.'},
})

names = {'development': 'Development', 'adaptation_dev': 'Adaptation dev', 'adaptation_test': 'Adaptation test'}
table = '\n'.join(
    f"| {names[k]} | {r['input_and_output_records']:,} | {r['begin_period_rows']} | {publish_changes[k]} | {released[k]} | {withheld[k]} |"
    for k, r in reg['runs'].items()
)
report = f'''# SG-STR v1.1 Candidate — PHASE_2_READY

Ngày 28/11/2026, giờ Việt Nam. Amendment Phase 1 đã được phê duyệt trong hội thoại và gắn với SHA-256 trong `AMENDMENT_APPROVAL.json`. Phase 2 dùng hồ sơ Phase 1 cuối cùng và các điều chỉnh test plan, tiêu chí chấp nhận đã phê duyệt. Toàn bộ hash được đối chiếu lại trước khi đóng phase.

## Phân giải BEGIN_PERIOD

Ứng viên liên kết ngày với đúng mệnh đề và đối tượng báo cáo, sau đó xác minh bằng chứng áp dụng cho bảng và cột đầu kỳ. Mỗi giả thuyết lưu trạng thái `APPLICABLE`, `NOT_APPLICABLE` hoặc `UNVERIFIED` của từng ứng viên cùng dấu vết nguồn. Resolver chỉ phát hành khi còn đúng một ngày áp dụng và không có bằng chứng chưa xác minh có thể đổi ngày. Trường hợp chưa phân giải kích hoạt atomic `ABSTAIN`.

Phạm vi thuyết minh được xác minh bằng tiêu đề hoặc liên kết với cặp số dư trong báo cáo tình hình tài chính. Hiệu quả của liên kết này với cách trình bày khác cần được đánh giá bằng dữ liệu và tiêu chí của phase chấm điểm. Chi tiết phạm vi chỉnh sửa và bản vá nằm trong `IMPLEMENTATION_DIFF.md` và `implementation_locked.patch`.

## Kiểm thử và hồi quy

| Bộ dữ liệu | Record đối chiếu | Dòng có BEGIN_PERIOD thay đổi trace hoặc đầu ra | Đổi quyết định | ABSTAIN → phát hành | Phát hành → ABSTAIN |
|---|---:|---:|---:|---:|---:|
{table}

- {outside:,} dòng ngoài BEGIN_PERIOD khớp toàn bộ decisions và source evidence với v1.0. SRL khớp trên cả ba tập. Với các dòng trong phạm vi, đã đối chiếu kỳ đề xuất, kỳ phát hành, thứ tự value-period và các giả thuyết ngoài BEGIN_PERIOD cùng được thực thi ở hai phiên bản.
- {reg['begin_period_traces']} trace BEGIN_PERIOD được kiểm tra. {reg['atomic_abstentions_checked']} trường hợp chưa phân giải giữ `ABSTAIN` toàn dòng và không phát hành ánh xạ một phần. `UNEXPECTED_CHANGES.jsonl` trống.
- 29/29 giả thuyết bắt buộc đạt. Sáu giả thuyết ADP Q2/2025 thuộc nhóm đã khóa trả `UNRESOLVED` và `ABSTAIN` vì thiếu bằng chứng nguồn đã xác minh. 23 giả thuyết ADP Q2/2026 giữ nguyên ngày, quyết định và ánh xạ kỳ. Danh sách nhóm ngoại lệ chỉ có trong môi trường đối chiếu sau inference.
- Suite v1.0 đạt 110/110. Suite chuyên biệt v1.1 đạt 22/22. Không bỏ qua test trong hai suite chính thức. Lượt thử ghép suite lịch sử với môi trường ứng viên từng thiếu prompt fixture và có một test đặt kỳ vọng theo fallback v1.0. Hai suite chính thức xác nhận hành vi theo đúng phiên bản.

Các cột đổi quyết định mô tả hành vi của inference. Độ đúng, false correction và unsafe publication chỉ được xác định trong Phase 3 bằng evaluator và cùng Gold revision.

## Baseline và khóa predictions

Semantic V3 v1.0 Adaptation dev đã tái tạo 1.936 records từ snapshot v1.0, với `SEMANTIC_V3`, publication gate tắt và `pre_verified_membership`. Trên cả hai split Adaptation, SG-STR v1.1 và Pre-HSV v1.1 cùng bật publication gate và dùng cùng resolver. Semantic V3 v1.1 được lưu riêng với publication gate tắt. Predictions, source evidence và page-processing của tám lượt chạy có SHA-256 trong `PREDICTION_FREEZE_MANIFEST.json`. Đã kiểm tra đủ `chunk_id` theo đầu vào và theo tham chiếu, không trùng trong mỗi lượt chạy.

Hash của release v1.0, Gold gốc, Gold revision và evaluator khớp hồ sơ Phase 1. Runners chạy trong thư mục riêng chứa mã nguồn, PDF, OCR cache, chunks và registry tối thiểu. Không có Gold labels, annotation worklists hoặc kết quả chấm điểm trong môi trường chạy. Final không được truy cập. Phase 2 không chấm Gold.

**PHASE_2_READY**. Dừng tại Gate 2 để chờ duyệt comparative evaluation. Trạng thái này xác nhận sẵn sàng chấm ứng viên đã khóa.
'''
with (out / 'PHASE_2_REPORT.md').open('x', encoding='utf-8', newline='\n') as stream:
    stream.write(report)

artifacts = [out / n for n in ('AMENDMENT_APPROVAL.json', 'IMPLEMENTATION_DIFF.md', 'implementation_locked.patch',
             'SGSTR_V1_1_CHANGELOG.md', 'UNIT_TEST_REPORT.json', 'BASELINE_INFERENCE_MANIFEST.json',
             'INFERENCE_MANIFEST.json', 'PREDICTION_FREEZE_MANIFEST.json', 'PHASE_2_REPORT.md', 'REPLAY.md',
             'run_candidate_locked.py', 'verify_candidate_locked.py', 'freeze_locked_predictions.py', 'close_phase_2.py',
             'sgstr_v1_1_candidate_locked_source.tar.gz', 'dependencies.json', 'environment_inventory.json')]
artifacts += sorted(regression.glob('*'))
inputs = [phase_1 / n for n in ('PHASE_1_FINAL_MANIFEST.json', 'BEGIN_PERIOD_CONTRACT_FINAL.md', 'BASELINE_VERSION_POLICY_FINAL.md')]
inputs += [amendment / n for n in ('PHASE_1_AMENDMENT_MANIFEST.json', 'ACCEPTANCE_CRITERIA_AMENDED.json',
                                 'BEGIN_PERIOD_TEST_PLAN_AMENDED.md', 'EXPECTED_EVIDENCE_ABSTENTION_COHORT.jsonl')]
save(out / 'PHASE_2_MANIFEST.json', {
    'status': 'PHASE_2_READY', 'phase_3_approval': 'PENDING_USER_APPROVAL', 'date_local': '2026-11-28',
    'timezone': 'Asia/Saigon', 'candidate_version': 'SG-STR v1.1 Candidate', 'verified_v1_0_snapshot_files': 168,
    'gold_revision_sha256': freeze['gold_revision_sha256_before_scoring'], 'gold_scoring_performed': False,
    'final_accessed': False, 'regression': reg,
    'inputs_sha256': {p.relative_to(out.parent).as_posix(): sha(p) for p in inputs},
    'outputs_sha256': {p.relative_to(out).as_posix(): sha(p) for p in artifacts},
})
print('PHASE_2_READY', dict(publish_changes), dict(released), dict(withheld))
