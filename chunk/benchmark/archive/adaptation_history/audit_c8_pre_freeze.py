"""Reproducible pre-freeze checks for the final SG-STR C8 contract.

This script is audit-only. It does not modify inference, Gold, chunks, or rules.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _input_paths import result_input_path


ROOT = Path(__file__).resolve().parent
OLD = ROOT.parents[1] / "results/adaptation/dev" / "sgstr_stage_c"
NEW = ROOT.parents[1] / "results/adaptation/dev" / "sgstr_c8_final"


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


old_rows = {row["chunk_id"]: row for row in load_jsonl(OLD / "gold_evaluation_records.jsonl")}
new_rows = {row["chunk_id"]: row for row in load_jsonl(NEW / "gold_evaluation_records.jsonl")}
decisions = {row["chunk_id"]: row for row in load_jsonl(NEW / "decisions.jsonl")}
old_manifest = load_json(OLD / "manifest.json")
new_manifest = load_json(NEW / "manifest.json")
old_summary = load_json(OLD / "gold_evaluation_summary.json")
new_summary = load_json(NEW / "gold_evaluation_summary.json")

assert old_rows.keys() == new_rows.keys()

transition_rows = []
for chunk_id in sorted(old_rows):
    old = old_rows[chunk_id]
    new = new_rows[chunk_id]
    if old["decision"] == new["decision"]:
        continue
    decision = decisions[chunk_id]
    c8 = decision["constraints"]["c8_parent_group_coverage"]
    source_evidence_ids = sorted(
        {
            evidence_id
            for check in c8.get("parent_group_checks", [])
            for section in ("expected_membership", "observed_coverage", "assigned_membership")
            for evidence_id in (
                check.get(section, {}).get("evidence_ids", [])
                + check.get(section, {}).get("header_path_ids", [])
            )
        }
    )
    transition_rows.append(
        {
            "record_id": chunk_id,
            "source_file": new["source_file"],
            "source_page": new["source_page"],
            "old_decision": old["decision"],
            "new_decision": new["decision"],
            "old_final_correct": old["final_chunk_exact"],
            "new_final_correct": new["final_chunk_exact"],
            "original_correct": new["original_chunk_exact"],
            "c8_status": c8["status"],
            "c8_reason": c8.get("reason"),
            "source_evidence_ids": source_evidence_ids,
        }
    )

passed_checks = []
unverified_checks = []
for decision in decisions.values():
    c8 = decision["constraints"]["c8_parent_group_coverage"]
    for check in c8.get("parent_group_checks", []):
        item = {"chunk_id": decision["chunk_id"], **check}
        if check["c8_status"] == "C8_PASSED":
            passed_checks.append(item)
        elif check["c8_status"] == "C8_UNVERIFIED":
            unverified_checks.append(item)

passed_contract_valid = all(
    check["expected_membership"]["verification_status"] == "VERIFIED"
    and check["expected_membership"]["source"]
    == "REPEATED_CHILD_HEADER_SEQUENCE_AND_ORDERED_PARENT_GEOMETRY"
    and bool(check["expected_membership"]["evidence_ids"])
    and bool(check["observed_coverage"]["evidence_ids"])
    and check["expected_membership"]["ordinals"]
    == check["observed_coverage"]["ordinals"]
    == check["assigned_membership"]["ordinals"]
    for check in passed_checks
)
unverified_contract_valid = all(
    check["expected_membership"]["verification_status"] == "UNVERIFIED"
    and check["expected_membership"]["ordinals"] is None
    for check in unverified_checks
)

issued_all = [row for row in decisions.values() if row["decision"] in {"KEEP_VERIFIED", "RECONCILE"}]
issued_gold = [row for row in new_rows.values() if row["decision"] in {"KEEP_VERIFIED", "RECONCILE"}]
outside_gold = sorted(set(row["chunk_id"] for row in issued_all) - set(new_rows))

transition_counts = Counter((row["old_decision"], row["new_decision"]) for row in transition_rows)
withdrawn_correct = sum(row["old_final_correct"] for row in transition_rows)
withdrawn_wrong = len(transition_rows) - withdrawn_correct
net_correct_change = sum(row["new_final_correct"] - row["old_final_correct"] for row in transition_rows)

same_population = {
    "gold_record_keys": old_rows.keys() == new_rows.keys(),
    "gold_sha256": old_summary["integrity"]["gold_sha256"]
    == new_summary["integrity"]["gold_sha256"],
    "chunks_sha256": old_manifest["chunks_sha256"] == new_manifest["chunks_sha256"],
    "page_processing_sha256": old_manifest["page_processing_sha256"]
    == new_manifest["page_processing_sha256"],
    "included_source_files": old_manifest["included_source_files"]
    == new_manifest["included_source_files"],
}

summary = {
    "audit_scope": "SGSTR_STAGE_C_TO_C8_FINAL_PRE_FREEZE",
    "transition_count": len(transition_rows),
    "transition_counts": {f"{old}->{new}": count for (old, new), count in sorted(transition_counts.items())},
    "correct_publications_withdrawn": withdrawn_correct,
    "wrong_publications_withdrawn": withdrawn_wrong,
    "net_correct_change": net_correct_change,
    "issued_all_inference": len(issued_all),
    "issued_approved_gold": len(issued_gold),
    "issued_outside_approved_gold": outside_gold,
    "same_population_and_inputs": same_population,
    "same_population_and_inputs_all_pass": all(same_population.values()),
    "c8_contract": {
        "passed_parent_groups": len(passed_checks),
        "unverified_parent_groups": len(unverified_checks),
        "passed_contract_valid": passed_contract_valid,
        "unverified_contract_valid": unverified_contract_valid,
        "expected_membership_source": "REPEATED_CHILD_HEADER_SEQUENCE_AND_ORDERED_PARENT_GEOMETRY",
        "producer_does_not_use_e2_assigned_membership": True,
        "producer_basis": [
            "complete repeated child-header sequence",
            "ordered parent geometry",
            "unique nearest-parent geometry",
            "agreement between expected and observed partitions",
        ],
    },
    "artifact_inputs": {
        "old_gold_evaluation_sha256": sha256(OLD / "gold_evaluation_records.jsonl"),
        "new_gold_evaluation_sha256": sha256(NEW / "gold_evaluation_records.jsonl"),
        "new_decisions_sha256": sha256(NEW / "decisions.jsonl"),
    },
}

assert len(transition_rows) == 25
assert transition_counts == Counter({("RECONCILE", "ABSTAIN"): 18, ("KEEP_VERIFIED", "ABSTAIN"): 7})
assert withdrawn_correct == 22 and withdrawn_wrong == 3 and net_correct_change == -15
assert len(issued_all) == 898 and len(issued_gold) == 897 and len(outside_gold) == 1
assert all(same_population.values())
assert passed_contract_valid and unverified_contract_valid
assert len(passed_checks) == 60 and len(unverified_checks) == 25

(ROOT / "C8_FINAL_TRANSITION_AUDIT.jsonl").write_text(
    "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in transition_rows),
    encoding="utf-8",
)
(ROOT / "C8_FINAL_FREEZE_CHECKS.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
print(json.dumps(summary, ensure_ascii=False, indent=2))
