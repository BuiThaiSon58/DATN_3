# RQ2 Gold Data

Canonical RQ2 Gold artifacts live in this directory. The long-term layout is:

```text
query_requirements.jsonl
rq2_exclusions.jsonl
unit_support.jsonl
manifest.json
README.md
```

Canonical release v1 was frozen on 2026-10-11 after explicit final human approval. Published files:

- `query_requirements.jsonl`: human-approved required evidence units for each RQ2-eligible query.
- `rq2_exclusions.jsonl`: excluded queries and human-approved reasons. Excluded queries remain unchanged in RQ1.
- `manifest.json`: version, hashes, population counts, annotation status, provenance and PASS validation.

`unit_support.jsonl` is a future Gold mapping from required units to supporting source chunks. It does not exist yet and must only be published after support annotation is approved/frozen.

At the user's request on 2026-10-11, all existing working drafts, reports, reviews and intermediate versions were relocated into the non-canonical [audit_trail/](audit_trail/README.md) subdirectory. `data/output/rq2/` is now empty. Do not use archived working artifacts directly as experimental Gold or recursively load this directory as a Gold dataset. Only the named canonical files at this directory's top level are authoritative. See the [current artifact index](audit_trail/current_artifact_index.json) and [relocation manifest](audit_trail/relocation_manifest.json) for current paths and preserved historical hashes.

## Current status

- RQ1 canonical benchmark remains unchanged: 87 queries.
- Query requirements: COMPLETE / FROZEN, with 81 human-approved eligible queries and 155 required evidence units counted from the merged canonical file.
- Exclusions: COMPLETE / FROZEN, with six human-approved semantic exclusions: Q031, Q050, Q051, Q058, Q062, Q085.
- The eligible and excluded sets are disjoint and account for all 87 canonical query IDs.
- No draft, open escalation or unresolved query semantics remains in canonical requirements. Old working files intentionally retain their historical statuses.
- Candidate-to-unit support annotation has not started.
- `unit_support.jsonl` does not yet exist; pool sufficiency has not been computed.
- RQ2 evaluation has not started.

Only query-to-requirements Gold and exclusions are frozen, not the complete RQ2 experiment. `query_requirements_final=true`, `support_mapping_final=false`, `evaluation_ready=false`. Requirement approval does not certify numerical OCR values; Q017/Q030 retain warnings for later value/support verification.

See the [finalization report](audit_trail/requirement_merge/finalization_report.md) and [finalization manifest](audit_trail/requirement_merge/finalization_manifest.json) for source hashes, authorized cleanup and validation. Their historical source paths are resolved through the relocation manifest without rewriting frozen content. Preserve this release: never change requirements based on RQ2 results. A factual annotation correction requires a documented new version, never a silent edit.

## Canonical schemas

`query_requirements.jsonl` contains only eligible queries, never excluded queries with null units. Each line follows this shape:

```json
{
  "query_id": "Qxxx",
  "query_text": "...",
  "query_type": "...",
  "answer_operation": "...",
  "required_evidence_units": [
    {
      "unit_id": "U1",
      "unit_type": "NUMERIC_FACT",
      "description": "..."
    }
  ]
}
```

`unit_type` is `NUMERIC_FACT` or `NARRATIVE_ASSERTION`. Every eligible record additionally has consistent approval metadata, operation/source notes, source basis, source verification (nullable) and approval provenance. `annotation_status` and `human_review_status` are both `HUMAN_APPROVED`. Source citations document requirement identity; they are not unit-support mappings.

`rq2_exclusions.jsonl` stores exclusions separately:

```json
{
  "query_id": "Qxxx",
  "reason_code": "...",
  "reason": "...",
  "decision_basis": "...",
  "human_review_status": "HUMAN_APPROVED_EXCLUSION",
  "rq2_eligibility": "EXCLUDED",
  "required_evidence_units": null
}
```

An RQ2 exclusion must not remove or modify the RQ1 query, candidate pool or Gold. Null means requirements cannot be uniquely defined, not a zero-unit query. Historical exclusion files and their semantic reasons remain unchanged.

Future `unit_support.jsonl`:

```json
{
  "query_id": "Qxxx",
  "unit_id": "U1",
  "support_sets": [
    ["chunk_id_1"],
    ["chunk_id_2", "chunk_id_3"]
  ]
}
```

Alternative support sets are OR; chunks within a support set are AND. This future schema is documented only; no support annotation was created during the requirements freeze. Coverage/Sufficiency metrics and K must also be specified/frozen before evaluation.
