# PDF verification of 71 pages without structured table rows

## Scope and method

- **OBSERVED/PDF_VERIFIED:** all 71 pages in the relative-header contact-sheet manifest were visually inspected.
- This audit does not run chunking, create table rows, modify Gold, or execute SG-STR.
- The intended reconstruction target is the existing RQ1c `table_row` schema. No `value_index` representation is used.

## Verified result

- Pages inspected: **71**.
- Genuine table pages: **68**.
- Narrative false positives: **3**.
- Unclear pages: **0**.
- Genuine table pages requiring OCR: **46**.
- Genuine table pages with native text available: **22**.

The 68 genuine pages are not failures of temporal ontology alone. They are upstream representation failures: no structured `table_row` was emitted, so E1/E2 and the SG-STR decision rules have no RQ1c-compatible candidate to process.

## Counts by document

| Document | Audited pages | Genuine table pages | False positives |
|---|---:|---:|---:|
| `AAM_Baocaotaichinh_6T_2026_Soatxet` | 24 | 23 | 1 |
| `AAM_Baocaotaichinh_Q2_2026` | 11 | 10 | 1 |
| `AAM_Baocaotaichinh_Q4_2025` | 13 | 12 | 1 |
| `AAT_Baocaotaichinh_Q2_2025_Hopnhat` | 1 | 1 | 0 |
| `ADP_Baocaotaichinh_6T_2025_Soatxet` | 8 | 8 | 0 |
| `ADP_Baocaotaichinh_Q2_2025` | 9 | 9 | 0 |
| `ADP_Baocaotaichinh_Q2_2026` | 5 | 5 | 0 |

## Source-context requirements observed in the pre-audit

These counts describe audit signals attached to the 71 pages; a page may have more than one signal.

| Required scope | Pages/signals represented |
|---|---:|
| `CURRENT_PAGE` | 54 |
| `DOCUMENT_HEADER_OR_FIRST_PAGE` | 14 |
| `PREVIOUS_PAGE` | 3 |

## Verified false positives

| Document | PDF page | Finding |
|---|---:|---|
| `AAM_Baocaotaichinh_6T_2026_Soatxet` | 14 | Relative-period wording occurs in narrative notes, not a table header. |
| `AAM_Baocaotaichinh_Q2_2026` | 9 | Relative-period wording occurs in narrative notes, not a table header. |
| `AAM_Baocaotaichinh_Q4_2025` | 9 | Relative-period wording occurs in narrative notes, not a table header. |

## Consequence for the pipeline

1. Exclude the 3 narrative false positives from table reparse.
2. Reparse only the 68 PDF-verified table pages and emit records using the unchanged RQ1c fields (`chunk_id`, `source_file`, `source_location`, `context.table_title`, `context.row_label`, `context.values`, `context.column_headers`, `context.evidence_periods`, `statement_type`, plus `header_groups`/`composite_headers` when present).
3. Apply the supplemental relative-header resolver only after valid table geometry/rows exist. The resolver must use source/report context and C7/C8 safeguards; it must not infer from query or Gold.
4. Run schema/integrity checks, then E1, E2, C7/C8, and SG-STR on the reconstructed RQ1c-compatible candidates.

## Status labels

- **PDF_VERIFIED:** visual evidence on the source page supports the classification.
- **INFERRED:** the recommended pipeline action follows from the verified absence of structured rows.
- **UNKNOWN:** exact row yield and SG-STR accuracy after reparse remain unknown until implementation and evaluation.
