"""Prepare the 13-case temporal-only sufficiency annotation bundle.

The script reads Gold-side candidate/source artifacts only.  It never reads a
ranking, SG-STR prediction, or recovery result.  The decision file is created
only when absent so a later run cannot overwrite human annotation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
WORKLIST_SOURCE = HERE / "blind_source_worklist.jsonl"
TEMPORAL_SOURCE = HERE / "temporal_source_adjudication.jsonl"
RECOVERY_SOURCE = HERE / "recovery_eligibility_annotation.jsonl"
OUT_WORKLIST = HERE / "temporal_only_assessment_worklist.jsonl"
OUT_DECISIONS = HERE / "temporal_only_adjudication.jsonl"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def main() -> None:
    source_by_blind = {row["blind_id"]: row for row in read_jsonl(WORKLIST_SOURCE)}
    temporal_by_blind = {
        row["blind_id"]: row
        for row in read_jsonl(TEMPORAL_SOURCE)
        if row.get("decision") == "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING"
    }
    recovery_by_blind = {
        row["blind_id"]: row for row in read_jsonl(RECOVERY_SOURCE)
    }
    if len(temporal_by_blind) != 13:
        raise ValueError(f"expected 13 temporal-positive records, got {len(temporal_by_blind)}")
    if not set(temporal_by_blind).issubset(source_by_blind) or not set(
        temporal_by_blind
    ).issubset(recovery_by_blind):
        raise ValueError("temporal blind_id is not linked across source artifacts")

    worklist: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    for blind_id in sorted(
        temporal_by_blind,
        key=lambda key: (
            source_by_blind[key]["query_id"],
            source_by_blind[key]["unit_id"],
            source_by_blind[key]["display_id"],
        ),
    ):
        source = source_by_blind[blind_id]
        temporal = temporal_by_blind[blind_id]
        recovery = recovery_by_blind[blind_id]
        temporal_hypotheses = [
            item
            for item in recovery["recovery_hypotheses"]
            if item.get("operation_family") == "SOURCE_ATTRIBUTE_RECOVERY"
            and "TEMPORAL_ALIGNMENT" in item.get("target_dimensions", [])
            and item.get("status") == "CONFIRMED"
        ]
        if len(temporal_hypotheses) != 1:
            raise ValueError(f"{blind_id}: expected one confirmed temporal hypothesis")
        worklist.append(
            {
                "schema_version": "RQ2_TEMPORAL_ONLY_WORKLIST_V1",
                "blind_id": blind_id,
                "query_id": source["query_id"],
                "unit_id": source["unit_id"],
                "display_id": source["display_id"],
                "chunk_id": source["chunk_id"],
                "required_unit": source["required_unit"],
                "candidate": source["candidate"],
                "representation": recovery["representation"],
                "current_observations": recovery["observations"],
                "confirmed_temporal_hypothesis": temporal_hypotheses[0],
                "source_temporal_adjudication": temporal,
                "annotation_question": (
                    "If the confirmed value-period mapping is recovered correctly, "
                    "does this candidate alone become sufficient for the required unit?"
                ),
                "allowed_statuses": [
                    "SUFFICIENT_IF_TEMPORAL_CORRECT",
                    "INSUFFICIENT_AFTER_TEMPORAL",
                    "NOT_ASSESSED",
                ],
            }
        )
        decisions.append(
            {
                "schema_version": "RQ2_TEMPORAL_ONLY_ADJUDICATION_V1",
                "blind_id": blind_id,
                "query_id": source["query_id"],
                "unit_id": source["unit_id"],
                "display_id": source["display_id"],
                "chunk_id": source["chunk_id"],
                "temporal_only_assessment": {
                    "status": "NOT_ASSESSED",
                    "assessed_dimensions": [],
                    "remaining_blocking_dimensions": [],
                    "review_basis": None,
                },
                "observation_updates": [],
                "adjudicator_note": None,
            }
        )

    write_jsonl(OUT_WORKLIST, worklist)
    if OUT_DECISIONS.exists():
        existing = read_jsonl(OUT_DECISIONS)
        if {row.get("blind_id") for row in existing} != set(temporal_by_blind):
            raise ValueError("existing temporal adjudication has a different blind_id set")
        print(f"Preserved existing decisions: {OUT_DECISIONS}")
    else:
        write_jsonl(OUT_DECISIONS, decisions)
        print(f"Initialized decisions: {OUT_DECISIONS}")
    print(f"Wrote worklist ({len(worklist)} records): {OUT_WORKLIST}")


if __name__ == "__main__":
    main()
