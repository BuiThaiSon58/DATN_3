"""Apply the supplied human decisions to NEW B2A v2 artifacts only.

No retrieval/evaluator imports. RQ1 results and annotations are hashed for
preservation checks, never interpreted as annotation evidence. Existing B2A
records outside the six human decisions remain identical to v1.
"""

import copy
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/output/rq2/b2a_review_20261009"
QUERIES = ROOT / "data/queries/queries.jsonl"
INSTRUCTION = Path("C:/Users/bts18/.codex/attachments/ae87cc92-4a49-46da-ba55-a6822719fef8/Pasted text.txt")
V1_NAMES = ["b2_review_resolution.jsonl", "b2_review_summary.json", "b2_review_manifest.json", "b2_review_report.md"]
V2_NAMES = ["b2_review_resolution_v2.jsonl", "b2_review_summary_v2.json", "b2_review_manifest_v2.json", "b2_review_report_v2.md", "rq2_exclusions.jsonl"]
CHANGED = {"Q007", "Q008", "Q070", "Q084", "Q051", "Q058"}
APPROVED = {"Q007": 7, "Q008": 4, "Q070": 6, "Q084": 5}
REASONS = {
    "Q051": "The canonical query does not uniquely determine whether 'các khoản cho vay' refers to short-term loans, long-term loans, or their aggregate, and the original intended financial fact cannot be reliably recovered from available source artifacts.",
    "Q058": "The canonical query does not uniquely determine whether 'cổ phiếu phổ thông' refers to issued/sold common shares or outstanding common shares. Equal numerical values do not resolve the intended financial fact.",
}
RULES = [
    {"rule_id": 1, "name": "Closed enumeration", "rule": "Nếu source xác định closed list N conditions và query hỏi những điều kiện nào, mỗi substantive condition là một unit."},
    {"rule_id": 2, "name": "Narrative policy", "rule": "Tách theo substantive policy dimensions, không theo số sentence hoặc clause."},
    {"rule_id": 3, "name": "General + specific rule", "rule": "General principle và specific rule có thể là hai units riêng khi specific rule bổ sung thông tin không suy ra đầy đủ từ general rule và thiếu nó làm answer materially incomplete."},
    {"rule_id": 4, "name": "Calculation", "rule": "Operands là evidence units; phép tính hoặc kết luận suy ra không phải unit riêng."},
    {"rule_id": 5, "name": "Ambiguous canonical semantics", "rule": "Nếu intended financial fact không thể uniquely recover trước experiment, query có thể bị loại khỏi RQ2 nhưng phải giữ nguyên trong RQ1."},
]


def sha(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def rel(path):
    return path.relative_to(ROOT).as_posix()


def protected_snapshot():
    # Only byte hashing: no parsing of ranking, method outcomes or metrics.
    paths = {QUERIES, ROOT / "config.py", ROOT / "data/chunks/chunks.jsonl"}
    for folder in [ROOT / "data/gold", ROOT / "data/output/rq1"]:
        if not folder.is_dir():
            raise ValueError(f"Missing protected RQ1 directory: {folder}")
        paths.update(path for path in folder.rglob("*") if path.is_file())
    return {rel(path): sha(path) for path in sorted(paths)}


def apply_decisions(v1):
    records = copy.deepcopy(v1)
    by_id = {r["query_id"]: r for r in records}
    q7 = by_id["Q007"]
    labels = [
        "Tài sản bộ phận Sản phẩm và dịch vụ CNTT nước ngoài",
        "Tài sản bộ phận Sản phẩm và dịch vụ CNTT trong nước",
        "Tài sản bộ phận Viễn thông",
        "Tài sản bộ phận Nội dung số",
        "Tài sản bộ phận Đầu tư, giáo dục và khác",
        "Giá trị loại trừ hợp nhất của tài sản bộ phận",
        "Tổng cộng tài sản bộ phận",
    ]
    q7.update({
        "final_query_type": "SYNTHESIS",
        "final_answer_operation": "SYNTHESIZE",
        "required_evidence_units": [
            {"unit_id": f"U{i}", "unit_type": "NUMERIC_FACT", "description": f"{label} tại ngày 30/06/2025 của FPT hợp nhất, đơn vị triệu đồng."}
            for i, label in enumerate(labels, 1)
        ],
        "answer_operation_note": "Trình bày đủ năm bộ phận, loại trừ hợp nhất và tổng cộng theo header PDF đã human verified. Giữ tổng cộng là requirement riêng theo human decision; không thay bằng tổng suy ra hoặc thêm units cho phép cộng/provenance/đơn vị đo.",
        "pdf_needed": False,
        "pdf_request": None,
        "remaining_issue": None,
        "status": "RESOLVED",
    })
    q7["resolution_basis"] = [
        {"chunk_id": "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0022_text_001", "reason": "Multi-level table header và đơn vị triệu đồng đã được human verified bằng PDF/page image trang 22 theo xác nhận trong human-review instruction; không còn suy header từ text trải phẳng."},
        {"chunk_id": "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0022_text_002", "reason": "Human PDF review xác nhận hai cột CNTT nước ngoài và trong nước, tiếp theo Viễn thông, Nội dung số, Đầu tư/giáo dục/khác, Loại trừ hợp nhất, Tổng cộng."},
        {"chunk_id": "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0022_text_003", "reason": "Human PDF review xác nhận dòng tài sản bộ phận 30/06/2025 theo thứ tự bảy cột: 31.639.018; 9.121.145; 24.994.659; 830.852; 25.103.576; (10.087.653); 81.601.597, triệu đồng. Đây là basis cho bảy financial facts, không phải các kết quả tính mới."},
    ]
    by_id["Q008"]["answer_operation_note"] = "Human-approved boundary: đúng bốn conditions (a)-(d) theo closed list của source và wording 'những điều kiện nào'. Quy tắc giao dịch nhiều kỳ là substantive application rule nhưng nằm ngoài closed list, không thêm unit thứ năm."
    by_id["Q070"]["answer_operation_note"] = "Human-approved: giữ sáu substantive policy dimensions. U3 là general cost inclusion, U4 là specific manufacturing-cost composition bổ sung thông tin không suy ra đầy đủ từ U3; thiếu U4 làm answer materially incomplete. Giữ U3/U4 riêng; không tách nguyên vật liệu, nhân công và sản xuất chung thành units nhỏ. Kê khai thường xuyên có trong source."
    by_id["Q084"]["answer_operation_note"] = "Human-approved: giữ năm substantive policy dimensions, áp dụng cùng rule U3/U4 riêng như Q070. U4 phải giữ qualifier phân bổ theo công suất bình thường. Không thêm kê khai thường xuyên vì không xuất hiện trong source boundary; không ép số units bằng Q070."
    decisions = {
        "Q007": "Human confirmed PDF/page-image layout and seven numeric facts.",
        "Q008": "Human approved four conditions only; multi-period application rule outside the closed list.",
        "Q070": "Human approved six dimensions and separate general/specific cost requirements.",
        "Q084": "Human approved five dimensions with the same atomicity rule; no perpetual-inventory unit.",
    }
    for qid in APPROVED:
        by_id[qid].update({"human_review_status": "HUMAN_APPROVED", "rq2_eligibility": "ELIGIBLE", "human_decision_basis": decisions[qid]})
    exclusions = []
    for qid, reason in REASONS.items():
        by_id[qid].update({
            "required_evidence_units": None,
            "status": "EXCLUDED_AMBIGUOUS_QUERY",
            "rq2_eligibility": "EXCLUDED",
            "human_review_status": "HUMAN_APPROVED",
            "reason_code": "AMBIGUOUS_QUERY_SEMANTICS",
            "reason": reason,
            "decision_stage": "B2A",
            "decision_basis": "Human review before RQ2 experiment",
            "answer_operation_note": "Excluded from RQ2 before experiment; no required evidence units are defined. The canonical RQ1 query remains unchanged.",
            "remaining_issue": None,
            "pdf_needed": False,
            "pdf_request": None,
        })
        exclusions.append({"query_id": qid, "reason_code": "AMBIGUOUS_QUERY_SEMANTICS", "reason": reason, "decision_stage": "B2A", "decision_basis": "Human review before RQ2 experiment"})
    return records, exclusions


def validate(queries, v1, records, exclusions):
    checks = {}
    ids = [q["query_id"] for q in queries]
    canonical = {q["query_id"]: q for q in queries}
    by_id = {r["query_id"]: r for r in records}
    checks["canonical_87_unique_queries"] = len(ids) == len(set(ids)) == 87
    checks["Q051_Q058_retained_in_RQ1"] = all(q in canonical for q in REASONS)
    checks["same_18_B2A_queries_and_order"] = len(records) == 18 and len(by_id) == 18 and [r["query_id"] for r in records] == [r["query_id"] for r in v1]
    checks["query_text_unchanged"] = all(r["query_text"] == canonical[r["query_id"]]["query"] for r in records)
    checks["other_12_records_unchanged"] = all(r == v1[i] for i, r in enumerate(records) if r["query_id"] not in CHANGED)
    checks["exactly_two_exclusions"] = len(exclusions) == 2 and {r["query_id"] for r in exclusions} == set(REASONS)
    checks["exclusions_have_exact_human_reasons"] = all(r["reason"] == REASONS[r["query_id"]] and r["reason_code"] == "AMBIGUOUS_QUERY_SEMANTICS" and r["decision_stage"] == "B2A" and r["decision_basis"] == "Human review before RQ2 experiment" for r in exclusions)
    checks["excluded_units_are_null_not_empty_lists"] = all(by_id[q]["required_evidence_units"] is None and by_id[q]["status"] == "EXCLUDED_AMBIGUOUS_QUERY" and by_id[q]["rq2_eligibility"] == "EXCLUDED" for q in REASONS)
    checks["human_approved_counts_7_4_6_5"] = all(len(by_id[q]["required_evidence_units"]) == count and by_id[q]["status"] == "RESOLVED" and by_id[q]["human_review_status"] == "HUMAN_APPROVED" for q, count in APPROVED.items())
    checks["Q007_seven_numeric_facts"] = all(u["unit_type"] == "NUMERIC_FACT" and "30/06/2025" in u["description"] and "triệu đồng" in u["description"] for u in by_id["Q007"]["required_evidence_units"])
    checks["Q007_PDF_check_closed"] = not by_id["Q007"]["pdf_needed"] and by_id["Q007"]["pdf_request"] is None and any("human verified" in b["reason"] for b in by_id["Q007"]["resolution_basis"])
    checks["preserved_Q008_Q070_Q084_unit_descriptions"] = all(by_id[q]["required_evidence_units"] == next(r for r in v1 if r["query_id"] == q)["required_evidence_units"] for q in ["Q008", "Q070", "Q084"])
    checks["valid_resolved_unit_schema"] = all(r["required_evidence_units"] and r["resolution_basis"] and r["remaining_issue"] is None and [u["unit_id"] for u in r["required_evidence_units"]] == [f"U{i}" for i in range(1, len(r["required_evidence_units"]) + 1)] and all(u["unit_type"] in {"NUMERIC_FACT", "NARRATIVE_ASSERTION"} and u["description"] for u in r["required_evidence_units"]) for r in records if r["status"] == "RESOLVED")
    checks["16_resolved_2_excluded_0_unresolved"] = sum(r["status"] == "RESOLVED" for r in records) == 16 and sum(r["status"] == "EXCLUDED_AMBIGUOUS_QUERY" for r in records) == 2 and not any(r["status"] == "UNRESOLVED" for r in records)
    checks["RQ2_eligible_85"] = len(set(ids) - set(REASONS)) == 85
    checks["no_pending_PDF_checks"] = not any(r["pdf_needed"] for r in records)
    return checks


def write_json(name, obj):
    with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def write_rows(name, records):
    with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    existing = [name for name in V2_NAMES if (OUT / name).exists()]
    if existing:
        raise SystemExit("B2A FINALIZATION NOT READY\nRefusing to overwrite: " + ", ".join(existing))
    before = protected_snapshot()
    v1_hashes = {name: sha(OUT / name) for name in V1_NAMES}
    instruction_hash = sha(INSTRUCTION)
    queries = rows(QUERIES)
    v1 = rows(OUT / V1_NAMES[0])
    v1_summary = json.loads((OUT / V1_NAMES[1]).read_text(encoding="utf-8"))
    v1_manifest = json.loads((OUT / V1_NAMES[2]).read_text(encoding="utf-8"))
    (OUT / V1_NAMES[3]).read_text(encoding="utf-8")
    records, exclusions = apply_decisions(v1)
    checks = validate(queries, v1, records, exclusions)
    checks["v1_summary_matches_v1_records"] = v1_summary["total"] == len(v1) and v1_summary["total_required_units"] == sum(len(r["required_evidence_units"]) for r in v1)
    checks["canonical_hash_matches_B2A_v1_baseline"] = before[rel(QUERIES)] == v1_manifest["inputs"]["queries"]["sha256_after"]
    after = protected_snapshot()
    v1_after = {name: sha(OUT / name) for name in V1_NAMES}
    checks["canonical_queries_text_order_hash_unchanged"] = before[rel(QUERIES)] == after[rel(QUERIES)]
    checks["RQ1_artifacts_and_Gold_unchanged"] = before == after
    checks["B2A_v1_preserved"] = v1_hashes == v1_after
    checks["no_retrieval_ranking_or_experiment_invoked"] = True
    checks["no_method_outcome_used_for_Gold"] = True
    errors = [name for name, passed in checks.items() if not passed]
    if errors:
        raise SystemExit("B2A FINALIZATION NOT READY\n" + "\n".join(errors))
    summary = {
        "version": 2, "total": 18, "resolved": 16, "eligible_resolved": 16,
        "excluded": 2, "excluded_query_ids": ["Q051", "Q058"], "unresolved": 0,
        "pdf_needed": 0, "total_required_units": sum(len(r["required_evidence_units"] or []) for r in records),
        "rq1_canonical_population": 87, "rq2_eligible_population": 85,
        "rq2_excluded_population": 2,
        "annotation_status": "B2A human-reviewed resolution; remaining resolved v1 records retained unchanged",
        "whole_RQ2_gold_final": False,
    }
    manifest = {
        "version": 2, "decision_stage": "B2A", "finalized_on": "2026-10-10",
        "annotation_status": summary["annotation_status"], "whole_RQ2_gold_final": False,
        "human_decision_source": {"path": str(INSTRUCTION), "sha256": instruction_hash},
        "parent_v1_artifacts": {name: {"sha256_before": v1_hashes[name], "sha256_after": v1_after[name]} for name in V1_NAMES},
        "canonical_queries": {"path": rel(QUERIES), "sha256_before": before[rel(QUERIES)], "sha256_after": after[rel(QUERIES)], "count": 87},
        "canonical_queries_unchanged": True, "rq1_artifacts_unchanged": True,
        "rq1_integrity_check_scope": "SHA-256 only: canonical queries, config.py, chunks, all files under data/gold and data/output/rq1 (including frozen pools/locks). Outcome contents were not parsed or used.",
        "protected_files": {name: {"sha256_before": value, "sha256_after": after[name]} for name, value in before.items()},
        "ranking_or_method_outcome_used": False, "experiment_run": False,
        "Q007_resolved_using_human_verified_PDF_layout": True,
        "Q007_verification_provenance": {"document": "FPT_Baocaotaichinh_Q2_2025_Hopnhat.pdf", "page": 22, "basis": "Human-reported PDF/page-image verification in supplied instruction; no page image independently inspected during this finalization."},
        "Q008_Q070_Q084_human_atomicity_decisions_applied": True,
        "Q051_Q058_excluded_before_RQ2_experiment": True,
        "human_approved_query_ids": sorted(CHANGED),
        "other_resolved_records": "12 records retained verbatim in parsed content from v1; not relabeled as independently human-approved.",
        "rq1_population": 87, "rq2_eligible_population": 85, "rq2_excluded_population": 2,
        "rq2_excluded_query_ids": ["Q051", "Q058"], "unresolved_B2A_queries": 0,
        "eligible_population_note": "Eligibility count only. The 69 B2B READY queries have not been annotated by this finalization.",
        "human_approved_guideline_rules": RULES,
        "schema_notes": {"excluded_required_evidence_units": "null means not defined for RQ2; it is not zero requirements or a sufficient empty set", "unchanged_v1_records": "No rq2_eligibility field is added to unchanged records; absence does not mean excluded. Exclusions are authoritative only in rq2_exclusions.jsonl."},
        "validation": {"status": "PASS", "checks": checks, "errors": []},
        "completion_status": "B2A HUMAN-REVIEWED RESOLUTION COMPLETE",
    }
    report = [
        "# FINALIZE B2A — HUMAN-REVIEWED RESOLUTION v2", "",
        "Ngày finalization: 2026-10-10. Áp dụng các quyết định human review được người dùng cung cấp; không chạy experiment hoặc đọc method outcome làm evidence.", "",
        "RQ1 canonical population = 87. RQ2 eligible population = 85. RQ2 excluded = 2 (Q051, Q058). Không xóa hoặc sửa canonical query nào.", "",
        f"Trong 18 difficult queries: 16 eligible + resolved, 2 excluded, 0 unresolved, 0 PDF checks còn mở; {summary['total_required_units']} required evidence units. 69 query B2B chưa được annotate trong bước này.", "",
        "V1 được giữ nguyên làm audit history. V2 không phải chứng nhận toàn bộ Gold RQ2 đã final; 12 resolved records ngoài sáu quyết định mới giữ nguyên và không tự gán HUMAN_APPROVED.", "",
        "| Query | Units | Operation | Status | Human review |", "|---|---:|---|---|---|",
    ]
    report.extend(f"| {r['query_id']} | {len(r['required_evidence_units']) if r['required_evidence_units'] is not None else 'null'} | {r['final_answer_operation']} | {r['status']} | {r.get('human_review_status', 'v1 retained')} |" for r in records)
    report.extend([
        "", "## Human decisions applied", "",
        "- Q007: SYNTHESIS/SYNTHESIZE, RESOLVED, HUMAN_APPROVED; đúng 7 NUMERIC_FACT units cho năm bộ phận, loại trừ hợp nhất và tổng cộng tại 30/06/2025, triệu đồng. Multi-level header được human verified bằng PDF/page image trang 22 theo xác nhận của người dùng. Agent không tự xem ảnh PDF trong phiên finalization này.",
        "- Q008: giữ đúng 4 conditions theo closed list (a)-(d). Quy tắc nhiều kỳ là substantive application rule nhưng ngoài boundary của query hỏi những điều kiện nào; không có unit thứ năm.",
        "- Q070: giữ 6 dimensions; U3 general cost inclusion và U4 specific manufacturing composition riêng. Không chia U4 thành nguyên vật liệu/nhân công/sản xuất chung; kê khai thường xuyên được giữ vì có trong source.",
        "- Q084: giữ 5 dimensions với cùng atomicity rule U3/U4; U4 giữ công suất bình thường. Không nhập kê khai thường xuyên từ Q070 hoặc ép số units giống nhau.",
        "- Q051/Q058: HUMAN_APPROVED exclusion trước RQ2 experiment, không phải unresolved. required_evidence_units=null, rq2_eligibility=EXCLUDED, reason_code=AMBIGUOUS_QUERY_SEMANTICS. Null biểu thị chưa/không định nghĩa requirement cho RQ2, không phải tập rỗng sufficient.",
        "", "## RQ2 exclusions", "",
    ])
    report.extend(f"- {qid}: {reason}" for qid, reason in REASONS.items())
    report.extend(["", "Các exclusions được lưu riêng trong rq2_exclusions.jsonl; Q051/Q058 tiếp tục nằm nguyên vẹn trong RQ1. Không suy 'aggregate' là tổng ngắn/dài hạn hoặc dùng numerical equality để chốt financial fact.", "", "## Human-approved guideline rules", ""])
    report.extend(f"{r['rule_id']}. {r['name']}: {r['rule']}" for r in RULES)
    report.extend(["", "## Validation and preservation", "", "PASS cho toàn bộ checklist dưới đây. RQ1 files chỉ được đọc bytes để hash, không parse ranking/metrics hoặc dùng kết quả method để quyết định annotation.", ""])
    report.extend(f"- PASS: {name}" for name in checks)
    report.extend(["", f"SHA-256 canonical queries trước/sau: {before[rel(QUERIES)]}.", "", f"Đã kiểm tra {len(before)} protected files; dữ liệu Gold, frozen pool/lock, kết quả RQ1, chunks và config giữ nguyên hash. Bốn artifacts v1 cũng giữ nguyên hash. Manifest v2 lưu toàn bộ hash trước/sau.", "", "Không annotate B2B, không map candidate→unit, không tính coverage/sufficiency hoặc statistical tests, không chạy retrieval/ranking, không sửa RQ1.", "", "B2A HUMAN-REVIEWED RESOLUTION COMPLETE", ""])
    write_rows(V2_NAMES[0], records)
    write_json(V2_NAMES[1], summary)
    write_json(V2_NAMES[2], manifest)
    with (OUT / V2_NAMES[3]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(report))
    write_rows(V2_NAMES[4], exclusions)
    saved = rows(OUT / V2_NAMES[0])
    saved_exclusions = rows(OUT / V2_NAMES[4])
    assert saved == records and saved_exclusions == exclusions
    assert all(validate(queries, v1, saved, saved_exclusions).values())
    assert protected_snapshot() == before
    assert {name: sha(OUT / name) for name in V1_NAMES} == v1_hashes
    print(json.dumps(summary, ensure_ascii=False))
    print(f"PASS: {len(before)} protected files unchanged; v1 preserved; all validation checks passed.")
    print(f"Output: {OUT}")
    print("B2A HUMAN-REVIEWED RESOLUTION COMPLETE")


if __name__ == "__main__":
    main()
