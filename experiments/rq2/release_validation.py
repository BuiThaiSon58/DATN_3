"""Verify the compact RQ2 publication before enabling the official metric gates."""
import hashlib
import json
from collections import Counter

from src.utils.io import read_jsonl


def verified_manifest(root, gold_dir, manifest, pools):
    def require(condition, message):
        if not condition:
            raise ValueError("RQ2 release audit: " + message)

    def rows(name):
        return read_jsonl(gold_dir / (name + ".jsonl"))

    def key(row):
        return row["query_id"], row["unit_id"]

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    require(manifest["status"] == "FROZEN" and manifest["evaluation_ready"] is True, "release gate")
    for name, digest in manifest["outputs_sha256"].items():
        require(sha(gold_dir / name) == digest, name)
    require(sha(root / "data/chunks/chunks.jsonl") == manifest["corpus_sha256"], "corpus")
    lock = json.loads((root / "data/gold/rq1/query_candidates_top100.lock.json").read_text())
    pool_file = root / "data/gold/rq1/query_candidates_top100.jsonl"
    require(sha(pool_file) == lock["output_sha256"], "pool checksum")
    require(pools == {r["query_id"]: [c["chunk_id"] for c in r["candidates"]] for r in read_jsonl(pool_file)}, "pool identity")
    publication = json.loads((gold_dir / "publication_approval.json").read_text(encoding="utf8"))
    require(publication["decision"] == "PUBLISH" and publication["reviewer_type"] == "HUMAN"
            and publication["staging_manifest_sha256"] == manifest["staging_manifest_sha256"], "publication authorization")
    requirements, exclusions = rows("query_requirements"), rows("rq2_exclusions")
    require(len(requirements) == 81 and len(exclusions) == 6, "population sizes")
    require({r["query_id"] for r in requirements} == set(manifest["eligible_query_ids"])
            and {r["query_id"] for r in exclusions} == set(manifest["excluded_query_ids"]), "population IDs")
    require(all(r["human_review_status"] == "HUMAN_APPROVED" for r in requirements)
            and all(r["human_review_status"] == "HUMAN_APPROVED_EXCLUSION" for r in exclusions), "query approvals")
    units = {(r["query_id"], u["unit_id"]) for r in requirements for u in r["required_evidence_units"]}
    ledger = rows("approvals")
    approvals = {r["adjudication_id"]: r for r in ledger}
    require(len(approvals) == len(ledger), "duplicate approval")
    def approved(row, scope):
        a = approvals[row["approval_ref"]]
        require(a["scope"] == scope and a["decision"] == "APPROVE" and a["reviewer_type"] == "HUMAN", "approval " + row["approval_ref"])
        return a["target"]

    pairs = rows("pair_labels")
    labels = {(*key(r), r["chunk_id"]): r["label"] for r in pairs}
    require(len(labels) == len(pairs) == 6482 and Counter(labels.values()) == {"FULL":92,"PARTIAL":165,"NONE":6225}, "pair labels")
    corpus_ids = {r["chunk_id"] for r in read_jsonl(root / "data/chunks/chunks.jsonl")}
    for r in pairs:
        t = approved(r, "PAIR_SUPPORT")
        require(key(r) == key(t) and r["chunk_id"] == t["chunk_id"] and r["label"] == t["proposed_label"]
                and r["partial_types"] == t["partial_types"] and key(r) in units and r["chunk_id"] in corpus_ids, "pair identity")
    support = rows("unit_support")
    require(len(support) == len(units) == 155 and {key(r) for r in support} == units, "unit support")
    groups = set()
    for r in support:
        t = approved(r, "UNIT_FINAL_APPROVAL")
        require(key(t) == key(r) and r["human_support_sets"] == t["support_sets"], "unit decision")
        for group in r["human_support_sets"]:
            require(group and all(labels.get((*key(r), c)) in ("FULL","PARTIAL") for c in group), "group members")
            groups.add((*key(r), tuple(sorted(group))))
    group_rows = rows("support_groups")
    require(len(groups) == len(group_rows) == 131 and groups == {(*key(r), tuple(sorted(r["chunk_ids"]))) for r in group_rows}, "group identity")
    temporal, decisions = rows("temporal_source"), rows("temporal_approvals")
    decision_ids = {a["adjudication_id"]:a for a in decisions}
    require(len(temporal) == len(decision_ids) == 18 and sum(r["source_eligible"] for r in temporal) == 17, "temporal coverage")
    for r in temporal:
        a = decision_ids[r["human_approval"]["adjudication_ref"]]
        require(a["reviewer_type"] == "HUMAN" and a["decision"] == ("APPROVE" if r["source_eligible"] else "REJECT")
                and all(r[k] == a["target"][k] for k in ("query_id","unit_id","chunk_id","blind_id","source_derived_value_period_mapping")), "temporal decision")
    # These compatibility fields are derived from verified approval records, not written into the frozen release.
    return {**manifest, "query_requirements_final": True, "exclusions_final": True,
            "source_eligibility_final": True, "usable_evaluation_ready": True}
