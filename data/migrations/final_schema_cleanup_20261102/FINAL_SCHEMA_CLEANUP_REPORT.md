# Final persisted-schema cleanup and pool re-lock

Date: 2026-11-02  
Status: `COMPLETE_AND_FROZEN`

## Scope

This migration removes six parsing-time diagnostics from the persisted active chunk/candidate context:

- `layout_confidence`
- `geometry_confidence`
- `structure_confidence`
- `geometry_score`
- `structure_score`
- `table_quality_score`

The parser may still calculate these values internally to decide whether a table row is structurally valid. They are no longer serialized after the row has been accepted. Repository-wide consumer inspection found no downstream BM25, Hard/Soft, SG-STR, RQ2 annotation, or RQ2 evaluator read of these persisted fields.

`lexical_score` and `base_score` remain in the frozen pool because they are required ranking data.

## Changed active artifacts

| Artifact | New SHA-256 |
|---|---|
| `data/chunks/chunks.jsonl` | `8367312300443b7aaf5204d8c540be2f8bac26c768f58152c23183118efc7a84` |
| `data/corpus_versions/final_corpus_v1/chunks.jsonl` | `8367312300443b7aaf5204d8c540be2f8bac26c768f58152c23183118efc7a84` |
| `data/output/rq1/shared/v2/query_candidates_v2.jsonl` | `0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678` |
| `data/output/rq1/shared/v2/query_candidates_v2.lock.json` | `68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a` |
| `data/gold/rq1/candidate_provenance.jsonl` | `8ec3f85d255e547c2322970f89fb6c2dccc0f80090c0c7de08eec050c33a7061` |
| `data/output/rq1/shared/unique_candidates_for_provenance.jsonl` | `e17007a4e184b81cdf082ab2de31174665d428728fed8f20e5ff1b47a5d1603b` |

RQ2 Gold and annotation records contained none of the six removed fields and were not rewritten. Their main manifest was rebound to the new content-equivalent pool and lock.

## Invariants verified

- 2,383 chunks remain in the corpus.
- The pool remains 87 queries, 2,610 query–candidate pairs, and 841 unique candidate chunks.
- Query IDs, candidate membership, rank order, `lexical_score`, `base_score`, provenance semantics, Gold labels, and support annotations are unchanged.
- Active chunks and the final corpus snapshot remain identical.
- Every non-removed JSON field is semantically identical to its pre-cleanup value.
- The active lock is `LOCKED/FROZEN` and its embedded corpus/pool hashes match the files on disk.
- All 30 SG-STR baseline tests passed.
- The general script test suite ran 178 tests: 175 passed and 3 legacy-workflow tests were intentionally skipped. The current-data assertion was updated to require all seven registered inference rules, including `BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES` v1.0; there are no failures.

## Historical results

RQ1/RQ2 metrics were not recomputed because the ranking inputs and semantic payload are unchanged. Historical manifests retain their original run hashes. Current manifests add a `current_schema_binding` that points to the new lock and explicitly records `metrics_recomputed=false`.

Exact old/new hashes and machine-readable validation claims are in `manifest.json`. Exact pre-cleanup copies are under `pre_cleanup/`.
