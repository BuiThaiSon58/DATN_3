# Development research comparison

- Approved table rows: 812 across 17 PDFs.
- Gold SHA-256: `43933997805ddfcf67969e7ff023068da79532e6895cf2fbbc077aadf1ab0685`.
- Figures use pooled micro results. `metrics.csv` includes separate dev/test scores and unweighted PDF macro results.
- VPM-EM requires exact agreement for all ordered mappings in a row.
- Issuance means KEEP_VERIFIED or RECONCILE. Precision requires a nonzero issuance denominator.
- Figure 07 orders contrasts as Semantic V3 → Pre-HSV, Pre-HSV → v1.1, and v1.0 → v1.1.
- Publication gate bundles applicability verification and delayed publication. The C8 contrast compares two contracts.
- Figure 09 uses a fixed rule over extracted child/parent headers, with opening prioritized ahead of closing and explicit dates.
- Header groups are input proxies and may be affected by OCR. They are independent of predictions.
- Figure 08 is reserved for the Final matched OCR analysis.
- Figure 03 requires a comparable Gold correction history. The Development figure set reports annotation status in Figure 01.

## Overall results

| Method | PS-EM micro | VPM-EM micro | PS-EM macro by PDF | VPM-EM macro by PDF |
|---|---:|---:|---:|---:|
| Extracted | 40.15% | 40.15% | 52.54% | 52.54% |
| Rule-Based | 88.30% | 88.30% | 79.50% | 79.50% |
| Semantic V3 | 90.02% | 90.02% | 78.86% | 78.86% |
| SG-STR Pre-HSV | 90.02% | 90.02% | 78.86% | 78.86% |
| SG-STR v1.0 | 90.76% | 90.76% | 81.39% | 81.39% |
| SG-STR v1.1 | 90.02% | 90.02% | 78.86% | 78.86% |
