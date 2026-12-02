# SG-STR relative-header extension — evaluation and RQ1c comparison

## Scope and integrity

- The extension preserves the existing RQ1c `table_row` fields and does not use `value_index`.
- Inference uses candidate/PDF geometry plus verified document reporting metadata; query and Gold are not inference inputs.
- The 3 PDF-verified narrative false positives are excluded before table reparse.
- Inference completed before Gold access. Correctness is evaluated afterward against the PDF-assisted temporal Gold for all 435 reparsed rows.

## 71-page audit outcome

| Outcome | Count |
|---|---:|
| Pages audited | 71 |
| Genuine table pages | 68 |
| Narrative false positives | 3 |
| Genuine pages emitting at least one row | 48 |
| Genuine pages still abstained at reparse | 20 |
| Page-level reparse coverage | 0.7059 |
| RQ1c-schema table rows emitted | 435 |

## SG-STR decisions on newly reparsed rows

| Decision | Count |
|---|---:|
| KEEP_VERIFIED | 0 |
| RECONCILE | 64 |
| ABSTAIN | 371 |

- Complete source-reconstruction coverage: **0.1471**.
- SG-STR abstention rate: **0.8529**.
- E1: `{"PASS": 435}`.
- E2: `{"PASS": 64, "FAIL": 371}`.
- C7 failures: **0**; C8 failures: **0**.
- Abstain reasons: `{"RELATIVE_HEADER_PREVIOUS_PERIOD_UNDEFINED": 43, "RELATIVE_HEADER_FISCAL_START_UNVERIFIED": 300, "TEMPORAL_HYPOTHESIS_INCOMPLETE": 1, "RELATIVE_HEADER_TABLE_INTERVAL_START_UNVERIFIED": 27}`.

`KEEP_VERIFIED` here means that SG-STR independently reconstructed the same period as the new source-grounded extraction. It is not a Gold correctness label.

## Gold evaluation of the SG-STR relative resolver

| Metric | Result |
|---|---:|
| Rows with a complete published mapping | 64/435 |
| Published rows fully correct | 64/64 |
| Published value mappings correct | 134/134 |
| Published row precision | 1.0000 |
| Published value precision | 1.0000 |
| Selective row coverage | 0.1471 |

The remaining 371 rows are `ABSTAIN`, primarily because the PDF source did not provide a unique opening/comparative date to the resolver or because “previous period” remained undefined. They are not counted as incorrect published corrections.

## Comparable mismatch outcomes

| Population | Initial mismatches | Corrected correctly | Reconciled wrongly | Abstained/remaining | False corrections of initially correct |
|---|---:|---:|---:|---:|---:|
| Original RQ1c | 92 | 37 | 0 | 55 | 0 / 253 |
| Independent existing-Gold benchmark | 84 | 2 | 0 | 82 | 0 / 384 |
| Independent relative-header benchmark | 435 | 64 | 0 | 371 | N/A — no initially-correct controls in this selected population |

The independent relative-header population contains only unresolved relative-header rows under the RQ1a explicit-only extraction policy. It therefore measures recovery from missing temporal provenance, but cannot by itself estimate false-correction rate on initially correct controls.

## Correctness metrics on the independent rows that already have Gold

| Metric | Before SG-STR | After SG-STR |
|---|---:|---:|
| Chunk period-set accuracy | 0.8205 | 0.8248 |
| Value-period mapping accuracy | 0.7770 | 0.7810 |
| Correct chunks | 384/468 | 386/468 |

- Initial mismatches: **84**.
- Corrected mismatches: **2**.
- False corrections: **0**.
- Corrected value mappings: **4**; harmed value mappings: **0**.

These figures use the unchanged exact RQ1c implementation on the 468 HUMAN_APPROVED records. The relative-header extension is evaluated separately so it cannot regress or overwrite the existing Gold result.

## Comparison with the original RQ1c corpus

| Population | Table rows/chunks | Initial mismatches | Corrected | False corrections | Interpretation |
|---|---:|---:|---:|---:|---|
| Original RQ1c corpus | 345 | 92 | 37 | 0 | Gold correctness evaluation |
| Independent existing-Gold benchmark | 468 | 84 | 2 | 0 | Gold correctness evaluation |
| Newly reparsed relative-header rows | 435 | 435 | 64 | 0 published wrong reconciliations | Gold evaluated after inference |

The original RQ1c correction rate is **0.4022**. It must not be directly compared with the 0.1471 selective reconstruction coverage of newly generated rows: the numerators and reference labels are different.

## Remaining limitations

- 20 PDF-verified table pages still fail conservative geometry/row validation.
- The Gold is PDF-assisted and method-independent, but these pages were used during development; this is development evaluation, not held-out test performance.
- The extension currently targets verified reporting periods and relative headers; it does not infer from filename, query, or Gold.
