# Adaptation research comparison

- Approved table rows: 2923 across 33 PDFs.
- Gold SHA-256: `7e3d45cc7d633469f94d0673be6c9b797ca6ec7dca8832863e38062bac793ca7`.
- Figures use pooled micro results. `metrics.csv` includes separate dev/test scores and unweighted PDF macro results.
- VPM-EM requires exact agreement for all ordered mappings in a row.
- Issuance means KEEP_VERIFIED or RECONCILE. Precision requires a nonzero issuance denominator.
- Figure 07 orders contrasts as Semantic V3 → Pre-HSV, Pre-HSV → v1.1, and v1.0 → v1.1.
- Publication gate bundles applicability verification and delayed publication. The C8 contrast compares two contracts.
- Figure 09 uses a fixed rule over extracted child/parent headers, with opening prioritized ahead of closing and explicit dates.
- Header groups are input proxies and may be affected by OCR. They are independent of predictions.
- Figure 08 is reserved for the Final matched OCR analysis.
- Figure 03 documents historical Adaptation Gold revisions 91 and 124.

## Overall results

| Method | PS-EM micro | VPM-EM micro | PS-EM macro by PDF | VPM-EM macro by PDF |
|---|---:|---:|---:|---:|
| Extracted | 60.08% | 60.08% | 56.73% | 56.73% |
| Rule-Based | 61.79% | 61.79% | 56.01% | 56.01% |
| Semantic V3 | 73.66% | 73.66% | 70.12% | 70.12% |
| SG-STR Pre-HSV | 73.66% | 73.66% | 70.12% | 70.12% |
| SG-STR v1.0 | 68.90% | 68.90% | 66.93% | 66.93% |
| SG-STR v1.1 | 73.14% | 73.14% | 69.73% | 69.73% |
