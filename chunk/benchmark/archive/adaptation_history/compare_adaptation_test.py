"""Compare the frozen main SG-STR method and its C8-membership ablation."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _input_paths import result_input_path


ROOT = Path(__file__).resolve().parents[2] / "results/adaptation/test"
MAIN = ROOT / "sgstr_main_verified_c8"
ABLATION = ROOT / "sgstr_ablation_pre_verified_c8"
ISSUED = {"KEEP_VERIFIED", "RECONCILE"}


def load_json(path: Path):
    path = result_input_path(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    path = result_input_path(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    path = result_input_path(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def method_metrics(run: Path) -> dict:
    summary = load_json(run / "gold_evaluation_summary.json")
    rows = load_jsonl(run / "gold_evaluation_records.jsonl")
    issued = [row for row in rows if row["decision"] in ISSUED]
    wrong_issued = [row for row in issued if not row["final_chunk_exact"]]
    existing_correct_to_incorrect = [
        row for row in rows if row["original_chunk_exact"] and not row["final_chunk_exact"]
    ]
    issued_ids = {row["chunk_id"] for row in issued}
    evidence_rows = {
        row["chunk_id"]: row for row in load_jsonl(run / "source_evidence.jsonl")
    }
    issued_mappings = []
    for chunk_id in issued_ids:
        issued_mappings.extend(
            (evidence_rows[chunk_id].get("e2") or {}).get("alignment_evidence") or []
        )
    incomplete_trace = [
        mapping
        for mapping in issued_mappings
        if mapping.get("value_index") is None
        or mapping.get("source_column_ordinal") is None
        or not mapping.get("published_period")
        or not (mapping.get("child_header") or {}).get("bbox")
        or not mapping.get("header_path_id")
    ]
    n = len(rows)
    return {
        "gold_rows": n,
        "original_correct": summary["chunk_level"]["original_correct"],
        "initial_mismatches": summary["chunk_level"]["initial_mismatches"],
        "corrected_mismatches": summary["chunk_level"]["corrected_mismatches"],
        "mismatch_recovery_rate": summary["chunk_level"]["mismatch_recovery_rate"],
        "false_corrections": summary["chunk_level"]["false_corrections"],
        "existing_correct_to_incorrect": len(existing_correct_to_incorrect),
        "final_correct": summary["chunk_level"]["final_correct"],
        "final_accuracy": summary["chunk_level"]["final_accuracy"],
        "issued": len(issued),
        "correct_publications": len(issued) - len(wrong_issued),
        "wrong_publications": len(wrong_issued),
        "wrong_publications_by_decision": dict(
            Counter(row["decision"] for row in wrong_issued)
        ),
        "issuance_precision": (len(issued) - len(wrong_issued)) / len(issued),
        "issuance_coverage": len(issued) / n,
        "abstain": n - len(issued),
        "issued_value_mappings": len(issued_mappings),
        "issued_mappings_with_complete_source_trace": len(issued_mappings)
        - len(incomplete_trace),
        "source_trace_completeness": (
            (len(issued_mappings) - len(incomplete_trace)) / len(issued_mappings)
            if issued_mappings
            else 1.0
        ),
        "decision_counts": summary["decision_counts_on_approved_gold"],
        "gold_sha256": summary["integrity"]["gold_sha256"],
        "chunks_sha256": summary["integrity"]["chunks_sha256"],
        "decisions_sha256": summary["integrity"]["decisions_sha256"],
        "evaluation_records_sha256": summary["integrity"]["evaluation_records_sha256"],
    }


main_rows = {row["chunk_id"]: row for row in load_jsonl(MAIN / "gold_evaluation_records.jsonl")}
ablation_rows = {
    row["chunk_id"]: row for row in load_jsonl(ABLATION / "gold_evaluation_records.jsonl")
}
main_decisions = {row["chunk_id"]: row for row in load_jsonl(MAIN / "decisions.jsonl")}
main_manifest = load_json(MAIN / "manifest.json")
ablation_manifest = load_json(ABLATION / "manifest.json")
assert main_rows.keys() == ablation_rows.keys()

transitions = []
for chunk_id in sorted(main_rows):
    main = main_rows[chunk_id]
    ablation = ablation_rows[chunk_id]
    if main["decision"] == ablation["decision"]:
        continue
    c8 = main_decisions[chunk_id]["constraints"]["c8_parent_group_coverage"]
    transitions.append(
        {
            "record_id": chunk_id,
            "source_file": main["source_file"],
            "source_page": main["source_page"],
            "ablation_decision": ablation["decision"],
            "main_decision": main["decision"],
            "original_correct": main["original_chunk_exact"],
            "ablation_final_correct": ablation["final_chunk_exact"],
            "main_final_correct": main["final_chunk_exact"],
            "ablation_final_period_keys": ablation["final_period_keys"],
            "main_final_period_keys": main["final_period_keys"],
            "gold_period_keys": main["gold_period_keys"],
            "c8_status": c8["status"],
            "c8_reason": c8.get("reason"),
        }
    )

main_metrics = method_metrics(MAIN)
ablation_metrics = method_metrics(ABLATION)
transition_counts = Counter(
    (row["ablation_decision"], row["main_decision"]) for row in transitions
)
correct_withdrawn = sum(row["ablation_final_correct"] for row in transitions)
wrong_withdrawn = len(transitions) - correct_withdrawn
main_better = sum(
    row["main_final_correct"] and not row["ablation_final_correct"] for row in transitions
)
ablation_better = sum(
    row["ablation_final_correct"] and not row["main_final_correct"] for row in transitions
)

same_inputs = {
    "gold_record_keys": main_rows.keys() == ablation_rows.keys(),
    "gold_sha256": main_metrics["gold_sha256"] == ablation_metrics["gold_sha256"],
    "chunks_sha256": main_metrics["chunks_sha256"] == ablation_metrics["chunks_sha256"],
    "page_processing_sha256": main_manifest["page_processing_sha256"]
    == ablation_manifest["page_processing_sha256"],
    "included_source_files": main_manifest["included_source_files"]
    == ablation_manifest["included_source_files"],
}

comparison = {
    "scope": "ADAPTATION_TEST_MAIN_VS_ABLATION",
    "protocol": {
        "main": "SEMANTIC_V3_WITH_VERIFIED_C8_MEMBERSHIP",
        "ablation": "SEMANTIC_V3_BEFORE_VERIFIED_C8_MEMBERSHIP",
        "rules_changed_after_test": False,
        "inference_completed_before_gold_access": True,
    },
    "main": main_metrics,
    "ablation": ablation_metrics,
    "main_minus_ablation": {
        key: main_metrics[key] - ablation_metrics[key]
        for key in (
            "corrected_mismatches",
            "false_corrections",
            "existing_correct_to_incorrect",
            "final_correct",
            "final_accuracy",
            "issued",
            "correct_publications",
            "wrong_publications",
            "issuance_precision",
            "issuance_coverage",
            "abstain",
            "issued_value_mappings",
            "issued_mappings_with_complete_source_trace",
            "source_trace_completeness",
        )
    },
    "paired_transitions": {
        "count": len(transitions),
        "types": {f"{a}->{m}": count for (a, m), count in sorted(transition_counts.items())},
        "correct_publications_withdrawn": correct_withdrawn,
        "wrong_publications_withdrawn": wrong_withdrawn,
        "main_better_records": main_better,
        "ablation_better_records": ablation_better,
        "source_file_counts": dict(
            sorted(Counter(row["source_file"] for row in transitions).items())
        ),
    },
    "c8_main": {
        "record_status_counts_all_inference": main_manifest["c8_record_status_counts"],
        "parent_group_status_counts_all_inference": main_manifest[
            "c8_parent_group_status_counts"
        ],
    },
    "same_inputs": same_inputs,
    "same_inputs_all_pass": all(same_inputs.values()),
    "artifact_hashes": {
        "main_manifest_sha256": sha256(MAIN / "manifest.json"),
        "ablation_manifest_sha256": sha256(ABLATION / "manifest.json"),
    },
}

assert len(main_rows) == 997
assert all(same_inputs.values())
assert len(transitions) == 48
assert transition_counts == Counter({("KEEP_VERIFIED", "ABSTAIN"): 39, ("RECONCILE", "ABSTAIN"): 9})
assert main_metrics["final_correct"] == ablation_metrics["final_correct"] == 716

(ROOT / "SGSTR_ADAPTATION_TEST_TRANSITIONS.jsonl").write_text(
    "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in transitions),
    encoding="utf-8",
)
(ROOT / "SGSTR_ADAPTATION_TEST_COMPARISON.json").write_text(
    json.dumps(comparison, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
print(json.dumps(comparison, ensure_ascii=False, indent=2))
