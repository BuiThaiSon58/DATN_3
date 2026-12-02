# Independent Value–Period Gold Annotation Report

- Date: 2026-11-04
- Annotator: `CODEX_PDF_ASSISTED_V1`
- Common-input SHA-256: `6312cb824c9671c6ca582c39813cd6dc978906ec1726f18fdcc9c33b3e878e74`
- Gold SHA-256 after annotation: `8430aa2fa8df82d73ea155f0b1989ac1ccddb1086f25dd635b3822460a8e7616`
- Gold source: independent PDF and raw source geometry only.
- Forbidden during annotation: extracted provenance, chunk period fields, SG-STR/Qwen predictions and query periods.

## Decision counts

| Status | Records |
|---|---:|
| EXCLUDED | 11 |
| HUMAN_APPROVED | 468 |

## Approved records by split

| Split | Approved records |
|---|---:|
| dev | 285 |
| test | 183 |

## Approved value mappings

| Period type | Value mappings |
|---|---:|
| POINT_IN_TIME | 540 |
| RANGE | 460 |

## Need-review reasons

| Reason | Records |
|---|---:|

## Interpretation

`HUMAN_APPROVED` means the value-to-column-to-period mapping and raw header evidence are uniquely traceable to the PDF source. It does not certify that OCR numeric text is correct.

`PENDING_VERIFICATION` is not a negative label. These records are excluded from official metrics until manually adjudicated.

The benchmark remains `DEVELOPMENT_UNFROZEN`; these hashes are integrity snapshots, not a final freeze lock.
