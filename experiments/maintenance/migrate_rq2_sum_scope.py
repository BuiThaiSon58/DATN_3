"""Controlled annotation-method migration; no retrieval, Gold approval or metrics."""
from __future__ import annotations
import argparse
import copy
import difflib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from experiments.rq2.annotation.validation.validate_rq2_support import ROOT, SUPPORT, load, sha
from experiments.rq2.annotation.validation.rq2_sum_validation import CONDITIONS, ORDER

AUDIT = ROOT / "data/gold/rq2/audit_trail/sum_unit_derivation_20261014"
RULE_ID = "SUM_COMPONENTS_TO_UNIT_TOTAL"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = ("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in data)
               if path.suffix == ".jsonl" else json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    path.write_text(content, encoding="utf-8")


def snapshot():
    AUDIT.mkdir(parents=True, exist_ok=True)
    if (AUDIT / "before.zip").exists():
        return
    protected = load(SUPPORT / "protected_inputs.json")
    assert all(sha(ROOT / e["path"]) == e["sha256"] for e in protected), "Protected inputs changed; stop"
    paths = list(SUPPORT.glob("*")) + [ROOT / "experiments/rq2/annotation/validation/validate_rq2_support.py",
        ROOT / "tests/rq2/test_validate_rq2_support.py", ROOT / "experiments/rq2/annotation/support/rq2_support_batch.py",
        ROOT / "tests/rq2/test_rq2_support_batch.py",
        ROOT / "data/gold/rq2/audit_trail/support_batch_20261012/human_adjudication_queue.jsonl"]
    paths = [p for p in paths if p.is_file()]
    with zipfile.ZipFile(AUDIT / "before.zip", "x", compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, p.relative_to(ROOT).as_posix())
    hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        import hashlib
        assert all(hashlib.sha256(z.read(k)).hexdigest() == v for k, v in hashes.items())
    write(AUDIT / "starting_state.json", dict(hashes=hashes, protected_inputs=protected,
        snapshot_sha256=sha(AUDIT / "before.zip"), date="2026-10-14"))


def prepare():
    """Only migration-specific proposals; never computes new support labels."""
    snapshot()
    if load(SUPPORT / "annotation_manifest.json").get("methodology_revision"):
        raise SystemExit("Migration already prepared; do not replay over human edits. Use validator/queue commands.")
    assert all(sha(ROOT / e["path"]) == e["sha256"] for e in load(SUPPORT / "protected_inputs.json"))
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        prefix = "data/gold/rq2/support_annotation/"
        baseline = lambda name: json.loads(z.read(prefix + name).decode("utf-8-sig"))
        original_guide = z.read(prefix + "annotation_guideline.md").decode("utf-8-sig")
        old_rules = [json.loads(s) for s in z.read(prefix + "inference_rules.jsonl").decode("utf-8-sig").splitlines() if s.strip()]
    rules = load(SUPPORT / "inference_rules.jsonl")
    if not any(r["rule_id"] == RULE_ID for r in rules):
        rule = copy.deepcopy(next(r for r in rules if r["rule_id"] == "SUM"))
        rule.update(rule_id=RULE_ID, schema_version="1.2", created_date="2026-10-14",
            usage_scope=["UNIT_DERIVATION"], lifecycle_status="PROPOSED",
            description="Xác lập một đơn vị tổng đã chốt từ >=2 thành phần có dấu, đầy đủ, không chồng lấn, chỉ trong candidate.",
            inputs=["signed_operands", "proven_closed_composition", "frozen_unit_identity"],
            expression="target = SUM(signed_operand_1, ..., signed_operand_n); n >= 2",
            based_on_rule=dict(rule_id="SUM", rule_version="1.0"),
            usage_scope_note="Quy tắc chuyên biệt chờ duyệt; không thay SUM 1.0 ANSWER_COMPOSITION hoặc quy tắc miền.",
            conflict_policy="ALLOW_VERIFIED_TOTAL_OCR_ONLY",
            applicability_conditions=[f"{key}: {value}" for key, value in zip(CONDITIONS, [
                "Toán hạng có thật trong frozen Top-30, có trace raw/interpreted; PDF không bù số thiếu.",
                "Đúng unit đã chốt, company/source/scope/metric/period/unit/scale/gross-net/row-column.",
                "Cùng ngữ cảnh; không trộn quý/lũy kế, năm, phạm vi, stock/flow, đơn vị/hệ số.",
                "Chứng minh toàn bộ composition đóng; không suy từ số trùng đáp án, không thiếu hàng.",
                "Không chồng lấn hoặc cộng subtotal với chi tiết.",
                "Dấu và vai trò nguồn rõ; không tự đổi phép trừ thành SUM.",
                "Integer/Decimal chính xác; lưu từng số, biểu thức, kết quả và đơn vị; không tolerance.",
                "Chọn bằng nguồn theo thứ tự đơn vị→composition→toán hạng→ngữ cảnh/dấu→cộng→conflict/duyệt.",
                "Phân loại conflict; chỉ ngoại lệ tổng OCR sai đã xác minh, đủ toán hạng xác minh độc lập và policy được duyệt.",
                "Rule/policy và application phê duyệt độc lập; kỹ thuật verified không phải approved.",
                "Nhóm tối thiểu ngữ nghĩa và bao hàm; singleton hoặc AND, alternative OR.",
                "Cùng điều kiện cho mọi query; lưu cả đề xuất bị bác."])] )
        rule["failure_modes"] = ["Không thỏa bất kỳ UD-SUM-01..12.", "Quan hệ kế toán/conversion/difference chưa đăng ký.",
            "Tổng nguồn thật mâu thuẫn hoặc chưa xác minh; thiếu/chồng lấn toán hạng.", "Rule hoặc application chưa được duyệt: không xuất Gold."]
        rule["source_references"] = [dict(source_id="MATHEMATICAL_DEFINITION_CLOSED_SIGNED_SUM",
            document="Định nghĩa tổng hữu hạn các thành phần có dấu trong expression của bản quy tắc này",
            official_url=None, verification_status="VERIFIED_DEFINITION",
            verification_method="Đối chiếu đại số; không phải xác nhận quan hệ tài chính hoặc human approval.")]
        rules.append(rule)
        write(SUPPORT / "inference_rules.jsonl", rules)
    assert rules[:len(old_rules)] == old_rules, "Old rules must remain unchanged"
    work = load(SUPPORT / "blinded_worklist.jsonl")
    pairs = load(SUPPORT / "pair_support_review.jsonl")
    units = load(SUPPORT / "unit_support_draft.jsonl")
    needs = load(SUPPORT / "needs_review.jsonl")
    audits = load(SUPPORT / "inference_audit.json")
    row = next(r for r in work if r["query_id"] == "Q017" and r["display_id"] == "C21")
    cid, text = row["chunk_id"], row["text"]
    req = next(r for r in load(ROOT / "data/gold/rq2/query_requirements.jsonl") if r["query_id"] == "Q017")
    target = dict(company="HPG", document_id=row["document_id"], scope="CONSOLIDATED",
        metric="Tổng doanh thu bán hàng và cung cấp dịch vụ", row_role="TOTAL_VII_1",
        column_role="CURRENT_QUARTER", period=dict(type="RANGE", start="2026-04-01", end="2026-06-30"),
        unit="VND", scale=1, value_basis="GROSS_BEFORE_DEDUCTIONS", statement_type="NOTES_REVENUE_FLOW")
    ops = []
    for i, raw in enumerate(["55.226.578.630.280", "241.858.826.959", "88.808.716.607"], 1):
        pos = text.index(raw)
        line = next(s for s in text.splitlines() if raw in s)
        o = copy.deepcopy(target)
        o.update(operand_id=f"O{i}", chunk_id=cid, value_origin="CANDIDATE", value_source="text_span",
            value_start=pos, value_end=pos + len(raw), raw_value=raw,
            signed_value=int(raw.replace(".", "")), row_quote=line, column_quote="Quy II năm 2026",
            column_index=0, unit_quote="VND", sign_basis=raw, row_role="COMPONENT",
            row_path=["VII.1", f"COMPONENT_{i}"], is_subtotal=False,
            independently_verified=False, independent_verification_status="PENDING_OPERAND_AND_LAYOUT_CHECK")
        ops.append(o)
    total = sum(o["signed_value"] for o in ops)
    assert total == 55557246173846
    ocr_id = "Q017_U1_OCR_VALUE_VERIFICATION_C21"
    app_id, rule_review = "Q017_U1_SUM_APPLICATION_C21", "Q017_U1_SUM_RULE_APPROVAL"
    ocr = next(n for n in needs if n["review_id"] == ocr_id)
    assert ocr.get("human_decision") and "55.557.246.173.846" in ocr["human_decision"]
    ocr.update(status="VERIFIED_SOURCE_PENDING_HUMAN_REVIEW", pdf_needed=False,
        source_verification=dict(basis="USER_REPORTED_PDF_CHECK", verified_field="DIRECT_TOTAL_ONLY",
            source_file=row["source_file"], page=31, confirmed_raw_total="55.557.246.173.846",
            original_raw_total="55.857.246.173.846", operands_independently_verified=False,
            note="Giữ nguyên human_decision; không diễn giải thành phê duyệt hỗ trợ."))
    raw_total = "55.857.246.173.846"
    direct = dict(chunk_id=cid, value_start=text.index(raw_total), value_end=text.index(raw_total) + len(raw_total), raw_value=raw_total)
    app = dict(inference_application_id=app_id, review_id=app_id, query_id="Q017", unit_id="U1",
        support_type="DERIVED_SUPPORT", proposal_only=True, proposal_status="PENDING_VERIFICATION_AND_HUMAN_APPROVAL",
        rule_id=RULE_ID, rule_version="1.0", usage_scope="UNIT_DERIVATION", chunk_ids=[cid], proposed_joint_set=[cid],
        required_unit=copy.deepcopy(req["required_evidence_units"][0]), target_identity=target,
        operands=ops, source_reference_ids=["MATHEMATICAL_DEFINITION_CLOSED_SIGNED_SUM"],
        selection_basis="SOURCE_COMPOSITION", review_order=ORDER,
        composition=dict(expected_operand_ids=["O1", "O2", "O3"], closed_list=None, complete=None,
            non_overlapping=None, no_missing_rows=None, semantic_minimality=None,
            source_fragments=[dict(chunk_id=cid, quote=text[text.index("1. Tổng doanh thu"):])],
            completeness_basis="Extracted VII.1 hiển thị ba hàng và Cộng, không có continuation hiển thị. Cần xác minh độc lập bố cục, ba số/cột và không thiếu hàng; chưa dùng phép cộng trùng PDF để kết luận."),
        instantiated_expression=" + ".join(str(o["signed_value"]) for o in ops) + " = " + str(total),
        inference_result=total, inference_unit="VND", rounding_policy="NONE", direct_total_trace=direct,
        conflict=dict(status="VERIFIED_OCR_ERROR", chunk_id=cid, value_start=direct["value_start"],
            value_end=direct["value_end"], raw_total=raw_total, source_verification=dict(master_review_id=ocr_id,
                basis="USER_REPORTED_PDF_CHECK", source_file=row["source_file"], page=31),
            operands_independently_verified=False, source_conflict_scope="DIRECT_TOTAL_ONLY"),
        checks=dict(candidate_operands_present=True, exact_integer_sum=True, raw_candidate_unchanged=True),
        applicability_audit={key: dict(status="VERIFIED" if i in (1, 2, 3, 6, 7, 8) else "PENDING",
            basis={1:"Ba raw_value và span có thật trong C21.", 2:"Frozen U1 và metadata HPG hợp nhất; tiêu đề VII.1, trước giảm trừ.",
                3:"Cột đầu Quy II năm 2026, VND; period RANGE 01/04–30/06, không dùng cột 2025.",
                6:"Ba giá trị dương trong raw candidate, không đổi dấu.", 7:"Phép cộng số nguyên chính xác, scale=1, không làm tròn.",
                8:"Định danh U1 và cấu trúc VII.1 trước phép cộng; PDF chỉ ghi xung đột tổng."}.get(i,
                "Chờ kiểm tra độc lập composition/toán hạng/tối thiểu hoặc duyệt chính sách và lần áp dụng; không phải complete support."))
            for i, key in enumerate(CONDITIONS, 1)},
        rule_approval_status="PENDING_HUMAN_APPROVAL", application_approval_status="PENDING_HUMAN_REVIEW",
        human_approval=None, pending_review_ids=[rule_review, app_id], guideline_version="1.2",
        revision_history=[dict(date="2026-10-14", action="PROPOSAL_CREATED_NO_LABEL_CHANGE", basis="Frozen candidate + existing user PDF-total check")])
    if not any(a.get("inference_application_id") == app_id for a in audits):
        audits.append(app)
    for rid, category, issue in [(rule_review, "DERIVED_SUPPORT_RULE_APPROVAL",
        "Duyệt riêng SUM_COMPONENTS_TO_UNIT_TOTAL 1.0 và chính sách tổng OCR sai; không tự duyệt application."),
        (app_id, "INFERENCE_APPLICATION_REVIEW", "Xác minh độc lập ba toán hạng/cột VND Q2/2026, danh sách đóng VII.1 không thiếu/chồng lấn và tối thiểu; sau đó duyệt/bác application C21. Tổng PDF đã xác nhận không đủ để chấp nhận nhóm.")]:
        if not any(n["review_id"] == rid for n in needs):
            needs.append(dict(review_id=rid, query_id="Q017", unit_id="U1", chunk_ids=[cid], category=category,
                issue=issue, status="NEEDS_HUMAN_ADJUDICATION", pdf_needed=rid == app_id, human_decision=None,
                inference_application_id=app_id, rule_id=RULE_ID, rule_version="1.0",
                candidate_source_file=row["source_file"], candidate_page=31))
    pair = next(p for p in pairs if p["query_id"] == "Q017" and p["chunk_id"] == cid)
    assert pair["proposed_label"] == "NEEDS_REVIEW"
    pair.update(support_reason="Người dùng đã xác minh tổng đúng trên PDF là 55.557.246.173.846 VND, raw tổng OCR sai. Ba thành phần có trong candidate nhưng cần xác minh độc lập bố cục/toán hạng, composition, chính sách và application SUM; chưa đủ căn cứ duyệt FULL.",
        review_note=ocr["human_decision"], pdf_needed=True, proposed_inference_application_ids=[app_id])
    unit = next(u for u in units if (u["query_id"], u["unit_id"]) == ("Q017", "U1"))
    for rid in (rule_review, app_id):
        if rid not in unit["pending_review_ids"]:
            unit["pending_review_ids"].append(rid)
    assert unit["support_sets"] == [] and req["answer_operation"] == "LOOKUP"
    for name, value in [("pair_support_review.jsonl", pairs), ("unit_support_draft.jsonl", units),
                        ("needs_review.jsonl", needs), ("inference_audit.json", audits)]:
        write(SUPPORT / name, value)
    # Regenerate a dated, explicitly derived queue from the master; old batch queue remains historical.
    queue = [dict(n, queue_source="data/gold/rq2/support_annotation/needs_review.jsonl") for n in sorted(needs, key=lambda n:(n["query_id"], n["unit_id"], n["review_id"]))]
    write(AUDIT / "human_adjudication_queue.jsonl", queue)
    guide = (SUPPORT / "annotation_guideline.md").read_text(encoding="utf-8")
    (AUDIT / "guideline_v1.1_to_v1.2.diff").write_text("".join(difflib.unified_diff(original_guide.splitlines(True), guide.splitlines(True), fromfile="guideline-1.1", tofile="guideline-1.2")), encoding="utf-8")
    write(AUDIT / "rule_registry_diff.json", dict(unchanged_rule_ids=[r["rule_id"] for r in old_rules],
        added=[r for r in rules if r["rule_id"] not in {x["rule_id"] for x in old_rules}], strategy="UNIQUE_SPECIALIZED_ID_PRESERVES_LEGACY_REFERENCES"))
    manifest = load(SUPPORT / "annotation_manifest.json")
    manifest["methodology_revision"] = dict(guideline_version="1.2", status="PENDING_HUMAN_APPROVAL",
        date="2026-10-14", rule_id=RULE_ID, audit_directory=AUDIT.relative_to(ROOT).as_posix(),
        latest_review_queue=(AUDIT / "human_adjudication_queue.jsonl").relative_to(ROOT).as_posix(),
        previous_manifest="before.zip:data/gold/rq2/support_annotation/annotation_manifest.json",
        note="Nhãn và support_sets giữ nguyên. Tổng PDF xác minh không phải hỗ trợ đã duyệt.")
    # Existing flat/nested historical fields remain; current output hashes explicitly versioned below.
    manifest["current_output_sha256"] = {p.name:sha(p) for p in SUPPORT.iterdir() if p.is_file() and p.name != "annotation_manifest.json"}
    write(SUPPORT / "annotation_manifest.json", manifest)
    print("Prepared pending rule and Q017 application; labels, support sets and protected inputs unchanged")


def refresh_queue():
    """A derived view only; never imports human decisions from an old queue."""
    needs = load(SUPPORT / "needs_review.jsonl")
    write(AUDIT / "human_adjudication_queue.jsonl", [dict(n,
        queue_source="data/gold/rq2/support_annotation/needs_review.jsonl") for n in sorted(needs,
        key=lambda n: (n["query_id"], n["unit_id"], n["review_id"]))])


def impact():
    """Corpus-wide screening, not a new support annotation or human adjudication."""
    requirements = load(ROOT / "data/gold/rq2/query_requirements.jsonl")
    work = load(SUPPORT / "blinded_worklist.jsonl")
    units = load(SUPPORT / "unit_support_draft.jsonl")
    needs = load(SUPPORT / "needs_review.jsonl")
    remarks = {
        "Q001": "Giữ nguyên quy tắc miền tồn kho và audit Q001; không dùng SUM chung thay thế.",
        "Q002": "Mã 20 là gross profit; doanh thu trừ giá vốn cần quan hệ có dấu/miền, không tự thành SUM.",
        "Q003": "Dòng tiền đầu tư cần toàn bộ dòng thu/chi cùng kỳ có dấu; chưa xác lập đủ composition trong pool.",
        "Q005": "LNST đã có nhóm tái dựng; không tự cộng các khoản lợi nhuận/thuế chưa xác lập vai trò dấu.",
        "Q006": "CFO cần danh sách đầy đủ các điều chỉnh và biến động vốn lưu động; SUM không bù các dòng thiếu.",
        "Q007": "Tài sản từng bộ phận và loại trừ không tự suy từ tổng; U7 cần tất cả bộ phận/loại trừ với dấu. Chưa xác lập đủ.",
        "Q009": "LNST có số trực tiếp/diễn giải; không lấy số làm tròn hay các dòng trước thuế để tự suy đủ.",
        "Q010": "Tổng lợi nhuận trước thuế có dòng trực tiếp lũy kế; các thành phần chỉ năm không đủ xác nhận quý/lũy kế.",
        "Q011": "Giữ nghi vấn mã/column và OCR; SUM không chữa nhận diện chỉ tiêu hoặc kỳ.",
        "Q012": "Chi phí quản lý có dòng trực tiếp nhiều cột; chưa có bảng đầy đủ thành phần đúng sáu tháng.",
        "Q013": "Chi phí XDCB là mục riêng; không cộng nguyên giá, khấu hao và dự án khi chưa có composition đóng.",
        "Q014": "Doanh thu dịch vụ là thành phần riêng, không phải tổng doanh thu bán hàng và dịch vụ.",
        "Q015": "Chi phí trả trước dài hạn là một chỉ tiêu; chưa có danh sách thành phần đầy đủ cùng ngày.",
        "Q016": "Tiền thu đi vay mã 33 là dòng inflow, không phải tổng dòng tiền tài chính.",
        "Q017": "C21 có ba thành phần và hàng Cộng trong VII.1; tổng OCR sai đã có xác nhận người dùng. Cần xác minh độc lập từng thành phần/layout và hai cấp duyệt.",
        "Q018": "Giá trị diễn giải làm tròn không bổ sung toán hạng chính xác; SUM không đổi độ chính xác yêu cầu.",
        "Q019": "Chi mua sắm TSCĐ mã 21 là dòng riêng, không tự suy từ tổng lưu chuyển đầu tư.",
        "Q020": "Tài sản thuế hoãn lại trước bù trừ khác giá trị net; không hợp thức hóa quan hệ bù trừ bằng SUM chung.",
        "Q021": "Chi phí vận chuyển là mục riêng, cần đúng cột kỳ; chưa có thành phần đóng của riêng mục này.",
        "Q022": "Lợi nhuận đối chiếu thuế có dòng trực tiếp; SUM không tự chuyển số theo ngày thành flow sáu tháng.",
        "Q025": "Có tổng mã 130 trực tiếp; chỉ thấy 131/135/136, thiếu các hàng và chứng minh composition đầy đủ (như 132). Không chấp nhận 131+135+136 là tổng 130.",
        "Q026": "Thiếu mã 200/270 và các nhóm dài hạn đầy đủ. 440 là tổng nguồn vốn, 440=280 cần accounting identity riêng; không phải ứng dụng SUM đã hợp lệ.",
        "Q027": "Cột period association còn yếu; cộng số không xác minh được đúng quý/năm.",
        "Q028": "Chưa thấy đầy đủ thành phần doanh thu tài chính đúng nguồn/kỳ; không lấy số nguồn khác.",
        "Q029": "Giữ units doanh thu và LNST riêng; RATIO để ghép đáp án, không tạo unit tỷ suất mới hoặc SUM.",
        "Q030": "Tiền cuối kỳ cần quan hệ CF70 với các dòng dòng tiền/đầu kỳ có dấu, không tự đồng nhất với BS110.",
        "Q032": "Hai số dư kinh phí công đoàn là operands của DIFFERENCE ở đáp án, không SUM thành một unit.",
        "Q033": "Một dòng gộp bảo hiểm; không cộng hai kỳ, không tự tách bảo hiểm khi source không tách.",
        "Q034": "Thuyết minh tiền có bốn hàng thành phần; có raw separators lẫn dấu chấm/phẩy, cần xác minh chữ số/cột và composition đóng. Chưa tạo nhóm suy ra.",
        "Q035": "Tổng tài sản cần đủ nhóm ngắn/dài hạn đúng nguồn; không cộng một số khoản mục rời rạc.",
        "Q036": "Chi phí bán hàng là mục riêng; thiếu bảng đầy đủ thành phần Q2, không dùng chi phí khác để bù.",
        "Q037": "Giá vốn của hai quý là hai units; phép thay đổi thuộc đáp án, không cộng giữa các kỳ.",
        "Q038": "CFF cần toàn bộ các dòng thu/chi tài chính; một dòng thu đi vay không đủ.",
        "Q039": "Phải thu VAT là mục riêng; không cộng VAT phải nộp hoặc thuế TNDN để thay giá trị yêu cầu.",
        "Q040": "Chi phí trích trước dự án là dòng riêng; không lấy tổng accrued expenses trừ tùy chọn các dòng khác.",
        "Q041": "Lãi phải thu có nhóm tái dựng hàng và cột; chưa có các khoản thành phần độc lập để thay bằng SUM.",
        "Q042": "Giá trị tồn kho net khác gross; nếu đủ 141/142 phải xét rule tồn kho riêng, không SUM tổng quát.",
        "Q043": "Thiếu đầy đủ thành phần TSNH/nợ NH; không thay tỷ số bằng cộng các khoản vay/phải trả sẵn có.",
        "Q044": "Doanh thu tài chính kỳ quý chưa có danh sách thành phần đóng và đủ kỳ.",
        "Q045": "Tỷ suất cần hai fact riêng cùng quý; không dùng phép tính để sửa header/precision thiếu.",
        "Q046": "Hai dòng tiền hoạt động/đầu tư là units riêng; từng dòng vẫn cần composition có dấu đầy đủ nếu suy ra.",
        "Q047": "Tiền gửi kỳ hạn trong HTM khác cash equivalents; không cộng khác phạm vi/chỉ tiêu.",
        "Q048": "Kinh phí công đoàn phải trả là mục riêng theo ngày; không dùng tổng nợ khác.",
        "Q049": "Khoản vay bên liên quan có dòng riêng; không cộng tất cả khoản vay khác để thay.",
        "Q052": "Có thể xét cash111+equivalents112 nhưng raw BS bị tách số và cần nối đúng bảng/thuyết minh. Chờ kiểm chứng thành phần/cột, không sửa OCR bằng số PDF.",
        "Q053": "Giá vốn từng kỳ là fact riêng; không có các nhóm chi phí đầy đủ để suy ra.",
        "Q054": "Pool còn bảng nhãn thiếu giá trị mục tiêu; SUM không bù fact bằng header hoặc nguồn khác.",
        "Q055": "Tiền gửi ngân hàng là mục riêng, không đồng nhất với tổng tiền và tương đương tiền.",
        "Q056": "Giữ review số equivalents sai OCR/thiếu chữ số; không dùng SUM để sửa operand sai.",
        "Q057": "Số cổ phiếu không suy từ vốn nếu cần quan hệ mệnh giá/conversion chưa đăng ký.",
        "Q059": "Quỹ khen thưởng phúc lợi là dòng riêng; chưa có bảng biến động đóng với đủ dấu.",
        "Q060": "Lãi vay phải trả là mục riêng, không cộng các khoản phải trả khác.",
        "Q061": "Dự án Dung Quất khác tổng XDCB; suy từ tổng trừ dự án khác cần quan hệ/difference, không SUM tùy ý.",
        "Q063": "Chi phí khuyến mại phải trả là dòng riêng; không suy từ tổng accrued expenses thiếu thành phần.",
        "Q064": "Lương/thưởng phải trả là dòng riêng; không có composition đóng của mục tiêu.",
        "Q065": "Các units doanh thu/LNST vẫn riêng; source thiếu số không được bù bằng phép cộng các khoản ngoài pool.",
        "Q066": "p0031_text_001 chỉ có hàng mua đi đường và nguyên vật liệu (gross/allowance), thiếu các loại tồn kho khác/tổng. Không đủ composition và không được trộn gross/net.",
        "Q067": "Pool chỉ có một số nhóm tài sản/nợ, thiếu đầy đủ thành phần TSNH và nợ NH.",
        "Q068": "Giá vốn đúng kỳ có nghi vấn OCR/column; chưa có bảng thành phần đóng để suy ra thay thế.",
        "Q069": "Source có công thức 70=50+60+61; cần xác minh hàng 60 và dấu/cột. Nhóm tái dựng hiện có không tự chuyển thành DERIVED hay nhân đôi cùng nhóm.",
        "Q071": "Chi phí bảo trì và phần mềm là một dòng gộp, không tự tách rồi cộng các mục khác.",
        "Q072": "Chi phí thuê hoạt động trả trước là mục riêng; pool chưa có đủ fact/closed components đúng ngày.",
        "Q075": "Giữ phân biệt tồn kho net/gross và hai ngày; nếu suy ra cần rule miền và đầy đủ operands, không SUM chung.",
        "Q076": "Tổng tài sản cần các nhóm đủ cả ngắn/dài hạn đúng hai ngày; chưa xác lập composition đóng.",
        "Q077": "Giữ nghi vấn OCR/nhận diện kỳ chi phí bán hàng; SUM không sửa column association.",
        "Q078": "Doanh thu tài chính hai quý cần từng unit; chưa có đủ thành phần đóng đúng quý từng năm.",
        "Q079": "Dòng tiền tài chính có số tổng nhưng không đủ các dòng tài chính đóng để suy ra thêm.",
        "Q080": "Có công thức CF70=50+60+61+62 giữa hai đoạn; header/row60 và dấu phân tách số còn cần xác minh. Không nhân đôi nhóm tái dựng hiện có thành support mới.",
        "Q083": "Source CF còn OCR/thiếu flow tài chính; không suy đủ CFF từ các dòng khác không rõ vai trò.",
        "Q086": "Chi phí thuê trả trước không phải nợ thuê/phải trả; thiếu fact cùng vai trò, không dùng SUM thay thế.",
        "Q087": "Tiền ứng trước mua nguyên vật liệu khác giá tồn kho/phải trả người bán; chưa có composition đóng đúng mục tiêu.",
    }
    by_query = {}
    for r in work:
        by_query.setdefault(r["query_id"], {})[r["chunk_id"]] = r
    records = []
    screens = []
    import hashlib
    for req in requirements:
        q = req["query_id"]
        candidates = list(by_query[q].values())
        assert len(candidates) == 30
        # Markers are screening cues, NOT a proof of a closed composition.
        cues = []
        for c in candidates:
            lines = [s.strip() for s in c["text"].splitlines() if s.strip()]
            quotes = [s for s in lines if re.search(r"cộng|tổng|bao gồm|[=+]", s, re.I)][:5]
            screens.append(dict(query_id=q, chunk_id=c["chunk_id"], source_text_sha256=hashlib.sha256(c["text"].encode()).hexdigest(),
                document_id=c["document_id"], company=c["document_metadata"].get("company"),
                scope=c["document_metadata"].get("scope"), row_label=c["context"].get("row_label"),
                code=c["context"].get("code"), source_cues=quotes,
                screening_only=True, composition_proven=False))
            if quotes or c["context"].get("code"):
                cues.append(c["chunk_id"])
        for u in req["required_evidence_units"]:
            numeric = u["unit_type"] == "NUMERIC_FACT"
            eligibility = "NO_COMPLETE_SUM_APPLICATION_ESTABLISHED" if numeric else "NOT_APPLICABLE_NARRATIVE"
            reason = remarks.get(q, "Đơn vị diễn giải/chính sách/phạm vi soát xét; không phải tổng số học.")
            if numeric and q not in remarks:
                raise ValueError(f"Numeric target has no source-screening note: {q}")
            if q == "Q001":
                eligibility = "EXISTING_DOMAIN_RULE_PRESERVED"
            elif q == "Q017":
                eligibility = "PROPOSAL_PENDING_VERIFICATION_AND_APPROVAL"
                cues = [c["chunk_id"] for c in candidates if c["display_id"] == "C21"]
            elif q in {"Q025", "Q026", "Q066"}:
                eligibility = "BLOCKED_INCOMPLETE_COMPOSITION_OR_UNREGISTERED_RELATION"
            elif q in {"Q034", "Q052", "Q069", "Q080"}:
                eligibility = "POTENTIAL_REQUIRES_COMPOSITION_AND_SOURCE_VERIFICATION"
            records.append(dict(query_id=q, unit_id=u["unit_id"], candidate_chunk_ids=cues,
                proposed_rule=RULE_ID if numeric and q != "Q001" else None, eligibility=eligibility,
                missing_conditions=["UD-SUM-04", "UD-SUM-05", "UD-SUM-09", "UD-SUM-10", "UD-SUM-11"] if numeric else [],
                conflict_status="VERIFIED_OCR_ERROR_DIRECT_TOTAL_ONLY" if q == "Q017" else "NOT_ADJUDICATED_FOR_SUM" if numeric else "NOT_APPLICABLE",
                required_human_actions=reason, source_review_basis=reason, required_unit=copy.deepcopy(u),
                screened_candidate_count=30, screening_level="AUTOMATED_CORPUS_TRIAGE_WITH_TARGETED_SOURCE_REVIEW_NOT_REANNOTATION",
                pending_review_ids=[n["review_id"] for n in needs if (n["query_id"], n["unit_id"]) == (q, u["unit_id"])],
                support_sets_unchanged=True, human_approval_performed=False))
    assert len(records) == 155 and len({r["query_id"] for r in records}) == 81 and len(screens) == 2430
    write(AUDIT / "impact_analysis.jsonl", records)
    write(AUDIT / "candidate_screening.jsonl", screens)
    markdown = ["# Rà soát tác động SUM\n\nĐây là rà soát sàng lọc 81 query / 155 units / 2.430 candidate memberships, không phải annotation lại hoặc xác nhận đã tìm hết mọi nhóm. Tín hiệu từ khóa chỉ hỗ trợ tìm trường hợp cần đọc; không chứng minh composition. Không có application SUM nào đã được duyệt. Mọi nhãn và support_sets giữ nguyên.\n\n",
        "| query_id | unit_id | candidate_chunk_ids | proposed_rule | eligibility | missing_conditions | conflict_status | required_human_actions |\n",
        "|---|---|---|---|---|---|---|---|\n"]
    for r in records:
        ids = ", ".join(r["candidate_chunk_ids"])
        markdown.append("| " + " | ".join(str(v).replace("|", "/") for v in [r["query_id"], r["unit_id"], ids, r["proposed_rule"], r["eligibility"], ", ".join(r["missing_conditions"]), r["conflict_status"], r["required_human_actions"]]) + " |\n")
    (AUDIT / "impact_analysis.md").write_text("".join(markdown), encoding="utf-8")
    alternatives = []
    for c in by_query["Q017"].values():
        display = c["display_id"]
        reason = "Khác doanh nghiệp hoặc nguồn; không dùng ghép tổng HPG VII.1."
        if display == "C21":
            reason = "Ứng viên đề xuất duy nhất hiện xác lập được ba toán hạng; pending, chưa FULL."
        elif display in {"C13", "C17"}:
            reason = "Cùng tài liệu nhưng là nhãn doanh thu bộ phận thuần, không có dãy số đúng tổng trước giảm trừ; C17 còn cột 2025."
        elif display == "C27":
            reason = "Lời dẫn báo cáo bộ phận, không có toán hạng doanh thu VII.1."
        elif display == "C29":
            reason = "Chính sách ghi nhận doanh thu cho thuê, không có giá trị hoặc thành phần VII.1."
        alternatives.append(dict(query_id="Q017", unit_id="U1", chunk_id=c["chunk_id"], display_id=display,
            review_result=reason, proposal_only=True, accepted_support_set=False))
    write(AUDIT / "q017_alternative_review.jsonl", alternatives)
    print("Screened 81 queries / 155 units / 2430 memberships; no labels or support sets modified")


def verify():
    """Record tests/integrity and refresh working manifest, never approval hashes."""
    import subprocess
    import sys
    from experiments.rq2.annotation.validation.validate_rq2_support import Validator
    result_path = AUDIT / "verification.json"
    if result_path.exists():
        raise SystemExit("Verification already exists; preserve it and choose a new audit version for another migration")
    initial = load(AUDIT / "starting_state.json")
    with zipfile.ZipFile(AUDIT / "before.zip") as z:
        prefix = "data/gold/rq2/support_annotation/"
        def old(name):
            raw = z.read(prefix + name).decode("utf-8-sig")
            return [json.loads(s) for s in raw.splitlines() if s.strip()] if name.endswith(".jsonl") else json.loads(raw)
        names = ["pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json", "inference_rules.jsonl"]
        previous = {n:old(n) for n in names}
        original_guide = z.read(prefix + "annotation_guideline.md").decode("utf-8-sig")
    current = {n:load(SUPPORT / n) for n in names}
    pairs, units = current["pair_support_review.jsonl"], current["unit_support_draft.jsonl"]
    needs, audits, rules = current["needs_review.jsonl"], current["inference_audit.json"], current["inference_rules.jsonl"]
    protections = load(SUPPORT / "protected_inputs.json")
    protected_results = [dict(e, matches=sha(ROOT / e["path"]) == e["sha256"]) for e in protections]
    assert all(e["matches"] for e in protected_results)
    assert sha(AUDIT / "before.zip") == initial["snapshot_sha256"]
    assert sha(SUPPORT / "blinded_worklist.jsonl") == initial["hashes"]["data/gold/rq2/support_annotation/blinded_worklist.jsonl"]
    assert sha(SUPPORT / "protected_inputs.json") == initial["hashes"]["data/gold/rq2/support_annotation/protected_inputs.json"]
    key = lambda r:(r["query_id"], r["unit_id"], r.get("chunk_id"))
    assert len(pairs) == len(previous["pair_support_review.jsonl"]) == 4650 and len(units) == 155
    old_pairs = {key(r):r for r in previous["pair_support_review.jsonl"]}
    old_units = {key(r):r for r in previous["unit_support_draft.jsonl"]}
    assert all(tuple(p.get(k) for k in ("proposed_label","support_type","annotation_status","human_approval")) ==
        tuple(old_pairs[key(p)].get(k) for k in ("proposed_label","support_type","annotation_status","human_approval")) for p in pairs)
    assert all(u["support_sets"] == old_units[key(u)]["support_sets"] for u in units)
    assert current["inference_audit.json"][:len(previous["inference_audit.json"])] == previous["inference_audit.json"]
    assert current["inference_rules.jsonl"][:len(previous["inference_rules.jsonl"])] == previous["inference_rules.jsonl"]
    q001_preserved = all([r for r in current[n] if r.get("query_id") == "Q001"] ==
        [r for r in previous[n] if r.get("query_id") == "Q001"] for n in names)
    assert q001_preserved
    old_human = {n["review_id"]:n.get("human_decision") for n in previous["needs_review.jsonl"]}
    assert all(n.get("human_decision") == old_human[n["review_id"]] for n in needs if n["review_id"] in old_human)
    req = load(ROOT / "data/gold/rq2/query_requirements.jsonl")
    pool = load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl")
    before_hashes = {p.name:sha(p) for p in SUPPORT.iterdir() if p.is_file()}
    v = Validator(req, pool, rules)
    v.pilot(SUPPORT)
    validation = v.report()
    validation["inputs_unchanged_during_validation"] = all(sha(SUPPORT / n) == h for n,h in before_hashes.items())
    assert validation["machine_status"] == "PASS" and validation["inputs_unchanged_during_validation"]
    write(AUDIT / "validation.json", validation)
    final_guard = Validator(req, pool, rules, final=True)
    final_guard.pilot(SUPPORT)
    final_result = final_guard.report()
    assert final_result["machine_status"] == "FAIL"
    write(AUDIT / "final_gold_guard.json", final_result)
    tests = []
    for pattern in ("test_validate_rq2_support.py", "test_rq2_support_batch.py", "test_rq2_sum_validation.py"):
        command = [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "scripts", "-p", pattern]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        match = re.search(r"Ran (\d+) tests?", run.stderr + run.stdout)
        tests.append(dict(command=command, returncode=run.returncode, tests=int(match[1]) if match else None,
            stdout=run.stdout, stderr=run.stderr))
        assert run.returncode == 0, tests[-1]
    refresh_queue()
    queue = load(AUDIT / "human_adjudication_queue.jsonl")
    assert [{k:v for k,v in n.items() if k != "queue_source"} for n in queue] == sorted(needs, key=lambda n:(n["query_id"],n["unit_id"],n["review_id"]))
    assert not (ROOT / "data/gold/rq2/unit_support.jsonl").exists()
    assert not any((ROOT / "data/output/rq2").iterdir())
    guide = (SUPPORT / "annotation_guideline.md").read_text(encoding="utf-8")
    (AUDIT / "guideline_v1.1_to_v1.2.diff").write_text("".join(difflib.unified_diff(original_guide.splitlines(True), guide.splitlines(True), fromfile="guideline-1.1", tofile="guideline-1.2")), encoding="utf-8")
    changes = []
    for name in names:
        before = previous[name]
        after = current[name]
        if name == "pair_support_review.jsonl":
            changed = [dict(query_id=p["query_id"],unit_id=p["unit_id"],chunk_id=p["chunk_id"],before=old_pairs[key(p)],after=p) for p in after if p != old_pairs[key(p)]]
        elif name == "unit_support_draft.jsonl":
            changed = [dict(query_id=u["query_id"],unit_id=u["unit_id"],before=old_units[key(u)],after=u) for u in after if u != old_units[key(u)]]
        else:
            field = "rule_id" if name == "inference_rules.jsonl" else "review_id"
            prior = {r[field]:r for r in before}
            changed = [dict(record_id=r[field], before=prior.get(r[field]), after=r) for r in after if r != prior.get(r[field])]
        changes.append(dict(file=name, changed_or_added_records=changed))
    write(AUDIT / "record_change_log.json", changes)
    manifest = load(SUPPORT / "annotation_manifest.json")
    historical_counts = copy.deepcopy(manifest["current_counts"])
    manifest["prior_batch_counts_20261012"] = historical_counts
    manifest["current_counts"].update(needs_review_issues=len(needs), issues_by_category=dict(Counter(n["category"] for n in needs)),
        guideline_and_rule_registry_unchanged=False, pending_inference_application_proposals=1,
        existing_rules_preserved=True, frozen_inputs_preserved=True, methodology_revision_date="2026-10-14")
    manifest["latest_validation_report"] = (AUDIT / "validation.json").relative_to(ROOT).as_posix()
    manifest["methodology_revision"].update(technical_validation="PASS", semantic_validation="HUMAN_REVIEW_REQUIRED",
        protected_file_count=len(protections), all_protected_hashes_unchanged=True,
        latest_report=(AUDIT / "migration_report.md").relative_to(ROOT).as_posix())
    manifest["output_sha256"] = {n:sha(SUPPORT / n) for n in manifest.get("output_sha256", {})}
    manifest["current_output_sha256"] = {p.name:sha(p) for p in SUPPORT.iterdir() if p.is_file() and p.name != "annotation_manifest.json"}
    write(SUPPORT / "annotation_manifest.json", manifest)
    changed_existing = [dict(path=p, before=h, after=sha(ROOT / p)) for p,h in initial["hashes"].items() if sha(ROOT / p) != h]
    result = dict(date="2026-10-14", method_change_only=True, machine_status=validation["machine_status"],
        semantic_status=validation["semantic_status"], test_runs=tests, total_tests=sum(t["tests"] for t in tests),
        protected_inputs=protected_results, protected_manifest_unchanged=True, worklist_unchanged=True,
        pair_labels_types_statuses_unchanged=True, support_sets_unchanged=True, q001_records_preserved=q001_preserved,
        old_rules_and_applications_preserved=True, human_decision_texts_preserved=True, canonical_gold_created=False,
        data_output_rq2_empty=True, final_gold_guard="FAIL_AS_EXPECTED", queue_matches_master=True,
        counts=dict(queries=81,units=155,pair_records=4650,needs_review=len(needs),rule_records=len(rules),inference_records=len(audits)),
        changed_existing_files=changed_existing,
        new_implementation_files=["experiments/maintenance/migrate_rq2_sum_scope.py", "experiments/rq2/annotation/validation/rq2_sum_validation.py", "tests/rq2/test_rq2_sum_validation.py"],
        preexisting_discrepancies=["Q017 master already had user PDF-total check but status/pdf_needed and pair reason were not synchronized.",
            "The 20261012 manifest needs_review hash and derived queue predated that human_decision; original files archived without altering protected hashes.",
            "Guideline 1.1 empty-set sentence did not distinguish pending draft from final no-support; v1.2 makes the distinction explicit."])
    write(result_path, result)
    report = f"""# Chuyển phiên bản phương pháp SUM — 2026-10-14

Đã triển khai thay đổi ở mức phương pháp và hồ sơ đề xuất. **Chưa có quy tắc/application/nhãn mới nào được người dùng duyệt; chưa có Gold support cuối.**

## Quy tắc và quyết định phiên bản

- SUM 1.0, schema 1.1: giữ nguyên, chỉ ANSWER_COMPOSITION.
- SUM_COMPONENTS_TO_UNIT_TOTAL 1.0, schema 1.2: ARITHMETIC, chỉ UNIT_DERIVATION, PENDING_HUMAN_APPROVAL.
- Giữ nguyên bốn quy tắc khác và toàn bộ 14 hồ sơ suy luận/tái dựng cũ. Registry tra ID duy nhất, không giải nhiều phiên bản cùng ID; dùng ID chuyên biệt được yêu cầu cho phép để bảo toàn tham chiếu cũ. Không mở DIFFERENCE, RATIO hoặc accounting identity cho unit.
- Hướng dẫn 1.2 chờ duyệt, dựa trên 1.1 chưa được coi là đã duyệt. Định nghĩa chỉ tại [hướng dẫn](../../support_annotation/annotation_guideline.md#17-sum-ở-cấp-đơn-vị-bổ-sung-12-chờ-duyệt) và [registry](../../support_annotation/inference_rules.jsonl).
- Nội dung mới: tổng của >=2 toán hạng có dấu, chỉ trong candidate, đúng định danh/ngữ cảnh, chứng minh danh sách đóng/không thiếu/chồng lấn, phép cộng chính xác, kiểm tra xung đột và duyệt độc lập. Xem đủ UD-SUM-01..12 trong hướng dẫn; báo cáo này không phải tài liệu định nghĩa thứ ba.
- Khác biệt được công khai: [] trong draft pending không kết luận không có bằng chứng; được ghi đối chiếu dữ kiện riêng của application nhưng không nhân bản nguồn/định nghĩa chung. Nhóm mới chưa duyệt nằm ở audit proposal_only, ngoài support_sets.

## Q017/U1

C21 chứa ba số trong cột đầu Quy II năm 2026, VND: 55.226.578.630.280 + 241.858.826.959 + 88.808.716.607 = **55.557.246.173.846 VND**. Raw dòng Cộng vẫn 55.857.246.173.846; không sửa source. Hồ sơ giữ từng span, dòng/cột, đơn vị, phép cộng và xung đột.

User đã xác nhận tổng đúng trên PDF trang 31; chỉ ghi VERIFIED_OCR_ERROR cho tổng. **Chưa có xác minh độc lập ba toán hạng và composition/layout đầy đủ**. Vì vậy đây là đề xuất có điều kiện, không phải application đủ điều kiện chấp nhận. C21 vẫn NEEDS_REVIEW, U1 support_sets=[], LOOKUP giữ nguyên; không thêm Gold singleton.

Giữ nguyên lời human_decision. OCR review cũ cập nhật VERIFIED_SOURCE_PENDING_HUMAN_REVIEW, pdf_needed=false vì kiểm tra tổng đã có; pair/application vẫn cần PDF cho các thành phần và bố cục, không mâu thuẫn hai phạm vi kiểm tra.

Đã rà riêng 30 ứng viên Q017 trong [q017_alternative_review.jsonl](q017_alternative_review.jsonl): 25 khác nguồn; C13/C17 là nhãn doanh thu bộ phận thuần, C27 lời dẫn bộ phận, C29 chính sách doanh thu thuê; không có alternative trước giảm trừ đầy đủ được xác lập độc lập với C21. Không coi đây là chứng minh tự động đã tìm hết mọi nhóm ngữ nghĩa.

## Tác động toàn tập

[Bảng tác động](impact_analysis.md), [dữ liệu 155 units](impact_analysis.jsonl), [sàng lọc 2.430 candidate memberships](candidate_screening.jsonl) bao phủ 81 query. Đây là sàng lọc toàn tập và đọc sâu các trường hợp mục tiêu, không phải gán lại 4.650 nhãn hoặc chứng nhận ngữ nghĩa toàn corpus. Từ khóa chỉ tìm dấu hiệu, không chứng minh composition. Không application SUM mới nào được chấp nhận.

- Q025: có tổng trực tiếp mã 130, nhưng 131/135/136 không đủ chứng minh toàn bộ thành phần. Không tạo nhóm SUM hoặc đổi nhãn.
- Q026: thiếu đầy đủ các nhóm dài hạn; tổng nguồn vốn 440 không tự thay tổng tài sản qua SUM, còn cần accounting identity riêng. Không đổi nhãn.
- Q066: chỉ hai loại tồn kho ở đoạn trích, gross và allowance; thiếu các loại còn lại, không cộng để thay tổng net.
- Q034/Q052: dấu hiệu composition tiền/equivalents, nhưng cần xác minh OCR/cột và đầy đủ. Q069/Q080: công thức CF70 có dấu nhưng cần xác minh header/row60; nhóm tái dựng đã có không tự chuyển hoặc nhân đôi thành DERIVED.
- Q001: toàn bộ hồ sơ giữ nguyên, không thay rule miền tồn kho bằng SUM chung.

## Kiểm tra

- {result['total_tests']} kiểm thử đạt: 46 cũ, 3 tích hợp, 36 SUM (bao gồm positive singleton/multichunk/direct alternative/OCR đã duyệt và toàn bộ nhóm negative yêu cầu).
- Validator dữ liệu thật: machine PASS, HUMAN_REVIEW_REQUIRED; không có FAIL cấu trúc. Chế độ final bị chặn đúng như dự kiến. Kiểm tra chỉ xác nhận hồ sơ/cấu trúc/truy vết/phép cộng đã ghi, không chứng minh composition, xác thực người duyệt hay phát hiện mọi nguồn thông tin bị che giấu.
- {len(protections)}/{len(protections)} SHA256 protected giữ nguyên; protected_inputs.json và worklist nguyên byte. Nhãn, support_type, trạng thái mọi pair và support_sets mọi unit không đổi. Không sửa requirements/exclusions/RQ1, không đổi bộ đánh giá AND/OR, không retrieval/ranking/metrics/experiment/QA.
- 199 issues master, thêm 2 review; 15 inference records, trong đó Q017 chỉ proposal. Queue mới sinh từ master và khớp 199 hồ sơ; queue 20261012 giữ nguyên làm lịch sử.
- [verification.json](verification.json) chứa log tests/hash/danh sách file thay đổi. [record_change_log.json](record_change_log.json) ghi trước/sau; [guideline diff](guideline_v1.1_to_v1.2.diff), [registry diff](rule_registry_diff.json). [before.zip](before.zip) bảo toàn bản trước sửa và bản 1.1.
- Bất nhất có trước: Q017 đã có lời đối chiếu PDF nhưng cờ/trạng thái/lý do cặp chưa đồng bộ; hash needs_review và queue 20261012 cũng cũ hơn lời đối chiếu. Lưu nguyên bản trước sửa, cập nhật working manifest; không re-freeze protected hashes. Lệnh finalize lịch sử được chặn trước khi ghi file.

## Các việc người nghiên cứu còn phải duyệt

1. Hướng dẫn 1.2 và SUM_COMPONENTS_TO_UNIT_TOTAL 1.0, bao gồm chính sách ALLOW_VERIFIED_TOTAL_OCR_ONLY (Q017_U1_SUM_RULE_APPROVAL).
2. Ba toán hạng C21 đúng chữ số/cột VND Q2/2026, danh sách đóng VII.1 không thiếu hàng/chồng lấn, dấu và tối thiểu; sau đó duyệt hoặc bác lần áp dụng (Q017_U1_SUM_APPLICATION_C21).
3. Các nghi vấn/nhóm thay thế khác vẫn theo needs_review master, không tự kế thừa phê duyệt từ rule.

Nhập quyết định có căn cứ vào needs_review master; không sửa queue dẫn xuất làm nguồn. Không tự hiểu xác nhận PDF thành APPROVE hỗ trợ. Chạy lại validator sau khi đồng bộ hồ sơ có phê duyệt thật; chưa xuất canonical unit_support.jsonl.
"""
    (AUDIT / "migration_report.md").write_text(report, encoding="utf-8")
    print(json.dumps(dict(tests=result["total_tests"],machine="PASS",semantic="HUMAN_REVIEW_REQUIRED",protected=len(protections),q001_preserved=q001_preserved),ensure_ascii=False))


if __name__ == "__main__":
    if any("human_adjudication" in r for r in load(SUPPORT / "needs_review.jsonl")):
        raise SystemExit("Historical SUM migration is frozen after adjudication schema migration. Use standardize_rq2_adjudication.py queue or the read-only validator; no historical output overwritten.")
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["snapshot", "prepare", "queue", "impact", "verify"])
    args = p.parse_args()
    {"snapshot":snapshot, "prepare":prepare, "queue":refresh_queue, "impact":impact, "verify":verify}[args.command]()
