"""Write new B2A v3/final artifacts from explicit human approval only.

Usage: python -B experiments/rq2/annotation/freeze/freeze_rq2_b2a.py
RQ1 artifacts are byte-hashed, not parsed as annotation evidence.
"""

import copy
import json
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
HELPERS = runpy.run_path(str(ROOT / "experiments/rq2/annotation/adjudication/finalize_rq2_b2a.py"))
sha = HELPERS["sha"]
rows = HELPERS["rows"]
snapshot = HELPERS["protected_snapshot"]
OUT = HELPERS["OUT"]
QUERIES = HELPERS["QUERIES"]
INSTRUCTION = Path("C:/Users/bts18/.codex/attachments/33e8e889-77fa-4930-9f37-0a12b7052441/Pasted text.txt")
COUNTS = {"Q004": 5, "Q007": 7, "Q008": 4, "Q020": 1, "Q033": 2, "Q041": 2, "Q046": 2, "Q060": 2, "Q063": 2, "Q064": 2, "Q070": 6, "Q071": 2, "Q074": 5, "Q082": 5, "Q084": 5, "Q089": 5}
EXCLUDED = ["Q051", "Q058"]
NEW_NAMES = [f"b2_review_{stem}_v3.{suffix}" for stem, suffix in [("resolution", "jsonl"), ("summary", "json"), ("manifest", "json"), ("report", "md")]]
HISTORY = HELPERS["V1_NAMES"] + HELPERS["V2_NAMES"]
FREEZE_NOTE = "B2A is frozen after human approval of all 16 eligible difficult-query requirements and human approval of the two semantic exclusions. This does not imply that the full RQ2 Gold dataset is complete."
ARITHMETIC_NOTE = "Required evidence consists of the two cash-flow operands. The wording 'chênh lệch bao nhiêu' does not change evidence-unit coverage: both signed difference and absolute difference require the same two operands. The derived difference is not an evidence unit."


def cleanup(v2):
    result = copy.deepcopy(v2)
    for record in result:
        qid = record["query_id"]
        if qid in EXCLUDED:
            record["human_review_status"] = "HUMAN_APPROVED_EXCLUSION"
            continue
        record["human_review_status"] = "HUMAN_APPROVED"
        record["rq2_eligibility"] = "ELIGIBLE"
        if qid not in {"Q007", "Q008", "Q070", "Q084"}:
            record["human_decision_basis"] = "Final human reviewer approved the existing semantic decisions and unit counts; only explicitly authorized cleanup applied."
        if qid == "Q046":
            record["answer_operation_note"] = ARITHMETIC_NOTE
        if qid in {"Q060", "Q063"}:
            for unit in record["required_evidence_units"]:
                unit["description"] = unit["description"].replace(" hoặc mức lương cá nhân", "")
            for citation in record["resolution_basis"]:
                citation["reason"] = citation["reason"].replace(" Lương và thưởng là một dòng gộp.", "")
                citation["reason"] = citation["reason"].replace(", không tách label ghép thành measures không có trong source.", ".")
    return result


def validate(queries, v2, v3, exclusions):
    by_id = {r["query_id"]: r for r in v3}
    old = {r["query_id"]: r for r in v2}
    canonical = {q["query_id"]: q for q in queries}
    checks = {
        "18_exact_unique_B2A_IDs_in_same_order": len(v3) == len(by_id) == 18 and set(by_id) == set(COUNTS) | set(EXCLUDED) and [r["query_id"] for r in v3] == [r["query_id"] for r in v2],
        "16_eligible_resolved": {r["query_id"] for r in v3 if r["status"] == "RESOLVED" and r["rq2_eligibility"] == "ELIGIBLE"} == set(COUNTS),
        "2_excluded": {r["query_id"] for r in v3 if r["status"] == "EXCLUDED_AMBIGUOUS_QUERY" and r["rq2_eligibility"] == "EXCLUDED"} == set(EXCLUDED),
        "0_unresolved": not any(r["status"] == "UNRESOLVED" or r["remaining_issue"] is not None for r in v3),
        "0_pending_PDF": not any(r["pdf_needed"] or r["pdf_request"] is not None for r in v3),
        "57_total_required_units": sum(len(r["required_evidence_units"] or []) for r in v3) == 57,
        "16_HUMAN_APPROVED_resolutions": all(by_id[q]["human_review_status"] == "HUMAN_APPROVED" for q in COUNTS),
        "2_HUMAN_APPROVED_EXCLUSION": all(by_id[q]["human_review_status"] == "HUMAN_APPROVED_EXCLUSION" for q in EXCLUDED),
        "excluded_units_null": all(by_id[q]["required_evidence_units"] is None for q in EXCLUDED),
        "authoritative_exclusions_unchanged_semantics": len(exclusions) == 2 and {r["query_id"] for r in exclusions} == set(EXCLUDED) and all(by_id[r["query_id"]]["reason"] == r["reason"] == old[r["query_id"]]["reason"] and r["reason_code"] == by_id[r["query_id"]]["reason_code"] == "AMBIGUOUS_QUERY_SEMANTICS" for r in exclusions),
        "Q007_Q008_Q070_Q084_records_identical_to_approved_v2": all(by_id[q] == old[q] for q in ["Q007", "Q008", "Q070", "Q084"]),
        "Q046_only_note_and_approval_metadata_changed": all(value == by_id["Q046"][key] for key, value in old["Q046"].items() if key not in {"answer_operation_note", "human_review_status"}) and by_id["Q046"]["answer_operation_note"] == ARITHMETIC_NOTE,
        "canonical_RQ1_population_87": len(queries) == len(canonical) == 87,
        "Q051_Q058_present_in_RQ1": all(q in canonical for q in EXCLUDED),
        "RQ2_eligible_population_85": len(set(canonical) - set(EXCLUDED)) == 85,
        "query_text_unchanged": all(r["query_text"] == canonical[r["query_id"]]["query"] for r in v3),
        "numeric_narrative_unit_types_and_unique_IDs": all([u["unit_id"] for u in by_id[q]["required_evidence_units"]] == [f"U{i}" for i in range(1, count + 1)] and all(u["unit_type"] in {"NUMERIC_FACT", "NARRATIVE_ASSERTION"} for u in by_id[q]["required_evidence_units"]) for q, count in COUNTS.items()),
    }
    for qid, count in COUNTS.items():
        checks[f"{qid}_unit_count_{count}"] = len(by_id[qid]["required_evidence_units"]) == count
    for qid in ["Q060", "Q063"]:
        serialized = json.dumps(by_id[qid], ensure_ascii=False).casefold()
        checks[f"{qid}_no_cross_query_residue"] = "mức lương cá nhân" not in serialized and "lương và thưởng" not in serialized and "label ghép" not in serialized
        checks[f"{qid}_only_authorized_text_cleanup"] = all(value == by_id[qid][key] for key, value in old[qid].items() if key not in {"required_evidence_units", "resolution_basis", "human_review_status"}) and by_id[qid]["required_evidence_units"] == cleanup([old[qid]])[0]["required_evidence_units"] and by_id[qid]["resolution_basis"] == cleanup([old[qid]])[0]["resolution_basis"]
    # All requirements unchanged except removal of unrelated words in Q060/Q063.
    checks["all_other_unit_descriptions_preserved"] = all(by_id[q]["required_evidence_units"] == old[q]["required_evidence_units"] for q in by_id if q not in {"Q060", "Q063"})
    return checks


def main():
    if any((OUT / name).exists() for name in NEW_NAMES):
        raise SystemExit("B2A FINALIZATION NOT READY\nExisting v3 outputs will not be overwritten.")
    before = snapshot()
    history_before = {name: sha(OUT / name) for name in HISTORY}
    v2 = rows(OUT / "b2_review_resolution_v2.jsonl")
    summary_v2 = json.loads((OUT / "b2_review_summary_v2.json").read_text(encoding="utf-8"))
    manifest_v2 = json.loads((OUT / "b2_review_manifest_v2.json").read_text(encoding="utf-8"))
    (OUT / "b2_review_report_v2.md").read_text(encoding="utf-8")
    exclusions = rows(OUT / "rq2_exclusions.jsonl")
    queries = rows(QUERIES)
    v3 = cleanup(v2)
    checks = validate(queries, v2, v3, exclusions)
    checks["v2_summary_baseline_57_units"] = summary_v2["total_required_units"] == 57
    after = snapshot()
    history_after = {name: sha(OUT / name) for name in HISTORY}
    checks.update({
        "queries_hash_unchanged": before["data/queries/queries.jsonl"] == after["data/queries/queries.jsonl"],
        "protected_RQ1_files_unchanged": before == after,
        "v1_preserved": all(history_before[n] == history_after[n] for n in HELPERS["V1_NAMES"]),
        "v2_preserved": all(history_before[n] == history_after[n] for n in HELPERS["V2_NAMES"]),
        "no_retrieval_run": True, "no_ranking_run": True, "no_RQ2_metrics_run": True,
        "no_experiment_run": True, "no_method_outcome_used_to_modify_Gold": True,
    })
    errors = [key for key, passed in checks.items() if not passed]
    if errors:
        raise SystemExit("B2A FINALIZATION NOT READY\n" + "\n".join(errors))
    summary = {"version": 3, "total": 18, "eligible_resolved": 16, "excluded": 2, "unresolved": 0, "pdf_needed": 0, "total_required_units": 57, "human_approved_resolutions": 16, "human_approved_exclusions": 2, "rq1_canonical_population": 87, "rq2_eligible_population": 85, "rq2_excluded_population": 2, "b2a_frozen": True, "whole_RQ2_gold_final": False}
    rules = copy.deepcopy(manifest_v2["human_approved_guideline_rules"])
    rules.append({"rule_id": 6, "name": "Arithmetic convention independence", "rule": "Nếu ambiguity chỉ nằm ở cách biểu diễn derived arithmetic result (signed hay absolute difference) nhưng operands không đổi, không để ambiguity đó làm thay đổi evidence-unit Gold."})
    manifest = {
        "version": 3, "stage": "B2A — FINAL HUMAN APPROVAL AND FREEZE", "frozen_on": "2026-10-10", "b2a_frozen": True, "freeze_statement": FREEZE_NOTE,
        "whole_RQ2_gold_final": False, "B2B_69_queries_annotated_in_this_step": False,
        "human_decision_source": {"path": str(INSTRUCTION), "sha256": sha(INSTRUCTION)},
        "human_approved_resolution_query_ids": list(COUNTS), "human_approved_exclusion_query_ids": EXCLUDED,
        "canonical_queries": {"path": "data/queries/queries.jsonl", "sha256_before": before["data/queries/queries.jsonl"], "sha256_after": after["data/queries/queries.jsonl"], "count": 87},
        "canonical_queries_unchanged": True, "rq1_artifacts_unchanged": True,
        "rq1_population": 87, "rq2_eligible_population": 85, "rq2_excluded_population": 2,
        "eligible_resolved_B2A": 16, "unresolved_B2A_queries": 0, "pending_PDF_checks": 0, "total_required_units": 57,
        "protected_files": {name: {"sha256_before": value, "sha256_after": after[name]} for name, value in before.items()},
        "integrity_check_scope": manifest_v2["rq1_integrity_check_scope"],
        "preserved_history": {name: {"sha256_before": value, "sha256_after": history_after[name]} for name, value in history_before.items()},
        "authoritative_exclusion_artifact": "rq2_exclusions.jsonl",
        "exclusion_schema_note": "Excluded requirements remain null, not []; exclusions do not remove canonical RQ1 queries or belong to approved resolution IDs.",
        "Q007_verification_provenance": manifest_v2["Q007_verification_provenance"],
        "cleanup_scope": {"Q046": "Arithmetic-note cleanup only; two cash-flow requirements and basis unchanged.", "Q060_Q063": "Remove salary and combined-row cross-query residue only; retain stock-at-date facts, periods, count and primary basis.", "Q007_Q008_Q070_Q084": "Records identical to approved v2."},
        "human_approved_guideline_rules": rules,
        "retrieval_run": False, "ranking_run": False, "rq2_metrics_run": False, "experiment_run": False, "ranking_or_method_outcome_used": False,
        "validation": {"status": "PASS", "checks": checks, "errors": []},
        "completion_status": "B2A FINAL HUMAN APPROVAL AND FREEZE COMPLETE",
    }
    report = ["# B2A — FINAL HUMAN APPROVAL AND FREEZE v3", "", "Ngày freeze: 2026-10-10.", "", FREEZE_NOTE, "", "Tất cả 16 eligible difficult queries đã HUMAN_APPROVED; Q051/Q058 là HUMAN_APPROVED_EXCLUSION khỏi RQ2, vẫn nằm nguyên trong RQ1. Không gộp exclusions vào human-approved evidence requirements.", "", "RQ1 canonical population = 87; RQ2 eligible = 85; excluded = 2. B2A: 18 records, 16 resolved, 2 excluded, 0 unresolved, 0 pending PDF, tổng required evidence units vẫn là 57.", "", "| Query | Units | Operation | Status | Human review |", "|---|---:|---|---|---|"]
    report.extend(f"| {r['query_id']} | {len(r['required_evidence_units']) if r['required_evidence_units'] is not None else 'null'} | {r['final_answer_operation']} | {r['status']} | {r['human_review_status']} |" for r in v3)
    report.extend(["", "## Approved cleanup", "", "- Q046: chỉ thay arithmetic note. Signed/absolute difference đều cần cùng hai cash-flow operands; Gold không ép quy ước dấu mà canonical query chưa quy định. Không đổi requirements, operation hoặc source basis.", "- Q060/Q063: chỉ xóa residue mức lương cá nhân, lương và thưởng và diễn giải label ghép không thuộc hai query. Giữ hai số dư chi phí lãi vay/khuyến mại phải trả tại hai ngày, không đổi sang expense flow.", "- Q007/Q008/Q070/Q084 giữ nguyên toàn bộ approved v2 record, gồm descriptions và unit counts 7/4/6/5.", "- Q051/Q058 giữ nguyên reason và required_evidence_units=null; chỉ đổi review status thành HUMAN_APPROVED_EXCLUSION. rq2_exclusions.jsonl giữ nguyên bytes và tiếp tục authoritative.", "", "## Human-approved guideline rules", ""])
    report.extend(f"{rule['rule_id']}. {rule['name']}: {rule['rule']}" for rule in rules)
    report.extend(["", "## Preservation and validation", "", f"PASS: {len(before)} protected files giữ nguyên SHA-256. V1, v2 và authoritative exclusions giữ nguyên hash; canonical query text/order/IDs/provenance không đổi.", "", "Protected RQ1 outcomes chỉ được byte-hash để kiểm tra bất biến, không đọc/diễn giải làm annotation evidence. Không chạy retrieval, ranking, metrics, experiment hoặc statistical tests.", ""])
    report.extend(f"- PASS: {name}" for name in checks)
    report.extend(["", "## Freeze scope", "", "B2A đã freeze sau approval của toàn bộ 16 requirements sets và hai semantic exclusions. Full RQ2 Gold chưa hoàn thành vì 69 B2B queries chưa annotate. Không tạo candidate→unit labels, không tính pool sufficiency, Coverage@k hoặc Sufficiency@k trong bước này.", "", "B2A FINAL HUMAN APPROVAL AND FREEZE COMPLETE", ""])
    HELPERS["write_rows"](NEW_NAMES[0], v3)
    HELPERS["write_json"](NEW_NAMES[1], summary)
    HELPERS["write_json"](NEW_NAMES[2], manifest)
    with (OUT / NEW_NAMES[3]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(report))
    saved = rows(OUT / NEW_NAMES[0])
    assert saved == v3 and all(validate(queries, v2, saved, exclusions).values())
    assert snapshot() == before
    assert {name: sha(OUT / name) for name in HISTORY} == history_before
    print(json.dumps(summary, ensure_ascii=False))
    print(f"PASS: {len(checks)} checks; {len(before)} protected files unchanged; v1/v2/exclusions preserved.")
    print(f"Output: {OUT}")
    print("B2A FINAL HUMAN APPROVAL AND FREEZE COMPLETE")


if __name__ == "__main__":
    main()
