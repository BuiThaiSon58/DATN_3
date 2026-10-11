# RQ2 escalation human adjudication — v1

Review date: 2026-10-11. Scope: the five supplied human escalation decisions only.

| Query | Final status | Basis |
|---|---|---|
| Q031 | HUMAN_APPROVED_EXCLUSION | Short-term and long-term other receivables; query does not identify the intended role. |
| Q050 | HUMAN_APPROVED_EXCLUSION | Separate short-term and long-term loan rows; no intended scope can be recovered. |
| Q062 | HUMAN_APPROVED_EXCLUSION | Separate short-term and long-term warranty provisions; PERCENT_CHANGE operands depend on an unspecified role. |
| Q065 | HUMAN_APPROVED | PDF/table layout, not canonical semantics, caused the ambiguity; exactly two operands approved. |
| Q085 | HUMAN_APPROVED_EXCLUSION | Short-term prepaid balance row versus long-term roll-forward column; query does not select the role. |

## Source verification and decision authority

Human decisions are authoritative and were not revised. All four PDFs were opened; they are image-only at the relevant pages. PDF page images were rendered for visual inspection (not OCR/retrieval reruns): FPT Q1/2026 physical page 25, FPT mother Q2/2026 page 15, HPG Q2/2026 pages 6 and 27, VNM Q2/2026 pages 48 and 49. Page numbers are physical PDF pages, not printed page labels.

Q065 page 6 (printed page 5) was visually inspected. Net sales code 10 and total profit after tax code 60 were verified against the Quarter II/2026 column, distinct from the six-month columns and parent-company-only profit code 61. The consolidated statement uses VND. U1 is net sales and U2 is profit after tax. Margin = U2/U1 × 100%; the derived ratio is not a third evidence unit. No numerical answers were added. PDF/layout escalation is closed.

For Q031/Q050/Q062/Q085 the PDFs confirm multiple valid financial roles but do not identify the original intended answer. No short-term role was selected from a Gold locator, no long-term role was guessed, and no aggregate was manufactured. These queries are excluded by explicit human decision, not because source evidence is missing or retrieval/ranking failed.

## Population and remaining work

- RQ1 canonical population remains 87; all queries, texts and RQ1 artifacts remain unchanged.
- Current RQ2 exclusions: Q031, Q050, Q051, Q058, Q062, Q085 (six).
- Current RQ2 eligible population: 81.
- Original 69-query working set: 64 AI_ASSISTED_DRAFT, one HUMAN_APPROVED (Q065), four HUMAN_APPROVED_EXCLUSION; 65 non-excluded records, not 65 approved records.
- Known human-approved eligible requirements across the benchmark: 17 = 16 unchanged difficult-query approvals + Q065.
- All remaining 64 drafts still require human review. Their full records and raw JSONL lines are preserved.
- Excluded requirements are null, not an empty list or zero-unit query. Exclusion does not alter RQ1.
- Q051/Q058 original reasons and other existing fields are preserved in the reviewed exclusion set; approval metadata was added only to the new copy.
- Existing READY v1, difficult-query freeze and earlier histories remain untouched. These six output files are a new working review version, not canonical Gold and not a full requirements merge.
- Whole RQ2 Gold is NOT YET final. No canonical Gold was published; no candidate-to-unit support mapping, sufficiency, ranking, retrieval, metrics, statistical tests or experiment was run.
- The pre-existing artifact index/README and summaries describe their original snapshots and were not overwritten. This version's manifest and summary describe the new adjudication state.

## Validation

PASS: 115 protected pre-existing files retain SHA-256, including RQ1 outputs (hash-only, not used as annotation evidence), canonical queries/Gold/chunks, source PDFs and all prior RQ2 working artifacts.

- PASS: exact_five_decisions
- PASS: four_exclusions_human_approved_and_null_not_empty
- PASS: Q065_exact_two_approved_operand_units
- PASS: Q065_ratio_pdf_layout_resolved
- PASS: exact_six_exclusions
- PASS: prior_exclusion_fields_and_reasons_preserved
- PASS: other_64_records_entirely_unchanged
- PASS: working_status_counts_64_1_4
- PASS: reviewed_69_ids_order_text_and_operations_preserved
- PASS: RQ1_87_RQ2_81_excluded_6
- PASS: known_approved_eligible_17_not_81
- PASS: working_units_98
- PASS: no_canonical_final_published
- PASS: all_preexisting_protected_files_hash_unchanged
- PASS: all_authorized_inputs_unchanged
- PASS: no_retrieval_ranking_metrics_statistics_experiment_or_support_mapping
- PASS: no_method_outcome_used
- PASS: other_64_record_lines_byte_identical

RQ2 ESCALATION HUMAN ADJUDICATION COMPLETE
