"""Materialize the exhaustive, method-isolated temporal source audit.

Positive records below were checked against the candidate, its required unit,
and the cited PDF page. No method prediction is an input. All remaining
PARTIAL pairs receive an explicit negative temporal-only decision so the audit
does not retain only successful or interesting cases.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
WORKLIST = HERE / "blind_source_worklist.jsonl"
AUDIT_OUT = HERE / "temporal_source_adjudication.jsonl"
MANIFEST_OUT = HERE / "temporal_source_adjudication_manifest.json"


def period_range(label: str, start: str, end: str) -> dict[str, str]:
    return {"type": "RANGE", "label": label, "start": start, "end": end}


Q1_2026 = period_range("2026-Q1", "2026-01-01", "2026-03-31")
Q2_2026 = period_range("2026-Q2", "2026-04-01", "2026-06-30")
H1_2026 = period_range("2026-H1", "2026-01-01", "2026-06-30")
Q2_2025 = period_range("2025-Q2", "2025-04-01", "2025-06-30")
Q2_2024 = period_range("2024-Q2", "2024-04-01", "2024-06-30")
H1_2025 = period_range("2025-H1", "2025-01-01", "2025-06-30")


def table_claim(value_index: int, raw_value: str, source_period: dict[str, str]) -> dict[str, Any]:
    return {
        "selector_type": "CONTEXT_VALUE_INDEX",
        "value_index": value_index,
        "raw_value": raw_value,
        "source_column_ordinal": value_index,
        "source_period": source_period,
    }


# Keys are query/unit/display identifiers from the complete blind PARTIAL worklist.
# Values are source-derived mappings read from the cited PDF, not method outputs.
# Eligibility is deliberately temporal-only: every non-temporal requirement,
# including currency/unit, must already be present in the frozen candidate.
ELIGIBLE: dict[tuple[str, str, str], list[dict[str, Any]]] = {
    ("Q002", "U1", "C28"): [table_claim(0, "4.244.889.890.688", Q1_2026)],
    ("Q005", "U1", "C08"): [table_claim(0, "2.740.242.077.853", Q2_2025)],
    ("Q009", "U1", "C13"): [table_claim(0, "1.271.162.013.695", Q2_2026)],
    ("Q010", "U1", "C03"): [table_claim(2, "3.109.250.748.016", H1_2026)],
    ("Q011", "U1", "C19"): [table_claim(0, "1.439.890.214.730", Q2_2026)],
    ("Q012", "U1", "C30"): [table_claim(2, "354.560.521.384", H1_2026)],
    ("Q027", "U1", "C17"): [table_claim(0, "1.002.337.155.317", Q1_2026)],
    ("Q029", "U1", "C09"): [table_claim(0, "2.476.789.833.481", Q1_2026)],
    ("Q036", "U1", "C06"): [table_claim(0, "1.790.295.896.888", Q2_2025)],
    ("Q037", "U1", "C19"): [table_claim(1, "9.593.869.093.122", Q2_2024)],
    ("Q037", "U2", "C19"): [table_claim(0, "10.603.672.997.092", Q2_2025)],
    ("Q045", "U1", "C09"): [table_claim(0, "1.271.162.013.695", Q2_2026)],
    ("Q077", "U1", "C23"): [table_claim(0, "3.711347500232", Q2_2025)],
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def contains_raw_value(row: dict[str, Any], claim: dict[str, Any]) -> bool:
    raw_value = claim["raw_value"]
    if claim["selector_type"] == "CONTEXT_VALUE_INDEX":
        values = row["candidate"]["context"].get("values", [])
        index = claim["value_index"]
        return index < len(values) and values[index].get("raw_value") == raw_value
    return raw_value in row["candidate"]["text"]


def main() -> None:
    rows = read_jsonl(WORKLIST)
    keys = {(r["query_id"], r["unit_id"], r["display_id"]) for r in rows}
    missing = sorted(set(ELIGIBLE) - keys)
    if missing:
        raise ValueError(f"eligible adjudications outside blind worklist: {missing}")

    audit: list[dict[str, Any]] = []
    positives: list[dict[str, Any]] = []
    for row in rows:
        key = (row["query_id"], row["unit_id"], row["display_id"])
        claims = ELIGIBLE.get(key)
        base = {
            "blind_id": row["blind_id"],
            "query_id": row["query_id"],
            "unit_id": row["unit_id"],
            "display_id": row["display_id"],
            "chunk_id": row["chunk_id"],
            "source_file": row["candidate"]["source_file"],
            "source_page": row["candidate"]["source_location"]["page"],
            "representation_label": "PARTIAL",
        }
        if claims is None:
            decision = {
                **base,
                "decision": "INELIGIBLE_NOT_TEMPORAL_ONLY",
                "source_eligible": False,
                "source_row_and_value_match": None,
                "missing_information_type": "NOT_TEMPORAL_ONLY",
                "pdf_mapping_unique": None,
                "source_derived_value_period_mapping": [],
                "pdf_page_checked": None,
                "adjudication_basis": "EXHAUSTIVE_PARTIAL_PAIR_SCREENING",
                "adjudicator_note": row["representation_reason"],
            }
        else:
            if not all(contains_raw_value(row, claim) for claim in claims):
                raise ValueError(f"source claim does not occur in frozen candidate: {key}")
            decision = {
                **base,
                "decision": "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING",
                "source_eligible": True,
                "source_row_and_value_match": True,
                "missing_information_type": "TEMPORAL_VALUE_COLUMN_MAPPING",
                "pdf_mapping_unique": True,
                "source_derived_value_period_mapping": claims,
                "pdf_page_checked": row["candidate"]["source_location"]["page"],
                "adjudication_basis": "CANDIDATE_REQUIREMENT_AND_PDF_ONLY",
                "adjudicator_note": "PDF source uniquely fixes the value-column-period relation missing from the candidate representation.",
            }
            positives.append(decision)
        audit.append(decision)

    if len(audit) != len(rows):
        raise ValueError("adjudication does not cover the entire blind worklist")
    if any(row["decision"] is None for row in audit):
        raise ValueError("unresolved adjudication remains")

    AUDIT_OUT.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in audit), encoding="utf-8"
    )
    decision_counts = Counter(row["decision"] for row in audit)
    manifest = {
        "protocol": "RQ2_TEMPORAL_SOURCE_ELIGIBILITY_BLIND_V1",
        "scope_record_count": len(rows),
        "adjudicated_record_count": len(audit),
        "decision_counts": dict(decision_counts),
        "eligible_pair_count": len(positives),
        "eligible_unique_chunk_count": len({row["chunk_id"] for row in positives}),
        "eligible_chunk_type_counts": dict(Counter(
            next(r["candidate"]["chunk_type"] for r in rows if r["blind_id"] == row["blind_id"])
            for row in positives
        )),
        "unresolved_count": 0,
        "adjudication_inputs": [
            "blind_source_worklist.jsonl",
            "source PDFs named by each record",
        ],
        "method_output_used_as_gold_reference": False,
        "method_success_used_for_case_selection": False,
        "all_partial_pairs_screened": True,
        "annotator_prior_method_exposure": True,
        "independent_second_review_required": False,
        "official_gold_ready": False,
        "sha256": {
            "blind_source_worklist.jsonl": sha256(WORKLIST),
            "temporal_source_adjudication.jsonl": sha256(AUDIT_OUT),
        },
    }
    MANIFEST_OUT.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
