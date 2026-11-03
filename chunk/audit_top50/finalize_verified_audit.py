from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "chunk" / "audit_top50"
TOP100_PATH = OUT / "bm25_top100_audit.jsonl"
UNIT_SUPPORT_PATH = ROOT / "data" / "gold" / "rq2" / "support_annotation" / "unit_support_draft.jsonl"
REQUIREMENTS_PATH = ROOT / "data" / "gold" / "rq2" / "query_requirements.jsonl"
POOL_PATH = ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.jsonl"
LOCK_PATH = ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.lock.json"


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


POOL_INSUFFICIENT = [
    "Q002", "Q003", "Q004", "Q006", "Q007", "Q008", "Q010", "Q011",
    "Q012", "Q021", "Q027", "Q028", "Q029", "Q030", "Q032", "Q035",
    "Q036", "Q037", "Q038", "Q043", "Q044", "Q045", "Q046", "Q048",
    "Q054", "Q065", "Q066", "Q067", "Q070", "Q072", "Q075", "Q076",
    "Q077", "Q078", "Q081", "Q082", "Q083", "Q084", "Q086", "Q087",
]


# These are audit-only support sets. They do not modify the frozen Gold files.
# A set is admitted only when the retrieved representation itself contains the
# required fact(s), period/heading context, and unit where the requirement needs it.
VERIFIED_ADDITIONS = {
    ("Q002", "U1"): {
        "threshold": 88,
        "chunks": [
            "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0007_table_005",
            "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0007_text_001",
            "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0007_text_002",
        ],
        "basis": "The table row supplies the value; ranks 51 and 88 supply the report header, VND unit, Q1/2026 column hierarchy, and the complete target row context.",
    },
    **{
        ("Q004", unit): {
            "threshold": 44,
            "chunks": [
                "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0017_text_002",
                "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0017_text_003",
            ],
            "basis": "The two consecutive policy chunks introduce revenue recognition and explicitly enumerate conditions (a)-(e).",
        }
        for unit in ("U1", "U2", "U3", "U4", "U5")
    },
    ("Q006", "U1"): {
        "threshold": 70,
        "chunks": [
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0010_text_001",
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0010_text_003",
        ],
        "basis": "Rank 9 supplies the H1/2025 cash-flow header and VND unit; rank 70 supplies code 20 and its two values.",
    },
    ("Q021", "U1"): {
        "threshold": 47,
        "chunks": [
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0063_table_010",
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0063_text_002",
        ],
        "basis": "Rank 47 restores the selling-expense heading, H1 columns, VND unit, and transportation-cost row represented by the rank-12 table row.",
    },
    ("Q030", "U2"): {
        "threshold": 32,
        "chunks": [
            "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0010_text_001",
            "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0010_text_002",
        ],
        "basis": "The pair supplies the Q1/2026 comparative cash-flow header and the intact 31/03/2025 closing balance. U1 is not credited because the 2026 OCR value has missing digits.",
    },
    ("Q036", "U1"): {
        "threshold": 76,
        "chunks": [
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0008_table_010",
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0008_text_002",
        ],
        "basis": "The rank-3 row contains code 25 and four values; rank 76 restores the same-table Q2 parent header and column order.",
    },
    ("Q038", "U1"): {
        "threshold": 46,
        "chunks": [
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0011_text_001",
            "FPT_Baocaotaichinh_Q2_2025_Hopnhat_p0011_text_002",
        ],
        "basis": "The consecutive chunks contain the H1/2025 cash-flow header, VND unit, and code-40 net financing cash flow; the separator error does not change the digit sequence.",
    },
    ("Q046", "U1"): {
        "threshold": 83,
        "chunks": [
            "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0008_text_001",
            "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0008_text_003",
        ],
        "basis": "Rank 44 supplies the separate H1/2026 cash-flow header and VND unit; rank 83 supplies code 20 and its value. U2 remains beyond Top-100.",
    },
    ("Q067", "U2"): {
        "threshold": 50,
        "chunks": ["VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0009_text_001"],
        "basis": "Rank 50 directly contains the VNM separate balance-sheet header, both dates, VND unit, and current-liability total.",
    },
    ("Q067", "U1"): {
        "threshold": 91,
        "chunks": ["VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0007_text_001"],
        "basis": "Rank 91 directly contains the VNM separate balance-sheet header, both dates, VND unit, and current-asset total.",
    },
    ("Q070", "U5"): {
        "threshold": 49,
        "chunks": [
            "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_001",
            "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_002",
        ],
        "basis": "The continuation explicitly defines net realizable value as selling price less completion and selling costs.",
    },
    ("Q070", "U6"): {
        "threshold": 49,
        "chunks": [
            "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_001",
            "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_002",
        ],
        "basis": "The continuation explicitly states the perpetual inventory method.",
    },
    ("Q082", "U5"): {
        "threshold": 74,
        "chunks": [
            "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0006_text_001",
            "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0006_text_002",
        ],
        "basis": "The two conclusion chunks jointly contain the complete review conclusion and its Vietnamese accounting/legal basis.",
    },
    ("Q084", "U4"): {
        "threshold": 49,
        "chunks": [
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_003",
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_004",
        ],
        "basis": "The consecutive inventory-policy chunks provide the full cost composition and normal-capacity qualification.",
    },
    ("Q084", "U5"): {
        "threshold": 49,
        "chunks": [
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_003",
            "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_004",
        ],
        "basis": "The continuation explicitly provides the net-realizable-value formula.",
    },
}


FAILURE_CLASS = {
    "Q003": "TARGET_CONTINUATION_BEYOND_TOP100",
    "Q007": "TARGET_CONTINUATION_BEYOND_TOP100",
    "Q008": "TARGET_CONTINUATION_BEYOND_TOP100",
    "Q010": "PARENT_HEADER_AND_FULL_TABLE_TEXT_BEYOND_TOP100",
    "Q011": "PARENT_HEADER_AND_FULL_TABLE_TEXT_BEYOND_TOP100",
    "Q012": "PARENT_HEADER_AND_FULL_TABLE_TEXT_BEYOND_TOP100",
    "Q027": "PARENT_HEADER_AND_FULL_TABLE_TEXT_BEYOND_TOP100",
    "Q028": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q029": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q030": "OCR_VALUE_DIGITS_MISSING_FOR_ONE_REQUIRED_UNIT",
    "Q032": "PARTIAL_ROW_WITHOUT_VERIFIED_COMPLETING_CONTEXT",
    "Q035": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q037": "PARENT_HEADER_AND_FULL_TABLE_TEXT_BEYOND_TOP100",
    "Q043": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q044": "TARGET_ROW_AND_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q045": "TARGET_ROW_PRESENT_BUT_PARENT_HEADER_BEYOND_TOP100",
    "Q046": "SECOND_REQUIRED_UNIT_CONTINUATION_BEYOND_TOP100",
    "Q048": "TARGET_CONTINUATION_BEYOND_TOP100",
    "Q054": "TARGET_VALUE_CONTINUATIONS_BEYOND_TOP100",
    "Q065": "VALUE_COLUMNS_NOT_RETRIEVED; ONLY_LABELS_HEADERS_OR_ROUNDED_SECONDARY_VALUE",
    "Q066": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q072": "TARGET_SOURCE_CONTINUATIONS_BEYOND_TOP100",
    "Q075": "TARGET_ROW_PRESENT_BUT_COLUMN_HEADERS_BEYOND_TOP100",
    "Q076": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q077": "PARENT_HEADER_BEYOND_TOP100_AND_RAW_NUMERIC_SEPARATOR_ERROR",
    "Q078": "TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q081": "CONCLUSION_CONTINUATION_BEYOND_TOP100",
    "Q083": "MISSING_MIDDLE_CONTINUATION_AND_OCR_CORRUPTION",
    "Q086": "WRONG_SECTION_NEAR_MATCH; TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
    "Q087": "WRONG_SECTION_NEAR_MATCH; TARGET_SOURCE_CHUNKS_BEYOND_TOP100",
}


def main() -> None:
    before = {"pool": sha256(POOL_PATH), "lock": sha256(LOCK_PATH)}
    top100_rows = read_jsonl(TOP100_PATH)
    top100 = {row["query_id"]: row for row in top100_rows}
    requirements = {row["query_id"]: row for row in read_jsonl(REQUIREMENTS_PATH)}
    units = read_jsonl(UNIT_SUPPORT_PATH)
    unit_rows = {(row["query_id"], row["unit_id"]): row for row in units}

    rank_by_query: dict[str, dict[str, int]] = {}
    for query_id, row in top100.items():
        rank_by_query[query_id] = {candidate["chunk_id"]: candidate["rank"] for candidate in row["candidates"]}

    for key, addition in VERIFIED_ADDITIONS.items():
        query_id, _ = key
        observed = max(rank_by_query[query_id][chunk] for chunk in addition["chunks"])
        if observed != addition["threshold"]:
            raise RuntimeError(f"Rank drift for {key}: expected {addition['threshold']}, observed {observed}")

    all_query_ids = sorted(requirements)
    baseline_supported_units = {
        key for key, row in unit_rows.items() if len(row.get("human_support_sets") or []) > 0
    }

    def unit_supported(query_id: str, unit_id: str, k: int) -> bool:
        key = (query_id, unit_id)
        if key in baseline_supported_units:
            return True
        addition = VERIFIED_ADDITIONS.get(key)
        return bool(addition and addition["threshold"] <= k)

    query_sufficient: dict[int, set[str]] = {}
    supported_units: dict[int, set[tuple[str, str]]] = {}
    for k in (30, 50, 100):
        supported_units[k] = set()
        query_sufficient[k] = set()
        for query_id in all_query_ids:
            required = [unit["unit_id"] for unit in requirements[query_id]["required_evidence_units"]]
            for unit_id in required:
                if unit_supported(query_id, unit_id, k):
                    supported_units[k].add((query_id, unit_id))
            if all(unit_supported(query_id, unit_id, k) for unit_id in required):
                query_sufficient[k].add(query_id)

    if len(query_sufficient[30]) != 41:
        raise RuntimeError(f"Expected 41 Top-30-sufficient queries, found {len(query_sufficient[30])}")
    if set(POOL_INSUFFICIENT) != set(all_query_ids) - query_sufficient[30]:
        raise RuntimeError("The 40-query audit population does not equal the Gold-derived Top-30-insufficient population")

    audit_rows = []
    ledger_rows = []
    for query_id in POOL_INSUFFICIENT:
        required = [unit["unit_id"] for unit in requirements[query_id]["required_evidence_units"]]
        new_50 = [unit_id for unit_id in required if (query_id, unit_id) in VERIFIED_ADDITIONS and VERIFIED_ADDITIONS[(query_id, unit_id)]["threshold"] <= 50]
        new_100 = [unit_id for unit_id in required if (query_id, unit_id) in VERIFIED_ADDITIONS and VERIFIED_ADDITIONS[(query_id, unit_id)]["threshold"] <= 100]
        status_50 = query_id in query_sufficient[50]
        status_100 = query_id in query_sufficient[100]
        audit_rows.append({
            "query_id": query_id,
            "top30_pool_sufficient": False,
            "verified_new_units_at_50": new_50,
            "verified_new_units_at_100": new_100,
            "top50_pool_sufficient_verified_only": status_50,
            "top100_pool_sufficient_verified_only": status_100,
            "newly_sufficient_at_50": status_50,
            "newly_sufficient_at_100": status_100 and not status_50,
            "remaining_failure_class": None if status_100 else FAILURE_CLASS.get(query_id, "NO_VERIFIED_COMPLETE_SUPPORT_SET_WITHIN_TOP100"),
            "unreviewed_policy": "Candidates not admitted by a verified support set remain UNREVIEWED and are not counted as negative.",
        })
        for unit_id in new_100:
            addition = VERIFIED_ADDITIONS[(query_id, unit_id)]
            ledger_rows.append({
                "query_id": query_id,
                "unit_id": unit_id,
                "decision": "VERIFIED_SUPPORT_SET",
                "first_complete_k": addition["threshold"],
                "chunk_ids": addition["chunks"],
                "ranks": [rank_by_query[query_id][chunk] for chunk in addition["chunks"]],
                "basis": addition["basis"],
                "gold_mutated": False,
            })

    audit_path = OUT / "verified_pool_sufficiency_audit.jsonl"
    ledger_path = OUT / "verified_support_set_ledger.jsonl"
    with audit_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in audit_rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    with ledger_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in ledger_rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")

    failure_counts = Counter(row["remaining_failure_class"] for row in audit_rows if row["remaining_failure_class"])
    summary = {
        "status": "AUDIT_COMPLETE_GOLD_UNCHANGED",
        "population": {
            "eligible_queries": len(all_query_ids),
            "top30_sufficient_queries": len(query_sufficient[30]),
            "top30_insufficient_queries_audited": len(POOL_INSUFFICIENT),
            "required_units": len(unit_rows),
        },
        "verified_only_results": {
            "top30": {
                "sufficient_queries": len(query_sufficient[30]),
                "query_sufficiency_rate": len(query_sufficient[30]) / len(all_query_ids),
                "supported_units": len(supported_units[30]),
                "unit_support_rate": len(supported_units[30]) / len(unit_rows),
            },
            "top50": {
                "sufficient_queries": len(query_sufficient[50]),
                "query_sufficiency_rate": len(query_sufficient[50]) / len(all_query_ids),
                "newly_sufficient_queries_vs_top30": sorted(query_sufficient[50] - query_sufficient[30]),
                "absolute_gain_vs_top30": (len(query_sufficient[50]) - len(query_sufficient[30])) / len(all_query_ids),
                "supported_units": len(supported_units[50]),
                "new_supported_units_vs_top30": len(supported_units[50] - supported_units[30]),
            },
            "top100": {
                "sufficient_queries": len(query_sufficient[100]),
                "query_sufficiency_rate": len(query_sufficient[100]) / len(all_query_ids),
                "newly_sufficient_queries_vs_top30": sorted(query_sufficient[100] - query_sufficient[30]),
                "newly_sufficient_queries_vs_top50": sorted(query_sufficient[100] - query_sufficient[50]),
                "absolute_gain_vs_top30": (len(query_sufficient[100]) - len(query_sufficient[30])) / len(all_query_ids),
                "supported_units": len(supported_units[100]),
                "new_supported_units_vs_top30": len(supported_units[100] - supported_units[30]),
            },
        },
        "failure_class_counts_after_top100": dict(sorted(failure_counts.items())),
        "interpretation": "Verified-only lower bound. Unreviewed candidates are excluded from both positive and negative counts.",
        "integrity_before": before,
    }

    after = {"pool": sha256(POOL_PATH), "lock": sha256(LOCK_PATH)}
    summary["integrity_after"] = after
    summary["frozen_inputs_unchanged"] = before == after
    if before != after:
        raise RuntimeError("Frozen pool or lock changed during audit finalization")
    summary["artifacts"] = {
        "bm25_top100_audit.jsonl": sha256(TOP100_PATH),
        "verified_pool_sufficiency_audit.jsonl": sha256(audit_path),
        "verified_support_set_ledger.jsonl": sha256(ledger_path),
    }
    summary_path = OUT / "audit_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary["verified_only_results"], ensure_ascii=False, indent=2))
    print(f"Frozen inputs unchanged: {summary['frozen_inputs_unchanged']}")


if __name__ == "__main__":
    main()
