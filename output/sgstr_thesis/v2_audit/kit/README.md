# SG-STR Final v1 reviewer artifact

This local artifact supports score reproduction from frozen outputs. It includes the exact Gold, clean chunks, evaluator, source snapshot archives, decisions for five runnable configurations, and frozen scores. **Extracted** is the sixth configuration and uses the evaluator's original-period fields. The scope is Final v1 and includes 3,669 inference rows, 3,621 eligible rows, and 48 exclusions.

## Reproduce the reported numbers

Extract the ZIP and use a new output directory. Python 3.12.6 was used for the local replay. The evaluator and the default replay use only the Python standard library.

```text
python -B reproduce.py --out replay
```

The runner verifies the package hashes, rechecks the ordered input against the stored period set, runs the unmodified frozen evaluator, compares all 18,105 scored row objects with the frozen reference files, and checks the main aggregates for all six configurations and both metrics. It writes outputs to the new directory. `LOCAL_SCORING_REPLAY_MATCH` means that the scoring replay agrees with the frozen row-level output.

For the paired PDF bootstrap, install NumPy in the replay environment and add `--bootstrap`. The command then verifies the intervals shown in the manuscript to two decimal places.

```text
python -B reproduce.py --out replay_with_bootstrap --bootstrap
```

## Provenance and audit records

- `MANIFEST.json` lists SHA-256 hashes for every package payload file and links the projected evidence to the hash of the original trace. `frozen/PREDICTION_FREEZE_MANIFEST.json` and `audit/FINAL_GOLD_V1_FREEZE_MANIFEST.json` are exact copies of the historical manifests. Their original repository paths are retained for provenance. The package layout uses its own paths.
- Each `frozen/<method>/source_evidence.jsonl` is a **scoring projection** containing `chunk_id` and the `value_index` and `period` pairs in `e2.alignment_evidence`, in their original order. It has a distinct hash. The preparation checked the full original trace against the frozen hash before projecting it. Identical score rows verify sufficiency for scoring.
- `audit/PERIOD_REPRESENTATION_INVARIANT.json` counts consistency under the frozen evaluator's period-key normalization. Unknown or unparseable per-value periods contribute no key to the set. Equality of sets does not establish completeness or correctness of order.
- `audit/gold/EXCLUSION_ACCOUNTING.json` enumerates the 48 excluded IDs and reasons. The Gold provenance records a generic annotator role and source-verification flags. The supplementary records include documented human adjudications and do not establish an independent annotator count or inter-annotator agreement.
- `audit/adaptation/` contains the targeted post-Phase-3 source review and revision 124 rescoring record. `audit/diagnostics/` contains the locked regression criteria and decisions, the 42-region diagnostic manifest, and the disposition at each anchor.

This is a local scoring package. It contains no source PDFs or OCR caches. The replay uses the frozen PDF identity manifest to select the scoring cohort. It omits the evaluator's optional source-PDF presence check, so the replay's role label, evidence hashes, and path metadata differ from the historical run. OCR and inference reproduction, visual inspection of the source, and execution by a reviewer on a separate machine require separate verification.
