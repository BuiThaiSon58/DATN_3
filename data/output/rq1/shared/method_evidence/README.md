# Evidence exports from saved Hard/Soft rankings

Four JSONL files, each with 87 query records:

| File | Ranked evidence entries | Queries with empty evidence |
|---|---:|---:|
| `hard_gold_evidence.jsonl` | 413 | 11 |
| `soft_gold_evidence.jsonl` | 2610 | 0 |
| `hard_extracted_evidence.jsonl` | 296 | 32 |
| `soft_extracted_evidence.jsonl` | 2610 | 0 |

Entry totals count query-chunk occurrences, not unique corpus chunks. Empty Hard evidence means the saved Hard ranking is empty, not that the corpus lacks an answer.

## Reading a record

- `query_id`, `query`, `gold_query_provenance`: identify the information request.
- `saved_method_output`: the complete original Hard/Soft output record, including scores, field matches, provenance mode, required fields and, where applicable, lambda/weights or filtered candidates.
- `evidence`: ranked chunks in precisely the saved ranking order. Hard contains retained chunks only; Soft contains all 30 saved candidates. No Top-k truncation or refill is applied.
- `evidence[].saved_ranking_entry`: original per-chunk ranking entry, copied without recalculation. Use `final_rank` here for the method rank.
- `evidence[].frozen_candidate`: complete candidate from the frozen BM25 pool, with text, context, document metadata and source location. Its `rank` is the original BM25 rank, not the method rank.
- `evidence[].audit_only`: existing relevance annotation and observed/reproduced mechanism analysis. This is post-hoc audit metadata and must not be supplied as additional evidence or used to change ranking. Historical generation-time causes remain unconfirmed.
- `rq2_annotation_status=NOT_ANNOTATED`: this export supplies ranked evidence for inspection; it does not supply required-unit coverage or sufficiency labels.

To inspect Top-k later, take the first min(k, evidence_count) evidence entries, retaining short/empty Hard outputs. This access rule does not freeze an RQ2 k or metric.

## Reproduction and verification

Generator: `src/evaluation/export_method_evidence.py`. It reads saved artifacts; it does not import or execute retrieval, Hard/Soft scoring or the evaluator. It refuses to overwrite an existing export directory.

```powershell
python -B -m src.evaluation.export_method_evidence --output-dir data/output/v2/method_evidence_new
```

Choose a new output directory. `manifest.json` records source SHA-256, four JSONL output hashes, generator hash, counts and validation results. Generation checks query/pool membership, original/final ranks, base scores, Hard/Soft candidate conservation, exact round-trip preservation of saved method records and before/after hashes of protected config/data/evaluation/analysis files.

These files add a view of the existing experiment. They do not change its parameters, scores, rankings, metrics or scientific conclusions.
