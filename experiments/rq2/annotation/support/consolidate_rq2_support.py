"""Organize RQ2 support working files for all 81 queries. Never annotate.

Existing records are copied unchanged; remaining records are explicit UNANNOTATED
placeholders. Archive creation verifies every original byte before any folder move.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path

from experiments.rq2.pilots.build_rq2_representative_pilots import shuffle
from experiments.rq2.annotation.validation.validate_rq2_support import ROOT, SUPPORT, HIDDEN_CONTEXT, load, sha

ARCHIVE = ROOT / "data/gold/rq2/audit_trail/support_prebatch_20261012.zip"
NAMES = ("blinded_worklist.jsonl", "pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json")


def key(row):
    return row["query_id"], (row.get("required_unit") or {}).get("unit_id", row.get("unit_id")), row["chunk_id"]


def unique(rows, key_function):
    mapped = {}
    for row in rows:
        identity = key_function(row)
        if identity in mapped:
            raise ValueError(f"Duplicate source record {identity}")
        mapped[identity] = row
    return mapped


def main():
    if ARCHIVE.exists() or any((SUPPORT / name).exists() for name in (*NAMES, "annotation_manifest.json")):
        raise SystemExit("Refuse overwrite: shared annotation or history archive already exists")
    old_dirs = [SUPPORT / "pilot_q001", SUPPORT / "prebatch_v1"]
    source_files = [p for directory in old_dirs for p in sorted(directory.rglob("*")) if p.is_file()]
    if any(p.name.endswith("_temp.md") for p in source_files):
        raise SystemExit("Remove requested temporary copies before archival")
    original_hashes = {p: sha(p) for p in source_files}
    protected_path = SUPPORT / "prebatch_v1/protected_inputs.json"
    protected = load(protected_path)
    for record in protected:
        if sha(ROOT / record["path"]) != record["sha256"]:
            raise SystemExit(f"Protected input changed: {record['path']}")
    reqs = load(ROOT / "data/gold/rq2/query_requirements.jsonl")
    pool = {r["query_id"]: r["candidates"] for r in load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl")}
    if len(reqs) != 81 or sum(len(r["required_evidence_units"]) for r in reqs) != 155:
        raise SystemExit("Unexpected frozen requirements population")

    existing_work, existing_pairs, existing_drafts, reviews, applications = [], [], [], [], []
    pilot_dirs = [SUPPORT / "pilot_q001"] + sorted((SUPPORT / "prebatch_v1").glob("pilot_q*"))
    for directory in pilot_dirs:
        existing_work.extend(load(directory / "blinded_worklist.jsonl"))
        existing_pairs.extend(load(directory / "pair_support_review.jsonl"))
        existing_drafts.extend(load(directory / "unit_support_draft.jsonl"))
        reviews.extend(load(directory / "needs_review.jsonl"))
        if (directory / "inference_audit.json").exists():
            audit = load(directory / "inference_audit.json")
            applications.extend(audit if isinstance(audit, list) else [audit])
        if (directory / "group_support_audit.jsonl").exists():
            applications.extend(load(directory / "group_support_audit.jsonl"))
    by_work = unique(existing_work, key)
    by_pair = unique(existing_pairs, key)
    by_draft = unique(existing_drafts, lambda r: (r["query_id"], r["unit_id"]))
    unique(reviews, lambda r: r["review_id"])
    unique(applications, lambda r: r["review_id"])
    if by_work.keys() != by_pair.keys():
        raise SystemExit("Existing worklist/review keys differ")

    work, pairs, drafts = [], [], []
    for req in sorted(reqs, key=lambda r: r["query_id"]):
        q = req["query_id"]
        candidates = [{field: c.get(field) for field in ("chunk_id", "chunk_type", "text", "document_id", "source_file",
                                                       "source_location", "context", "document_metadata")} for c in pool[q]]
        if len(candidates) != 30 or len({c["chunk_id"] for c in candidates}) != 30:
            raise ValueError("Frozen membership not 30 unique candidates")
        candidates.sort(key=lambda r: r["chunk_id"])
        for c in candidates:
            c["context"] = {k: v for k, v in c["context"].items() if k not in HIDDEN_CONTEXT}
        shuffle(candidates, 20261012 + int(q[1:]))
        for unit in req["required_evidence_units"]:
            u = unit["unit_id"]
            for i, candidate in enumerate(candidates):
                identity = (q, u, candidate["chunk_id"])
                if identity in by_work:
                    w = by_work[identity]
                    pair = by_pair[identity]
                else:
                    w = dict(query_id=q, query_text=req["query_text"], query_type=req["query_type"],
                             answer_operation=req["answer_operation"], required_unit=unit,
                             display_id=f"C{i + 1:02}", **candidate)
                    pair = dict(query_id=q, unit_id=u, display_id=w["display_id"], chunk_id=candidate["chunk_id"],
                                proposed_label=None, support_type=None, support_reason=None, review_note=None,
                                pdf_needed=None, annotation_status="UNANNOTATED")
                work.append(w)
                pairs.append(pair)
            drafts.append(by_draft.get((q, u), dict(query_id=q, unit_id=u, support_sets=None,
                                                   annotation_status="UNANNOTATED", support_sets_complete=False,
                                                   pending_review_ids=[])))
    order = lambda r: (r["query_id"], int(key(r)[1][1:]), r["display_id"])
    work.sort(key=order)
    pairs.sort(key=order)
    drafts.sort(key=lambda r: (r["query_id"], int(r["unit_id"][1:])))
    reviews.sort(key=lambda r: (r["query_id"], r["unit_id"], r["review_id"]))
    applications.sort(key=lambda r: (r["query_id"], r["unit_id"], r["review_id"]))
    if len(work) != 4650 or len(pairs) != 4650 or len(drafts) != 155:
        raise ValueError("Shared record counts differ from frozen requirements")
    for old, new, key_function in ((existing_work, work, key), (existing_pairs, pairs, key),
                                   (existing_drafts, drafts, lambda r: (r["query_id"], r["unit_id"]))):
        fresh = unique(new, key_function)
        if any(fresh[key_function(r)] != r for r in old):
            raise ValueError("Existing record content changed")

    # Preserve original content, reports and manifests; not a new source registry.
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ARCHIVE, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
        for path in source_files:
            zipped.write(path, path.relative_to(SUPPORT).as_posix())
    with zipfile.ZipFile(ARCHIVE) as zipped:
        if len(zipped.namelist()) != len(source_files):
            raise ValueError("Archive entry count mismatch")
        for path, digest in original_hashes.items():
            member = path.relative_to(SUPPORT).as_posix()
            if hashlib.sha256(zipped.read(member)).hexdigest() != digest:
                raise ValueError(f"Archive content differs: {member}")
    if any(sha(p) != digest for p, digest in original_hashes.items()):
        raise ValueError("A source changed while organizing")

    payloads = {"blinded_worklist.jsonl": work, "pair_support_review.jsonl": pairs,
                "unit_support_draft.jsonl": drafts, "needs_review.jsonl": reviews}
    for name, rows in payloads.items():
        (SUPPORT / name).write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8")
    (SUPPORT / "inference_audit.json").write_text(json.dumps(applications, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (SUPPORT / "protected_inputs.json").write_text(json.dumps(protected, indent=2) + "\n", encoding="utf-8")
    manifest = dict(schema_version="rq2-support-working-shared-v1", date="2026-10-12", canonical_gold=False,
                    human_approval_performed=False, annotation_performed=False, population=81, units=155,
                    worklist_records=len(work), pair_review_records=len(pairs), unit_draft_records=len(drafts),
                    existing_reviewed_queries=sorted({r["query_id"] for r in existing_drafts}),
                    retained_pair_records=len(existing_pairs), retained_unit_records=len(existing_drafts),
                    new_unannotated_pairs=4650 - len(existing_pairs), new_unannotated_units=155 - len(existing_drafts),
                    pair_status_counts=dict(Counter(r["annotation_status"] for r in pairs)),
                    unit_status_counts=dict(Counter(r["annotation_status"] for r in drafts)),
                    existing_records_preserved_exactly=True, excluded_queries_not_added=True,
                    source_archive=dict(path=ARCHIVE.relative_to(ROOT).as_posix(), sha256=sha(ARCHIVE),
                                        entries=len(source_files), verified_all_entry_hashes=True),
                    source_files=[dict(original_path=p.relative_to(ROOT).as_posix(), archive_member=p.relative_to(SUPPORT).as_posix(),
                                       sha256=digest) for p, digest in original_hashes.items()],
                    seed_protocol="Existing display IDs preserved (Q001 seed 20261011). New queries: Mulberry32/Fisher-Yates seed 20261012 + query integer ID, initial ascending chunk_id.",
                    historical_reference_policy="Historical strings inside records/manifests retain generation-time meaning; resolve original paths via source_files/archive, not relative to the new shared directory.",
                    placeholder_policy="UNANNOTATED proposed_label/support_type/support_reason and support_sets are null; null is not NONE or an adjudicated empty support set.",
                    output_sha256={name: sha(SUPPORT / name) for name in (*NAMES, "protected_inputs.json")})
    (SUPPORT / "annotation_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("population", "units", "pair_status_counts", "unit_status_counts", "retained_pair_records", "new_unannotated_pairs")}, ensure_ascii=False))
    print("Archive verified. Original directories have NOT been deleted or moved by this script.")


if __name__ == "__main__":
    main()
