"""Versioned working-schema migration. Never approves, evaluates or annotates support."""
from __future__ import annotations
import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path
import zipfile

from experiments.rq2.annotation.validation.validate_rq2_support import ROOT, SUPPORT, load, sha

AUDIT = ROOT / "data/gold/rq2/audit_trail/adjudication_standardization_20261014"
RULE = "SUM_COMPONENTS_TO_UNIT_TOTAL"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in data)
            if path.suffix == ".jsonl" else json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    path.write_text(text, encoding="utf-8")


def snapshot():
    if (AUDIT / "before.zip").exists():
        raise SystemExit("Snapshot already exists: refusing overwrite")
    protected = load(SUPPORT / "protected_inputs.json")
    assert all(sha(ROOT / e["path"]) == e["sha256"] for e in protected)
    paths = [p for p in SUPPORT.iterdir() if p.is_file()]
    paths += [ROOT / name for name in ["experiments/rq2/annotation/validation/validate_rq2_support.py", "experiments/rq2/annotation/validation/rq2_sum_validation.py",
        "tests/rq2/test_validate_rq2_support.py", "tests/rq2/test_rq2_sum_validation.py", "tests/rq2/test_rq2_support_batch.py",
        "experiments/rq2/annotation/support/rq2_support_batch.py", "experiments/maintenance/migrate_rq2_sum_scope.py", "data/gold/rq2/README.md", "data/gold/rq2/audit_trail/README.md"]]
    history = {p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT / "data/gold/rq2/audit_trail").rglob("*") if p.is_file()}
    AUDIT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(AUDIT / "before.zip", "x", compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, p.relative_to(ROOT).as_posix())
    hashes = {p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        assert all(hashlib.sha256(z.read(n)).hexdigest() == h for n,h in hashes.items())
    write(AUDIT / "starting_state.json", dict(date="2026-10-14", files=hashes,
        protected_inputs=protected, prior_audit_hashes=history, archive_sha256=sha(AUDIT / "before.zip")))
    print("Snapshot verified; all protected inputs match")


def queue():
    # Previous dated queues are historical and must never be regenerated in-place.
    rows = load(SUPPORT / "needs_review.jsonl")
    write(AUDIT / "human_adjudication_queue.jsonl", [dict(r,
        queue_source="data/gold/rq2/support_annotation/needs_review.jsonl") for r in sorted(rows,
            key=lambda r:(r["query_id"], r["unit_id"], r["review_id"]))])


def migrate():
    from collections import Counter
    import shutil
    import tempfile
    from experiments.rq2.annotation.validation.validate_rq2_support import Validator
    baseline = load(AUDIT / "starting_state.json")
    for name,digest in baseline["files"].items():
        if name.startswith("data/gold/rq2/support_annotation/") and not name.endswith("annotation_guideline.md"):
            assert sha(ROOT / name) == digest, f"Concurrent edit: {name}; stop before overwriting"
    assert all(sha(ROOT / e["path"]) == e["sha256"] for e in baseline["protected_inputs"])
    registry = load(SUPPORT / "inference_rules.jsonl")
    assert not any((r["rule_id"],r["rule_version"]) == (RULE,"1.1") for r in registry)
    old = next(r for r in registry if r["rule_id"] == RULE)
    rule = copy.deepcopy(old)
    rule.update(rule_version="1.1", schema_version="1.3", created_date="2026-10-14",
        supersedes_rule=dict(rule_id=RULE,rule_version="1.0"), eligible_unit_types=["NUMERIC_FACT"],
        target_quantity_kind="TOTAL", required_relation_types=["SOURCE_TABLE_COMPONENTS","CLOSED_SOURCE_LIST"],
        human_semantic_approval_required=True,
        usage_scope_note="Chỉ NUMERIC_FACT là đại lượng tổng xác định. SUM không chứng minh composition, không thay accounting identity/conversion/domain relation chưa đăng ký. Vẫn chờ người dùng duyệt.",
        conflict_policy_note="ALLOW_VERIFIED_TOTAL_OCR_ONLY chỉ cho phép xem xét application; không tự chấp nhận tổng OCR sai hoặc tạo FULL support.")
    rule["applicability_conditions"] = [
        "UNIT-TYPE: Required unit có thật, unit_type=NUMERIC_FACT và là tổng mục tiêu xác định; quantity_kind=TOTAL, definition đúng mô tả unit đã chốt.",
        "HUMAN-SEMANTICS: Người duyệt phải xác nhận định danh tổng, composition đóng/đủ, không chồng lấn, quan hệ độc lập, không chọn theo đáp án và không còn xung đột."] + rule["applicability_conditions"]
    rule["failure_modes"] += ["NARRATIVE_ASSERTION hoặc numeric fact không phải tổng.",
        "Cờ complete=true không có quyết định chính thức; lời ghi chú OCR không phải phê duyệt."]
    registry.append(rule)
    needs = load(SUPPORT / "needs_review.jsonl")
    note_types_before = dict(Counter(type(n.get("human_decision")).__name__ for n in needs))
    assert all(n.get("human_decision") is None or isinstance(n["human_decision"],str) for n in needs)
    for n in needs:
        assert n.get("human_adjudication") is None, "Do not overwrite an existing decision"
        n.setdefault("human_adjudication", None)
        n.setdefault("human_adjudication_history", [])
        if n["review_id"] in {"Q017_U1_SUM_RULE_APPROVAL", "Q017_U1_SUM_APPLICATION_C21"}:
            n["rule_version"] = "1.1"
            n["adjudication_scope"] = "RULE_APPROVAL" if n["review_id"].endswith("RULE_APPROVAL") else "INFERENCE_APPLICATION"
            if n["adjudication_scope"] == "RULE_APPROVAL":
                n["issue"] = "Duyệt riêng SUM_COMPONENTS_TO_UNIT_TOTAL 1.1, chỉ NUMERIC_FACT có tổng xác định, và chính sách ALLOW_VERIFIED_TOTAL_OCR_ONLY. Chính sách chỉ cho phép xem xét, không tự chấp nhận application."
        elif n["review_id"] == "Q017_U1_OCR_VALUE_VERIFICATION_C21":
            n["adjudication_scope"] = "OCR_VERIFICATION"
            n["adjudication_request"] = dict(raw_ocr_value="55.857.246.173.846", user_reported_pdf_value="55.557.246.173.846",
                discrepancy_vnd=300000000000, requested_finding="OCR_ERROR_CONFIRMED",
                note="Thông tin cần người dùng xác nhận chính thức. Không phải decision CONFIRMED, không tự điền reviewer/date/source.")
    audits = load(SUPPORT / "inference_audit.json")
    app = next(a for a in audits if a.get("inference_application_id") == "Q017_U1_SUM_APPLICATION_C21")
    assert app["rule_version"] == "1.0" and app["application_approval_status"] == "PENDING_HUMAN_REVIEW" and app["proposal_only"] is True
    app.setdefault("revision_history", []).append(dict(date="2026-10-14", action="EXPLICIT_RULE_VERSION_MIGRATION_NO_APPROVAL",
        before=dict(rule_id=RULE,rule_version="1.0",guideline_version=app.get("guideline_version"),target_identity=copy.deepcopy(app["target_identity"])),
        after=dict(rule_id=RULE,rule_version="1.1",guideline_version="1.3"),
        source_snapshot="data/gold/rq2/audit_trail/adjudication_standardization_20261014/before.zip"))
    app.update(rule_version="1.1", guideline_version="1.3")
    app["target_identity"].update(quantity_kind="TOTAL",definition=app["required_unit"]["description"])
    app["composition"]["relation_type"] = "SOURCE_TABLE_COMPONENTS"
    app["conflict"]["ocr_adjudication_ref"] = None
    payloads = {"inference_rules.jsonl":registry, "needs_review.jsonl":needs, "inference_audit.json":audits}
    with tempfile.TemporaryDirectory(prefix="rq2_adjudication_stage_") as staging:
        stage = Path(staging)
        for name in ("blinded_worklist.jsonl","pair_support_review.jsonl","unit_support_draft.jsonl"):
            shutil.copyfile(SUPPORT / name, stage / name)
        for name, data in payloads.items():
            write(stage / name,data)
        validator = Validator(load(ROOT / "data/gold/rq2/query_requirements.jsonl"),
            load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"),registry)
        validator.pilot(stage)
        report = validator.report()
        write(AUDIT / "staged_validation.json",report)
        assert report["machine_status"] == "PASS", report["counts"]
    for name,data in payloads.items():
        write(SUPPORT / name,data)
    queue()
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        old_guide = z.read("data/gold/rq2/support_annotation/annotation_guideline.md").decode("utf-8-sig")
    guide = (SUPPORT / "annotation_guideline.md").read_text(encoding="utf-8")
    (AUDIT / "guideline_v1.2_to_v1.3.diff").write_text("".join(difflib.unified_diff(old_guide.splitlines(True),guide.splitlines(True),fromfile="guideline-1.2",tofile="guideline-1.3")),encoding="utf-8")
    write(AUDIT / "rule_registry_diff.json", dict(strategy="EXACT_RULE_ID_AND_VERSION_NO_FALLBACK",
        old_rule_records_unchanged=True, added_rule=rule, migrated_application_id=app["inference_application_id"],
        application_before_rule_version="1.0", application_after_rule_version="1.1"))
    write(AUDIT / "migration_state.json", dict(status="MIGRATED_PENDING_HUMAN_REVIEW",guideline_version="1.3",
        note_types_before=note_types_before,note_types_after=dict(Counter(type(n.get("human_decision")).__name__ for n in needs)),
        authority="data/gold/rq2/support_annotation/needs_review.jsonl",created_decisions=0,new_review_records=0))
    print("Migrated pending schema and exact rule version; no decisions, labels or support sets changed")


def verify():
    """Audit the migration, not Gold acceptance. Refuses to overwrite completed reports."""
    import re
    import subprocess
    import sys
    from collections import Counter
    from experiments.rq2.annotation.validation.validate_rq2_support import Validator
    if (AUDIT / "verification.json").exists():
        raise SystemExit("Completed verification exists; preserve history and create a new audit for further changes")
    baseline = load(AUDIT / "starting_state.json")
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        prefix = "data/gold/rq2/support_annotation/"
        def previous(name):
            text = z.read(prefix+name).decode("utf-8-sig")
            return [json.loads(s) for s in text.splitlines() if s.strip()] if name.endswith(".jsonl") else json.loads(text)
        old_needs, old_audits, old_rules = [previous(n) for n in ("needs_review.jsonl","inference_audit.json","inference_rules.jsonl")]
        old_guide = z.read(prefix+"annotation_guideline.md").decode("utf-8-sig")
    protected = [dict(e,matches=sha(ROOT / e["path"]) == e["sha256"]) for e in baseline["protected_inputs"]]
    assert all(e["matches"] for e in protected)
    assert sha(AUDIT / "before.zip") == baseline["archive_sha256"]
    for name in ("protected_inputs.json","blinded_worklist.jsonl","pair_support_review.jsonl","unit_support_draft.jsonl"):
        assert sha(SUPPORT / name) == baseline["files"][prefix+name], name
    history_results = [dict(path=n,sha256=h,matches=sha(ROOT / n) == h) for n,h in baseline["prior_audit_hashes"].items() if n != "data/gold/rq2/audit_trail/README.md"]
    assert all(r["matches"] for r in history_results)
    needs, audits, rules = [load(SUPPORT / n) for n in ("needs_review.jsonl","inference_audit.json","inference_rules.jsonl")]
    assert len(needs) == len(old_needs) == 199 and len(audits) == len(old_audits) == 15
    assert rules[:len(old_rules)] == old_rules and len(rules) == 7
    old_by_id = {r["review_id"]:r for r in old_needs}
    assert all(r.get("human_decision") == old_by_id[r["review_id"]].get("human_decision") for r in needs)
    assert all(r["human_adjudication"] is None and r["human_adjudication_history"] == [] for r in needs)
    for before,after in zip(old_audits,audits):
        if before.get("query_id") != "Q017":
            assert before == after
        else:
            assert all(after.get(k) == before.get(k) for k in ("proposal_only","application_approval_status","support_type","chunk_ids","proposed_joint_set","operands","inference_result","human_approval"))
    q001 = next(r for r in needs if r["query_id"] == "Q001")
    assert {k:v for k,v in q001.items() if k not in {"human_adjudication","human_adjudication_history"}} == old_by_id[q001["review_id"]]
    req = load(ROOT / "data/gold/rq2/query_requirements.jsonl")
    pool = load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl")
    digests = {p.name:sha(p) for p in SUPPORT.iterdir() if p.is_file()}
    validator = Validator(req,pool,rules)
    validator.pilot(SUPPORT)
    validation = validator.report()
    assert validation["machine_status"] == "PASS" and validation["status"] == "HUMAN_REVIEW_REQUIRED"
    final_validator = Validator(req,pool,rules,final=True)
    final_validator.pilot(SUPPORT)
    final = final_validator.report()
    assert final["machine_status"] == "FAIL"
    assert all(sha(SUPPORT / n) == h for n,h in digests.items())
    validation["inputs_unchanged_during_validation"] = True
    validation["validated_artifact_sha256"] = {n:digests[n] for n in ("blinded_worklist.jsonl","pair_support_review.jsonl","unit_support_draft.jsonl","needs_review.jsonl","inference_audit.json","inference_rules.jsonl","annotation_guideline.md","protected_inputs.json")}
    runs = []
    for pattern in ("test_validate_rq2_support.py","test_rq2_sum_validation.py","test_rq2_support_batch.py","test_rq2_adjudication.py"):
        command = [sys.executable,"-X","utf8","-m","unittest","discover","-s","scripts","-p",pattern]
        run = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
        match = re.search(r"Ran (\d+) tests?",run.stderr+run.stdout)
        runs.append(dict(pattern=pattern,returncode=run.returncode,tests=int(match[1]) if match else 0,stdout=run.stdout,stderr=run.stderr))
        assert run.returncode == 0, runs[-1]
    # Regression: the old CLI must stop before writing a historical queue/report.
    old_cli = subprocess.run([sys.executable,"-X","utf8","-m","experiments.maintenance.migrate_rq2_sum_scope","queue"],cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
    assert old_cli.returncode != 0 and "Historical SUM migration is frozen" in old_cli.stderr + old_cli.stdout
    assert all(sha(ROOT / r["path"]) == r["sha256"] for r in history_results)
    queue()
    queue_rows = load(AUDIT / "human_adjudication_queue.jsonl")
    assert [{k:v for k,v in r.items() if k != "queue_source"} for r in queue_rows] == sorted(needs,key=lambda r:(r["query_id"],r["unit_id"],r["review_id"]))
    assert not (ROOT / "data/gold/rq2/unit_support.jsonl").exists()
    assert not any((ROOT / "data/output/rq2").iterdir())
    write(AUDIT / "validation.json",validation)
    write(AUDIT / "final_gold_guard.json",final)
    guide = (SUPPORT / "annotation_guideline.md").read_text(encoding="utf-8")
    (AUDIT / "guideline_v1.2_to_v1.3.diff").write_text("".join(difflib.unified_diff(old_guide.splitlines(True),guide.splitlines(True),fromfile="guideline-1.2",tofile="guideline-1.3")),encoding="utf-8")
    app = next(a for a in audits if a.get("query_id") == "Q017")
    q017 = [dict(review_id=n["review_id"],scope=n.get("adjudication_scope"),human_adjudication=n.get("human_adjudication"),status=n["status"],
        human_decision=n.get("human_decision"),rule_version=n.get("rule_version"),request=n.get("adjudication_request")) for n in needs if n.get("query_id") == "Q017" and n.get("adjudication_scope")]
    assert len(q017) == 3 and all(n["human_adjudication"] is None for n in q017)
    write(AUDIT / "q017_decision_status.json",q017)
    change_log = []
    for n in needs:
        before = old_by_id[n["review_id"]]
        changed = {k:dict(before=before.get(k),after=v) for k,v in n.items() if k not in before or v != before[k]}
        if changed:
            change_log.append(dict(file="needs_review.jsonl",review_id=n["review_id"],changes=changed,human_decision_preserved=True))
    change_log.append(dict(file="inference_audit.json",application_id=app["inference_application_id"],before=next(a for a in old_audits if a.get("query_id") == "Q017"),after=app))
    write(AUDIT / "record_change_log.json",change_log)
    manifest = load(SUPPORT / "annotation_manifest.json")
    manifest.setdefault("prior_methodology_revisions",[]).append(copy.deepcopy(manifest.get("methodology_revision")))
    manifest["methodology_revision"] = dict(guideline_version="1.3",status="PENDING_HUMAN_APPROVAL",date="2026-10-14",
        rule_id=RULE,rule_version="1.1",technical_validation="PASS",semantic_validation="HUMAN_REVIEW_REQUIRED",
        latest_report=(AUDIT / "migration_report.md").relative_to(ROOT).as_posix(),
        latest_review_queue=(AUDIT / "human_adjudication_queue.jsonl").relative_to(ROOT).as_posix())
    manifest["adjudication_standardization"] = dict(schema_version="1.0",authority="data/gold/rq2/support_annotation/needs_review.jsonl",
        approval_projection="human_approval.adjudication_ref",notes_type="string|null",formal_decisions_created=0,
        date="2026-10-14",rule_reference_key=["rule_id","rule_version"],pending_review_records=len(needs),
        snapshot=(AUDIT / "before.zip").relative_to(ROOT).as_posix())
    manifest["latest_validation_report"] = (AUDIT / "validation.json").relative_to(ROOT).as_posix()
    manifest["current_counts"].update(rule_records=7,unique_rule_ids=6,formal_adjudications=0,
        guideline_version="1.3",adjudication_schema_version="1.0",human_approval_performed=False)
    manifest["output_sha256"] = {n:sha(SUPPORT / n) for n in manifest.get("output_sha256",{})}
    manifest["current_output_sha256"] = {p.name:sha(p) for p in SUPPORT.iterdir() if p.is_file() and p.name != "annotation_manifest.json"}
    write(SUPPORT / "annotation_manifest.json",manifest)
    changed = [dict(path=n,before=h,after=sha(ROOT / n)) for n,h in baseline["files"].items() if sha(ROOT / n) != h]
    result = dict(date="2026-10-14",machine_validation="PASS",human_adjudication="PENDING",canonical_gold_created=False,
        tests=runs,total_tests=sum(r["tests"] for r in runs),protected_inputs=protected,protected_manifest_unchanged=True,
        pair_file_bytes_unchanged=True,unit_draft_file_bytes_unchanged=True,worklist_bytes_unchanged=True,
        q001_preserved_except_null_schema_fields=True,historical_applications_preserved=True,prior_audit_files=history_results,
        human_decision_types=dict(Counter(type(n.get("human_decision")).__name__ for n in needs)),
        formal_decisions_created=0,new_review_records=0,queue_matches_master=True,old_queue_cli_blocked=True,
        final_gold_guard="FAIL_AS_EXPECTED",q017_decisions=q017,changed_files=changed,
        new_implementation_files=["experiments/rq2/annotation/adjudication/rq2_adjudication.py","tests/rq2/test_rq2_adjudication.py","experiments/rq2/annotation/adjudication/standardize_rq2_adjudication.py"],
        outputs_directory=AUDIT.relative_to(ROOT).as_posix(),data_output_rq2_empty=True,
        read_files=sorted(baseline["files"]),limits=validation["limits"])
    write(AUDIT / "verification.json",result)
    changed_names = "\n".join("- " + r["path"] for r in changed)
    report = f"""# Chuẩn hóa SUM và quyết định chính thức — 2026-10-14

**Machine validation PASS; Human Adjudication vẫn pending; chưa có Gold support cuối.** Không tạo APPROVE/CONFIRMED/HUMAN_APPROVED trong dữ liệu thật, không đổi nhãn, support_type, support_sets hoặc requirements. Không retrieval/reranking/metrics/QA/thí nghiệm.

## Phạm vi và phiên bản

- Hướng dẫn 1.3 PENDING_HUMAN_APPROVAL, giữ nguyên các mục/ví dụ còn hiệu lực từ 1.2; bổ sung §17/§18, không coi 1.2 đã được duyệt.
- Giữ nguyên cả sáu bản ghi registry trước sửa. Thêm SUM_COMPONENTS_TO_UNIT_TOTAL 1.1, schema 1.3, chỉ UNIT_DERIVATION cho NUMERIC_FACT là tổng xác định. SUM cũ 1.0 ANSWER_COMPOSITION không đổi. Registry có sáu ID/bảy bản ghi phiên bản.
- Validator trước đó chỉ tra rule_id. Nay tra đúng cặp (rule_id,rule_version), không chọn latest/fallback; trùng cặp bị bác. SUM chuyên biệt 1.0 vẫn đọc được dưới dạng đề xuất pending để bảo toàn lịch sử, không được dùng né điều kiện mới để xuất Gold. Không tạo registry thứ ba.
- Q017 application được chuyển tham chiếu 1.0→1.1 tường minh, thêm định danh tổng và relation_type, giữ toàn bộ toán hạng/nhãn/nhóm/trạng thái. Bản trước trong [before.zip](before.zip), thay đổi có revision_history. Không sửa application Q001 hoặc 13 nhóm tái dựng cũ.
- [Diff hướng dẫn](guideline_v1.2_to_v1.3.diff), [diff registry](rule_registry_diff.json), [nhật ký hồ sơ](record_change_log.json).

## Schema và nơi nhập

Chỉ [needs_review.jsonl](../../support_annotation/needs_review.jsonl) là nơi ghi quyết định chính thức. human_decision vẫn string|null: {result['human_decision_types'].get('NoneType',0)} null, {result['human_decision_types'].get('str',0)} chuỗi, giữ nguyên nội dung. Tất cả 199 issue được thêm human_adjudication=null và human_adjudication_history=[]; không tạo issue mới chỉ để điền scope. Chưa tạo bất kỳ quyết định nào.

Đối tượng quyết định khi người nghiên cứu thực sự nhập gồm adjudication_id, scope, decision, finding, reason, reviewer, date, decision_source, target; schema/điều kiện chi tiết chỉ nằm ở [hướng dẫn §18](../../support_annotation/annotation_guideline.md). target luôn trỏ đúng review_id và đối tượng cụ thể. Sáu scope: OCR_VERIFICATION, RULE_APPROVAL, INFERENCE_APPLICATION, PAIR_SUPPORT, SUPPORT_SET, UNIT_FINAL_APPROVAL. OCR chỉ CONFIRMED/DEFER; CONFIRMED phải có OCR_ERROR_CONFIRMED hoặc OCR_VALUE_VERIFIED. Scope khác chỉ APPROVE/REJECT/DEFER; DEFER không có finding xác nhận và không đóng issue. Không tự suy reviewer/date/source từ lời ghi chú.

human_approval ở đối tượng chỉ liên kết qua adjudication_ref tới APPROVE hiệu lực, đúng scope/ID/phiên bản trong master. Không có hai nơi nhập quyết định độc lập. Các trường provenance cũ nếu giữ phải khớp quyết định gốc. Chỉ có ba trường reviewer/date/source mà không có quyết định chính thức không đủ nhận HUMAN_APPROVED nữa; toàn bộ hồ sơ pending cũ vẫn tương thích. Không tự đồng bộ trạng thái hoặc nhãn khi nhập ghi chú/quyết định; đó là bước riêng có kiểm soát sau review.

Khi sửa: lưu nguyên bản hiện hành vào human_adjudication_history, dùng ID mới và supersedes_adjudication_id. Tham chiếu APPROVE đã bị REJECT/DEFER thay thế bị bác. Issue cũ gộp nhiều việc, như Q001, có thể lưu các scope độc lập trong lịch sử; một scope không thay thế phê duyệt scope khác. Nhiều issue cạnh tranh cho cùng đối tượng phải được hợp nhất lịch sử có kiểm soát, không âm thầm chọn một bản. Máy không thể phát hiện mọi lịch sử bị xóa nếu không có baseline ngoài tệp.

## SUM: máy kiểm tra và người duyệt

Máy kiểm tra unit tồn tại/NUMERIC_FACT, target.quantity_kind=TOTAL, definition khớp mô tả frozen unit, đầy đủ định danh, phiên bản/phạm vi, >=2 toán hạng có trace và trong đúng Top-30, composition đóng với SOURCE_TABLE_COMPONENTS/CLOSED_SOURCE_LIST, UD-SUM-01..12, dấu/đơn vị/ngữ cảnh, phép cộng integer/Decimal chính xác và tham chiếu quyết định. NARRATIVE_ASSERTION, số không phải tổng, quan hệ miền/kế toán hoặc chuyển đổi chưa đăng ký bị bác.

Các cờ complete/non_overlapping hoặc kết quả cộng đúng không chứng minh thành phần–tổng. Phê duyệt application SUM 1.1 cần quyết định người duyệt có sáu semantic_checks (đúng target, đóng/đủ, không chồng lấn, quan hệ độc lập, không chọn theo đáp án, xử lý conflict), lý do/nguồn/người/ngày thật và rule đúng phiên bản đã duyệt. Kiểm tra máy xác minh hồ sơ tuyên bố, không xác thực người duyệt hoặc chứng minh ngữ nghĩa nguồn.

ALLOW_VERIFIED_TOTAL_OCR_ONLY chỉ cho phép xem xét, không tự chấp nhận application hoặc tạo FULL. Với tổng OCR sai, còn cần quyết định OCR CONFIRMED/OCR_ERROR_CONFIRMED trỏ đúng chunk qua conflict.ocr_adjudication_ref, toán hạng độc lập và đầy đủ, cùng quyết định rule/policy và application riêng.

## Ba quyết định Q017

| Issue | Việc cần duyệt | Trạng thái chính thức |
|---|---|---|
| Q017_U1_OCR_VALUE_VERIFICATION_C21 | OCR 55.857.246.173.846; người dùng báo PDF 55.557.246.173.846; chênh 300.000.000.000 VND. Giữ ghi chú, không chuyển thành quyết định. | human_adjudication=null |
| Q017_U1_SUM_RULE_APPROVAL | SUM_COMPONENTS_TO_UNIT_TOTAL 1.1 và ALLOW_VERIFIED_TOTAL_OCR_ONLY | human_adjudication=null; rule PENDING_HUMAN_APPROVAL |
| Q017_U1_SUM_APPLICATION_C21 | Ba toán hạng/cột Q2/2026/VND, composition, dấu/tối thiểu, conflict, 12 điều kiện và rule đã duyệt | human_adjudication=null; application pending/proposal_only |

C21 vẫn NEEDS_REVIEW, support_type không đổi; U1 vẫn support_sets=[], support_sets_complete=false; LOOKUP và raw OCR không đổi. Thông tin kỹ thuật đã xác minh tổng vẫn giữ VERIFIED_SOURCE_PENDING_HUMAN_REVIEW, không nhầm với phê duyệt chính thức. [Ba hồ sơ](q017_decision_status.json).

## Kiểm tra và bảo toàn

- {result['total_tests']} kiểm thử đạt, gồm regression cũ và test phạm vi SUM/decision schema, finding, provenance, scope/target, history/supersession, authority conflicts, DEFER, version resolver và queue. Chi tiết command/stdout/stderr trong [verification.json](verification.json).
- [Validator](validation.json): machine PASS, HUMAN_REVIEW_REQUIRED; đầu vào không bị sửa trong kiểm tra. [Guard Gold cuối](final_gold_guard.json): FAIL đúng dự kiến khi chưa duyệt.
- 86/86 protected SHA256 giữ nguyên; protected_inputs.json không thay. Worklist, pair_support_review và unit_support_draft nguyên byte. Canonical requirements/exclusions/manifest, RQ1 và frozen candidate membership giữ nguyên. Không thay logic AND/OR.
- Q001 chỉ thêm hai trường null/lịch sử rỗng ở issue master; toàn bộ ghi chú/lịch sử, nhãn, nhóm và application Q001 giữ nguyên. 14 applications cũ khác Q017 nguyên nội dung. Không tạo canonical unit_support.jsonl; data/output/rq2 vẫn trống.
- {len(history_results)} tệp lịch sử trước đợt này giữ nguyên SHA256 (ngoại trừ README chỉ mục được cập nhật và có snapshot). Queue mới khớp 199 master records, chỉ sinh từ master. CLI tạo queue của đợt cũ đã chặn trước khi ghi; các queue cũ không bị ghi đè.

## Các tệp đã thay đổi

{changed_names}

Tệp triển khai mới: experiments/rq2/annotation/adjudication/rq2_adjudication.py, tests/rq2/test_rq2_adjudication.py, experiments/rq2/annotation/adjudication/standardize_rq2_adjudication.py. Các báo cáo/ZIP mới chỉ ở thư mục audit đợt này. Danh sách đã đọc, mã băm trước/sau và toàn bộ protected/history paths có trong verification.json. Snapshot bao gồm các tệp làm việc, validator/tests/builders, README trước sửa. Không sửa dữ liệu bảo vệ để làm kiểm tra đạt.

## Chờ người nghiên cứu

1. Duyệt hướng dẫn 1.3, cơ chế quyết định authoritative và SUM chuyên biệt 1.1/policy sau khi đọc điều kiện.
2. Tự ghi quyết định OCR thật cho Q017 với finding/người/ngày/nguồn; ghi chú hiện có không tự được chuyển đổi.
3. Kiểm tra độc lập các toán hạng/composition và duyệt hoặc bác application riêng. Rule được duyệt không tự duyệt application, pair hoặc unit.
4. Chỉ sau quyết định thật mới thực hiện đồng bộ trạng thái/liên kết có kiểm soát, kiểm tra lại và xem xét chốt Gold. Nhiệm vụ hiện tại chưa thực hiện bước đó.
"""
    (AUDIT / "migration_report.md").write_text(report,encoding="utf-8")
    print(json.dumps(dict(tests=result["total_tests"],machine="PASS",human="PENDING",protected=len(protected),official_decisions=0),ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["snapshot", "queue", "migrate", "verify"])
    args = parser.parse_args()
    {"snapshot":snapshot, "queue":queue, "migrate":migrate, "verify":verify}[args.command]()
