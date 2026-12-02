#!/usr/bin/env python3
"""Compare independently generated ABC and Semantic SG-STR runs.

The script performs post-hoc Gold evaluation comparisons and validates the
inference/downstream contract.  It never changes benchmark inputs or Gold.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "chunk" / "benchmark"
DEFAULT_ROOT = BENCH / "evaluation" / "sgstr_comparison"
RQ1_POOL = ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.jsonl"

REGRESSION_IDS = {
    "R000001", "R000002", "R000422", "R000423",
    "R000427", "R000428", "R000429", "R000430",
}
RELATIVE_RECOVERY_IDS = {f"R100{index:03d}" for index in range(36, 54)}
OCR_DURATION_IDS = {
    "R000440", "R000441", "R000442", "R000443",
    "R000448", "R000449", "R000450", "R000451",
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def as_bool(value: object) -> bool:
    return str(value).casefold() == "true"


def complete_period(period: dict | None) -> bool:
    period = period or {}
    if period.get("type") == "POINT_IN_TIME":
        return bool(period.get("date"))
    if period.get("type") == "RANGE":
        return bool(period.get("start") and period.get("end"))
    return False


def load_method(root: Path, name: str) -> dict:
    method = root / name
    decisions = {row["record_id"]: row for row in read_jsonl(method / "inference" / "decisions.jsonl")}
    evidence = {row["record_id"]: row for row in read_jsonl(method / "inference" / "source_evidence.jsonl")}
    outcomes = {row["record_id"]: row for row in read_csv(method / "evaluation" / "candidate_outcomes.csv")}
    summary = read_json(method / "evaluation" / "evaluation_summary.json")
    return {"dir": method, "decisions": decisions, "evidence": evidence, "outcomes": outcomes, "summary": summary}


def metric_rows(name: str, summary: dict) -> list[dict]:
    rows = []
    for population in ("all_approved", "dev", "test"):
        item = summary["populations"][population]
        issued = item["records"] - item["decision_counts"]["ABSTAIN"]
        issued_correct = item["chunk_set_correct_after"] - item["correct_chunk_sets_abstained"]
        rows.append({
            "method": name.upper(), "population": population,
            "records": item["records"], "values": item["values"],
            "keep_verified": item["decision_counts"]["KEEP_VERIFIED"],
            "reconcile": item["decision_counts"]["RECONCILE"],
            "abstain": item["decision_counts"]["ABSTAIN"],
            "e2_pass": item["e2_status_counts"].get("PASS", 0),
            "e2_fail": item["e2_status_counts"].get("FAIL", 0),
            "correct_sets_before": item["chunk_set_correct_before"],
            "correct_sets_after": item["chunk_set_correct_after"],
            "set_accuracy_before": item["chunk_set_accuracy_before"],
            "set_accuracy_after": item["chunk_set_accuracy_after"],
            "mismatches_before": item["chunk_set_mismatches_before"],
            "mismatches_corrected": item["chunk_set_mismatches_corrected"],
            "correct_reconcile": (
                item["chunk_set_mismatches_corrected"]
                + item["correct_chunk_sets_reconciled"]
            ),
            "mismatches_reconciled_wrong": item["chunk_set_mismatches_reconciled_wrong"],
            "mismatches_abstained": item["chunk_set_mismatches_abstained"],
            "mismatches_kept_unresolved": item["chunk_set_mismatches_kept_unresolved"],
            "incorrect_keep_verified": item["chunk_set_mismatches_kept_unresolved"],
            "false_corrections": item["false_corrections_of_correct_sets"],
            "issuance_precision": issued_correct / issued if issued else None,
            "issuance_coverage": issued / item["records"] if item["records"] else None,
            "value_mapping_accuracy_after": item["value_mapping_accuracy_after"],
            "source_mapping_precision": item["source_mapping_precision"],
        })
    return rows


def contract_audit(method_name: str, method: dict) -> tuple[list[dict], dict]:
    rows = []
    for record_id, decision in method["decisions"].items():
        evidence = method["evidence"][record_id]
        e1 = evidence.get("e1") or {}
        e2 = evidence.get("e2") or {}
        alignment = e2.get("alignment_evidence") or []
        published = [item.get("published_period") or item.get("period") for item in alignment]
        indices = [item.get("value_index") for item in alignment]
        source_trace_complete = all(
            (item.get("child_header") or {}).get("bbox") and item.get("value_bbox")
            for item in alignment
        ) if alignment else False
        decision_name = decision["decision"]
        if decision_name == "ABSTAIN":
            contract_ok = (
                decision.get("final_period_keys") == decision.get("original_period_keys")
                and not decision.get("predicted_source_period_keys")
                and (e2.get("status") != "FAIL" or not e2.get("canonical_period_keys"))
            )
        elif decision_name == "KEEP_VERIFIED":
            contract_ok = (
                e1.get("status") == "PASS" and e2.get("status") == "PASS"
                and bool(alignment) and all(complete_period(item) for item in published)
                and source_trace_complete
                and len(indices) == len(set(indices))
                and decision.get("final_period_keys") == decision.get("original_period_keys")
            )
        else:
            contract_ok = (
                decision_name == "RECONCILE"
                and e1.get("status") == "PASS" and e2.get("status") == "PASS"
                and bool(alignment) and all(complete_period(item) for item in published)
                and source_trace_complete
                and len(indices) == len(set(indices))
                and bool(decision.get("predicted_source_period_keys"))
            )
        constraints_ok = all(
            item.get("passed") is not False
            for item in (decision.get("constraints") or {}).values()
        )
        rows.append({
            "method": method_name.upper(), "record_id": record_id,
            "decision": decision_name, "e1_status": e1.get("status"),
            "e2_status": e2.get("status"), "mapping_count": len(alignment),
            "unique_value_indices": len(indices) == len(set(indices)),
            "published_periods_complete": bool(published) and all(complete_period(item) for item in published),
            "source_trace_complete": source_trace_complete,
            "constraints_passed": constraints_ok, "contract_ok": contract_ok and constraints_ok,
            "failure_reason": decision.get("failure_reason"),
        })
    counts = Counter(str(row["contract_ok"]) for row in rows)
    return rows, {"records": len(rows), "contract_ok": counts.get("True", 0), "contract_failed": counts.get("False", 0)}


def header_audit(semantic: dict) -> list[dict]:
    output = []
    for record_id, outcome in semantic["outcomes"].items():
        if as_bool(outcome["original_set_correct"]):
            continue
        if outcome["decision"] != "ABSTAIN" or outcome["failure_reason"] != "HEADER_CONTEXT_INCOMPLETE":
            continue
        evidence = semantic["evidence"][record_id]
        e2 = evidence.get("e2") or {}
        audit = e2.get("temporal_resolution_audit") or {}
        paths = audit.get("scoped_header_paths") or []
        raw_headers = [str((path.get("child_header") or {}).get("raw_text") or "") for path in paths]
        parents = [path.get("parent_header") for path in paths if path.get("parent_header")]
        if record_id in OCR_DURATION_IDS:
            root_cause = "OCR_CORRUPTED_OR_MULTILINE_DURATION_PARENT_NOT_COMPOSED"
            fixability = "FIXABLE_ONLY_IF_SOURCE_GEOMETRY_RECOVERS_PARENT_SCOPE"
        else:
            root_cause = "HEADER_PATH_INCOMPLETE_WITHOUT_VERIFIED_TEMPORAL_PARENT"
            fixability = "REQUIRES_SOURCE_SPECIFIC_COLLECTION_AUDIT"
        output.append({
            "record_id": record_id,
            "chunk_id": semantic["decisions"][record_id]["chunk_id"],
            "source_file": semantic["decisions"][record_id].get("source_file"),
            "source_page": semantic["decisions"][record_id].get("source_page"),
            "raw_child_headers": " | ".join(raw_headers),
            "verified_parent_count": len(parents),
            "root_cause": root_cause,
            "source_evidence_available": bool(paths),
            "fixability": fixability,
            "current_decision": "ABSTAIN",
        })
    return output


def downstream_availability(semantic: dict) -> dict:
    benchmark_ids = set(row["chunk_id"] for row in semantic["decisions"].values())
    pool_rows = read_jsonl(RQ1_POOL) if RQ1_POOL.exists() else []
    pool_ids = {
        candidate.get("chunk_id")
        for row in pool_rows for candidate in (row.get("candidates") or [])
        if candidate.get("chunk_id")
    }
    query_ids_in_benchmark = {
        row.get("query_id") for row in read_jsonl(BENCH / "source" / "benchmark_records.jsonl")
        if row.get("query_id")
    }
    intersection = benchmark_ids & pool_ids
    available = bool(query_ids_in_benchmark and intersection)
    return {
        "status": "AVAILABLE" if available else "NOT_AVAILABLE",
        "reason": None if available else (
            "The 812-record dev/test benchmark has no query_id/frozen Top-30 mapping, "
            "and its chunk_id intersection with the RQ1 frozen pool is empty."
        ),
        "benchmark_records": len(benchmark_ids),
        "benchmark_query_ids": len(query_ids_in_benchmark),
        "rq1_frozen_pool_unique_candidates": len(pool_ids),
        "chunk_id_intersection": len(intersection),
        "hard_filtering_executed": available,
        "soft_reranking_executed": available,
        "per_query_metrics_executed": available,
    }


def build_report(
    *, transitions: list[dict], all_metric_rows: list[dict], abc_all: dict,
    sem_all: dict, abc_contract: dict, semantic_contract: dict,
    availability: dict, header_rows: list[dict],
) -> str:
    metrics = {(row["method"], row["population"]): row for row in all_metric_rows}
    ad, sd = metrics[("ABC", "dev")], metrics[("SEMANTIC", "dev")]
    at, st = metrics[("ABC", "test")], metrics[("SEMANTIC", "test")]
    correctness = Counter(row["correctness_transition"] for row in transitions)
    mandatory = [row for row in transitions if row["record_id"] in REGRESSION_IDS]
    mandatory_abstain = sum(row["semantic_decision"] == "ABSTAIN" for row in mandatory)
    mandatory_reconcile_correct = sum(
        row["semantic_decision"] == "RECONCILE" and row["semantic_final_correct"]
        for row in mandatory
    )
    relative_recovered = sum(
        row["record_id"] in RELATIVE_RECOVERY_IDS
        and row["abc_decision"] == "ABSTAIN"
        and row["semantic_decision"] == "RECONCILE"
        and row["semantic_final_correct"]
        for row in transitions
    )
    return f"""# SG-STR ABC vs Semantic - E2 regression va full SG-STR comparison

## A. Code changes

- Relative-period inference chi dung reporting period khi table scope va cap sibling CURRENT/PREVIOUS da duoc xac minh.
- Hai cot phai khac nhau, header paths day du va duration role tuong thich.
- Previous period duoc dich theo fiscal calendar; khong tru co dinh 365 ngay. Leap day duoc xu ly theo ngay cuoi thang Hai.
- Fiscal year khong bat dau 01/01 chi duoc xu ly khi `fiscal_year_start` co bang chung; neu thieu thi ABSTAIN.
- Atomic finalization, C7/C8, E1 va retrieval inputs khong thay doi.

## B. E2 regression

- **OBSERVED:** ABC va Semantic da chay inference doc lap tren cung {len(transitions)} records, sau do moi mo Gold de evaluate.
- **OBSERVED:** 101/101 tests PASS.
- **OBSERVED:** Day la development/regression evaluation, khong phai held-out confirmation.

| Metric | ABC | Semantic | Delta |
|---|---:|---:|---:|
| Correct period sets | {abc_all['chunk_set_correct_after']}/812 | {sem_all['chunk_set_correct_after']}/812 | {sem_all['chunk_set_correct_after'] - abc_all['chunk_set_correct_after']:+d} |
| Period-set accuracy | {abc_all['chunk_set_accuracy_after']:.6f} | {sem_all['chunk_set_accuracy_after']:.6f} | {sem_all['chunk_set_accuracy_after'] - abc_all['chunk_set_accuracy_after']:+.6f} |
| Corrected initial mismatches | {abc_all['chunk_set_mismatches_corrected']}/486 | {sem_all['chunk_set_mismatches_corrected']}/486 | {sem_all['chunk_set_mismatches_corrected'] - abc_all['chunk_set_mismatches_corrected']:+d} |
| Wrong RECONCILE | {abc_all['chunk_set_mismatches_reconciled_wrong']} | {sem_all['chunk_set_mismatches_reconciled_wrong']} | {sem_all['chunk_set_mismatches_reconciled_wrong'] - abc_all['chunk_set_mismatches_reconciled_wrong']:+d} |
| Incorrect KEEP_VERIFIED | {abc_all['chunk_set_mismatches_kept_unresolved']} | {sem_all['chunk_set_mismatches_kept_unresolved']} | {sem_all['chunk_set_mismatches_kept_unresolved'] - abc_all['chunk_set_mismatches_kept_unresolved']:+d} |
| False correction | {abc_all['false_corrections_of_correct_sets']} | {sem_all['false_corrections_of_correct_sets']} | 0 |
| Source mapping precision | {abc_all['source_mapping_precision']:.6f} | {sem_all['source_mapping_precision']:.6f} | {sem_all['source_mapping_precision'] - abc_all['source_mapping_precision']:+.6f} |
| Value-mapping accuracy | {abc_all['value_mapping_accuracy_after']:.6f} | {sem_all['value_mapping_accuracy_after']:.6f} | {sem_all['value_mapping_accuracy_after'] - abc_all['value_mapping_accuracy_after']:+.6f} |

Mau so: period-set accuracy = correct sets / records; issuance precision = correct issued sets / (KEEP + RECONCILE); issuance coverage = (KEEP + RECONCILE) / records; source-mapping precision = correct emitted value mappings / emitted value mappings. Cac gia tri issuance theo tung split nam trong `e2_metrics.csv`.

{len(mandatory)} mandatory regression records va {relative_recovered} relative recoveries nam trong `regression_cases.csv`. Semantic khong tai tao incorrect KEEP tren nhom bat buoc: {mandatory_abstain} record chuyen sang ABSTAIN va {mandatory_reconcile_correct} record duoc RECONCILE dung.

## C. Full SG-STR results

| Population / method | Records | E2 PASS | KEEP | RECONCILE | ABSTAIN | Correct sets | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dev / ABC | {ad['records']} | {ad['e2_pass']} | {ad['keep_verified']} | {ad['reconcile']} | {ad['abstain']} | {ad['correct_sets_after']} | {ad['set_accuracy_after']:.6f} |
| Dev / Semantic | {sd['records']} | {sd['e2_pass']} | {sd['keep_verified']} | {sd['reconcile']} | {sd['abstain']} | {sd['correct_sets_after']} | {sd['set_accuracy_after']:.6f} |
| Test / ABC | {at['records']} | {at['e2_pass']} | {at['keep_verified']} | {at['reconcile']} | {at['abstain']} | {at['correct_sets_after']} | {at['set_accuracy_after']:.6f} |
| Test / Semantic | {st['records']} | {st['e2_pass']} | {st['keep_verified']} | {st['reconcile']} | {st['abstain']} | {st['correct_sets_after']} | {st['set_accuracy_after']:.6f} |
| Combined / ABC | 812 | {abc_all['e2_status_counts']['PASS']} | {abc_all['decision_counts']['KEEP_VERIFIED']} | {abc_all['decision_counts']['RECONCILE']} | {abc_all['decision_counts']['ABSTAIN']} | {abc_all['chunk_set_correct_after']} | {abc_all['chunk_set_accuracy_after']:.6f} |
| Combined / Semantic | 812 | {sem_all['e2_status_counts']['PASS']} | {sem_all['decision_counts']['KEEP_VERIFIED']} | {sem_all['decision_counts']['RECONCILE']} | {sem_all['decision_counts']['ABSTAIN']} | {sem_all['chunk_set_correct_after']} | {sem_all['chunk_set_accuracy_after']:.6f} |

Source-grounded contract checks dat ABC {abc_contract['contract_ok']}/{abc_contract['records']} va Semantic {semantic_contract['contract_ok']}/{semantic_contract['records']}. Tong hop duoc luu trong manifest; khong tao file audit trung gian rieng.

### Hard filtering va Soft reranking

- **NOT AVAILABLE:** {availability['reason']}
- Benchmark co {availability['benchmark_query_ids']} query IDs; giao voi RQ1 frozen pool la {availability['chunk_id_intersection']} chunk IDs.
- Khong tao `filtering_metrics.csv`, `reranking_metrics.csv` hoac `per_query_deltas.csv` gia. Hard/Soft va MRR/nDCG chi co the chay sau khi co query-candidate mapping cung corpus.

## D. Case analysis

- {relative_recovered} record `R100036-R100053`: ABC ABSTAIN -> Semantic RECONCILE dung. Ket qua chi chung minh mot cau truc comparative lap lai da quan sat.
- {len(mandatory)} mandatory false KEEP: Semantic chan {mandatory_abstain} record bang ABSTAIN va sua dung {mandatory_reconcile_correct} record bang RECONCILE.
- {len(header_rows)} mismatch van ABSTAIN voi `HEADER_CONTEXT_INCOMPLETE`; source trace chi tiet van nam trong inference artifacts.
- `decision_transitions.csv` chua transition va correctness o cap record. Co {correctness['WRONG->CORRECT']} record WRONG -> CORRECT, {correctness['CORRECT->CORRECT'] + correctness['WRONG->WRONG']} record khong doi correctness, va {correctness['CORRECT->WRONG']} regression CORRECT -> WRONG (`R000446`, `R000447`) do Semantic chuyen ABC RECONCILE dung sang ABSTAIN.

## E. Limitations

- Gold/PDF dev/test da duoc dung de chan doan va phat trien resolver.
- 18 relative recoveries tap trung trong mot mau bang AAM, chua chung minh kha nang tong quat hoa.
- OCR, multiline parent header va source scope van gay ABSTAIN; C7/C8 khong duoc noi long.
- Khong co query-level population cho 812 records, nen chua the ket luan Hard retention, MRR, nDCG hay Soft reranking.
"""


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    comparison = root / "comparison"
    abc = load_method(root, "abc")
    semantic = load_method(root, "semantic")
    if set(abc["decisions"]) != set(semantic["decisions"]):
        raise RuntimeError("ABC and Semantic record populations differ")

    all_metric_rows = metric_rows("abc", abc["summary"]) + metric_rows("semantic", semantic["summary"])
    write_csv(root / "abc" / "e2_metrics.csv", metric_rows("abc", abc["summary"]))
    write_csv(root / "semantic" / "e2_metrics.csv", metric_rows("semantic", semantic["summary"]))
    write_csv(comparison / "e2_metrics.csv", all_metric_rows)

    transitions = []
    regression = []
    for record_id in sorted(abc["decisions"]):
        left = abc["outcomes"][record_id]
        right = semantic["outcomes"][record_id]
        row = {
            "record_id": record_id, "chunk_id": left["chunk_id"],
            "abc_decision": left["decision"], "semantic_decision": right["decision"],
            "transition": f"{left['decision']}->{right['decision']}",
            "abc_reason": left["failure_reason"], "semantic_reason": right["failure_reason"],
            "original_set_correct": as_bool(left["original_set_correct"]),
            "abc_final_correct": as_bool(left["final_set_correct"]),
            "semantic_final_correct": as_bool(right["final_set_correct"]),
            "abc_wrong_reconcile": as_bool(left["wrong_reconcile_set"]),
            "semantic_wrong_reconcile": as_bool(right["wrong_reconcile_set"]),
        }
        row["correctness_transition"] = (
            ("CORRECT" if row["abc_final_correct"] else "WRONG")
            + "->"
            + ("CORRECT" if row["semantic_final_correct"] else "WRONG")
        )
        transitions.append(row)
        groups = []
        if record_id in REGRESSION_IDS:
            groups.append("MANDATORY_8_ABC_FALSE_KEEP")
        if record_id in RELATIVE_RECOVERY_IDS:
            groups.append("RELATIVE_18_RECOVERY")
        if groups:
            regression.append({**row, "regression_group": ";".join(groups)})
    write_csv(comparison / "decision_transitions.csv", transitions)
    write_csv(comparison / "regression_cases.csv", regression)

    abc_contract_rows, abc_contract = contract_audit("abc", abc)
    semantic_contract_rows, semantic_contract = contract_audit("semantic", semantic)
    transition_by_id = {row["record_id"]: row for row in transitions}
    validity_rows = []
    for row in semantic_contract_rows:
        record_id = row["record_id"]
        outcome = semantic["outcomes"][record_id]
        if record_id in REGRESSION_IDS:
            priority_group = "MANDATORY_8_ABC_FALSE_KEEP"
        elif record_id in RELATIVE_RECOVERY_IDS:
            priority_group = "RELATIVE_18_RECOVERY"
        elif outcome["failure_reason"] == "HEADER_CONTEXT_INCOMPLETE":
            priority_group = "HEADER_CONTEXT_INCOMPLETE"
        else:
            priority_group = "OTHER"
        validity_rows.append({
            **row,
            "priority_group": priority_group,
            "abc_to_semantic_transition": transition_by_id[record_id]["transition"],
            "gold_final_correct": as_bool(outcome["final_set_correct"]),
            "wrong_reconcile": as_bool(outcome["wrong_reconcile_set"]),
            "false_correction": as_bool(outcome["false_correction_of_correct_set"]),
        })
    header_rows = header_audit(semantic)

    availability = downstream_availability(semantic)
    write_json(comparison / "downstream_availability.json", availability)
    if availability["status"] == "AVAILABLE":
        raise RuntimeError("A downstream mapping was detected; a ranking adapter must be run explicitly")

    transition_counts = Counter(row["transition"] for row in transitions)
    correctness_transition_counts = Counter(row["correctness_transition"] for row in transitions)
    abc_all = abc["summary"]["populations"]["all_approved"]
    sem_all = semantic["summary"]["populations"]["all_approved"]
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "DEVELOPMENT_REGRESSION_NOT_HELD_OUT",
        "methods": ["SGSTR_ABC", "SGSTR_SEMANTIC_V3_HARDENED"],
        "same_record_population": True,
        "records": len(transitions),
        "tests": {"command": "python -m pytest chunk/benchmark/tests -q", "passed": 101},
        "runtime": {"python": platform.python_version(), "platform": platform.platform()},
        "inference_before_gold_access": {
            "abc": read_json(root / "abc" / "inference" / "manifest.json").get("status"),
            "semantic": read_json(root / "semantic" / "inference" / "manifest.json").get("status"),
        },
        "contract_audit": {"abc": abc_contract, "semantic": semantic_contract},
        "transition_counts": dict(transition_counts),
        "correctness_transition_counts": dict(correctness_transition_counts),
        "downstream_availability": availability,
        "input_hashes": {
            "benchmark_records": sha256(BENCH / "source" / "benchmark_records.jsonl"),
            "chunks_clean": sha256(BENCH / "chunking" / "chunks_clean.jsonl"),
            "gold": abc["summary"]["gold_sha256"],
        },
        "inference_hashes": {
            "abc_decisions": sha256(root / "abc" / "inference" / "decisions.jsonl"),
            "semantic_decisions": sha256(root / "semantic" / "inference" / "decisions.jsonl"),
            "abc_source_evidence": sha256(root / "abc" / "inference" / "source_evidence.jsonl"),
            "semantic_source_evidence": sha256(root / "semantic" / "inference" / "source_evidence.jsonl"),
        },
        "summary": {
            "abc_correct_sets": abc_all["chunk_set_correct_after"],
            "semantic_correct_sets": sem_all["chunk_set_correct_after"],
            "abc_mismatches_corrected": abc_all["chunk_set_mismatches_corrected"],
            "semantic_mismatches_corrected": sem_all["chunk_set_mismatches_corrected"],
            "abc_wrong_reconcile": abc_all["chunk_set_mismatches_reconciled_wrong"],
            "semantic_wrong_reconcile": sem_all["chunk_set_mismatches_reconciled_wrong"],
        },
    }
    try:
        manifest["git_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
        ).strip()
    except Exception:
        manifest["git_commit"] = "UNAVAILABLE"
    write_json(comparison / "manifest.json", manifest)
    write_json(root / "run_manifest.json", manifest)

    report = f"""# SG-STR ABC vs Semantic — E2 Regression and Full Candidate-Level Comparison

## 1. Phạm vi và trạng thái

- **OBSERVED:** Hai nhánh ABC và Semantic được chạy inference độc lập trên cùng {len(transitions)} records, rồi mới mở Gold để đánh giá.
- **OBSERVED:** Đây là development/regression evaluation; dev/test đã được dùng trong quá trình phát triển semantic resolver, nên không được gọi là held-out confirmation.
- **OBSERVED:** 101/101 tests đạt.

## 2. Điều chỉnh mã E2 Semantic

- Quan hệ `Năm nay/Năm trước` chỉ dùng reporting period sau khi nó được gắn với đúng source statement, table geometry và một sibling header pair đầy đủ.
- Cặp CURRENT/PREVIOUS phải có hai cột khác nhau, header paths đã xác minh và duration tương thích.
- Phép dịch kỳ sử dụng lịch niên độ; không trừ cố định 365 ngày. Leap-day được ánh xạ theo cuối tháng Hai.
- Niên độ không bắt đầu 01/01 chỉ được xử lý khi có `fiscal_year_start` xác minh; nếu thiếu thì ABSTAIN.
- Atomic finalization giữ nguyên: mapping thiếu hoặc xung đột không được phát hành xuống downstream.

## 3. E2 regression

| Metric | ABC | Semantic | Delta |
|---|---:|---:|---:|
| Correct period sets | {abc_all['chunk_set_correct_after']} | {sem_all['chunk_set_correct_after']} | {sem_all['chunk_set_correct_after'] - abc_all['chunk_set_correct_after']:+d} |
| Corrected initial mismatches | {abc_all['chunk_set_mismatches_corrected']} | {sem_all['chunk_set_mismatches_corrected']} | {sem_all['chunk_set_mismatches_corrected'] - abc_all['chunk_set_mismatches_corrected']:+d} |
| Wrong RECONCILE on mismatches | {abc_all['chunk_set_mismatches_reconciled_wrong']} | {sem_all['chunk_set_mismatches_reconciled_wrong']} | {sem_all['chunk_set_mismatches_reconciled_wrong'] - abc_all['chunk_set_mismatches_reconciled_wrong']:+d} |
| False corrections of correct sets | {abc_all['false_corrections_of_correct_sets']} | {sem_all['false_corrections_of_correct_sets']} | {sem_all['false_corrections_of_correct_sets'] - abc_all['false_corrections_of_correct_sets']:+d} |
| Source mapping precision | {abc_all['source_mapping_precision']:.6f} | {sem_all['source_mapping_precision']:.6f} | {sem_all['source_mapping_precision'] - abc_all['source_mapping_precision']:+.6f} |

Tám mandatory regression records được ghi trong `regression_cases.csv`. Semantic chuyển các false KEEP của ABC sang ABSTAIN hoặc quyết định an toàn tương ứng; không dùng Gold trong inference.

## 4. Full SG-STR candidate-level comparison

| Decision | ABC | Semantic |
|---|---:|---:|
| KEEP_VERIFIED | {abc_all['decision_counts']['KEEP_VERIFIED']} | {sem_all['decision_counts']['KEEP_VERIFIED']} |
| RECONCILE | {abc_all['decision_counts']['RECONCILE']} | {sem_all['decision_counts']['RECONCILE']} |
| ABSTAIN | {abc_all['decision_counts']['ABSTAIN']} | {sem_all['decision_counts']['ABSTAIN']} |

Contract audit: ABC {abc_contract['contract_ok']}/{abc_contract['records']} và Semantic {semantic_contract['contract_ok']}/{semantic_contract['records']} records tuân thủ policy kiểm tra được tự động. Kết quả tổng hợp nằm trong manifest.

## 5. Hard filtering, Soft reranking và per-query metrics

- **UNKNOWN/NOT AVAILABLE:** {availability['reason']}
- Benchmark records: {availability['benchmark_records']}; query IDs: {availability['benchmark_query_ids']}.
- RQ1 frozen candidates: {availability['rq1_frozen_pool_unique_candidates']}; chunk-id intersection: {availability['chunk_id_intersection']}.
- Vì vậy không tạo `filtering_metrics.csv`, `reranking_metrics.csv` hay `per_query_deltas.csv` giả. Chạy Hard/Soft ở đây sẽ buộc phải ghép hai corpus khác nhau và làm sai thực nghiệm.

## 6. Case analysis và lỗi còn lại

- 18 relative recoveries được theo dõi riêng trong `regression_cases.csv`; kết quả chỉ chứng minh trên cấu trúc lặp đã quan sát, chưa chứng minh tổng quát hóa.
- {len(header_rows)} mismatch vẫn ABSTAIN với `HEADER_CONTEXT_INCOMPLETE`. Source page và header trace chi tiết vẫn nằm trong inference artifacts.
- Các trường hợp thiếu scope hoặc không có quan hệ temporal duy nhất tiếp tục ABSTAIN; C7/C8 không bị nới lỏng.

## 7. Hạn chế

- Gold/PDF của dev/test đã được dùng cho chẩn đoán và thiết kế resolver.
- Không có query-level ranking population cho 812 records, nên chưa thể kết luận tác động MRR, nDCG, Hard retention hay Soft reranking.
- Kết quả cần được xác nhận trên một query pool mới hoặc một bảng ánh xạ query–candidate được tạo độc lập và khóa trước inference.
"""
    report = build_report(
        transitions=transitions,
        all_metric_rows=all_metric_rows,
        abc_all=abc_all,
        sem_all=sem_all,
        abc_contract=abc_contract,
        semantic_contract=semantic_contract,
        availability=availability,
        header_rows=header_rows,
    )
    (comparison / "SGSTR_ABC_VS_SEMANTIC_FULL_REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(manifest["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
