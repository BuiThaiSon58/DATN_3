# RQ2 query requirements — final human approval, merge and freeze

Freeze date: 2026-10-11. Canonical release v1. Validation: PASS.

## Population and approval

- RQ1 canonical queries: 87, unchanged.
- RQ2 eligible queries: 81; exclusions: 6; the disjoint union accounts for all 87 IDs exactly once.
- All 64 remaining AI-assisted draft requirement sets were explicitly approved by the human reviewer in the supplied finalization instruction. No AI self-approval was inferred.
- Q065 remains human-approved with two operands, RATIO operation and its PDF page-6 verification provenance.
- All 16 previously frozen eligible difficult-query requirement sets retain their semantic content, unit counts, operations and source basis.
- Exclusions: Q031, Q050, Q051, Q058, Q062, Q085, all HUMAN_APPROVED_EXCLUSION because canonical semantic ambiguity cannot be uniquely recovered. Source evidence need not be missing. Exclusions remain part of RQ1 unchanged.
- All 81 eligible requirements are HUMAN_APPROVED. No unresolved semantics, NEEDS_ESCALATION or AI_ASSISTED_DRAFT remains in canonical requirements. Historical working files retain old statuses intentionally.
- Total required evidence units, counted directly from the merged 81 records: **155**.
- Unit-type counts: {'NARRATIVE_ASSERTION': 38, 'NUMERIC_FACT': 117}.

## Authorized cleanup only

Q017: one unit unchanged. The source-review note distinguishes human-approved requirement identity from unverified OCR numerical values; the numeric inconsistency warning remains.

Q030: two units unchanged, with the same closing dates 31/03/2026 and 31/03/2025. The note preserves broken/missing-digit warnings and defers value repair/verification to a later phase; no numerical value was repaired.

Q073: one narrative assertion and LOOKUP operation unchanged. Only the misleading phrase about financial statements “trước hợp nhất” was clarified as VNM separate financial statements, as expressly authorized. No other unit wording was changed.

Exact before/after cleanup text and approval input hashes are recorded in the canonical manifest. Requirement approval does not certify numerical answers or establish candidate-to-unit support.

## Canonical release and preservation

- `data/gold/rq2/query_requirements.jsonl`: authoritative eligible query-to-requirements Gold.
- `data/gold/rq2/rq2_exclusions.jsonl`: six frozen exclusions, each with EXCLUDED eligibility and null requirements, never an empty list.
- `data/gold/rq2/manifest.json`: FROZEN status, hashes, approval provenance, counts and validation.
- Canonical records use a consistent schema; query types and operations are mapped from existing final fields without changing their semantics. Source basis and Q065 verification provenance are retained; working priority/debug fields are omitted.
- No previous draft, reviewed payload, report, manifest, escalation file or frozen history was rewritten or deleted. 120 protected files retain SHA-256, including RQ1 pools/Gold/rankings, canonical queries/chunks/PDFs and all prior RQ2 semantic/review history. RQ1 outcome files were byte-hashed only, never used to decide requirements.
- README and the artifact index can be updated as live documentation; they are not frozen historical annotation inputs. Historical counts/statuses in earlier reports remain valid for their recorded snapshots.

## Next phase — not completed by this freeze

Query requirements: COMPLETE / FROZEN. Exclusions: COMPLETE / FROZEN.

Support mapping: NOT STARTED. `unit_support.jsonl` was not created. Candidate-to-unit support annotation and pool sufficiency have not started. RQ2 evaluation and experiment have not run; no Coverage@k, Sufficiency@k, retrieval, BM25/Hard/Soft ranking or statistical tests were executed. Evaluation is not ready until support annotation and the evaluation specification are frozen.

Downstream code must read canonical Gold, not working drafts. Frozen requirements must not be changed based on RQ2 outcomes; a factual correction requires a documented new version.

## Validation

- PASS: RQ1_87_eligible_81_excluded_6
- PASS: exact_exclusions
- PASS: all_87_IDs_accounted_once_disjoint
- PASS: all_64_former_drafts_human_approved
- PASS: all_81_eligible_requirements_human_approved
- PASS: all_6_exclusions_human_approved_null_requirements
- PASS: no_draft_escalation_or_unresolved_in_canonical
- PASS: units_non_null_non_empty_unique_types_valid
- PASS: comparison_and_calculation_queries_two_operand_facts
- PASS: frozen_16_semantic_fields_and_source_basis_preserved
- PASS: Q065_two_operands_ratio_and_PDF_provenance_preserved
- PASS: all_unit_counts_IDs_types_and_operations_preserved
- PASS: only_Q073_unit_wording_changed_from_reviewed_source
- PASS: Q017_Q030_Q073_counts_1_2_1_and_warnings_preserved
- PASS: exclusion_reasons_and_basis_unchanged
- PASS: canonical_text_hash_and_RQ1_inputs_preserved
- PASS: canonical_schema_consistent
- PASS: protected_RQ1_and_frozen_RQ2_files_unchanged
- PASS: all_input_artifacts_unchanged
- PASS: no_outcome_leakage_or_retrieval_ranking_metrics_experiment
- PASS: unit_support_not_created_and_support_evaluation_not_started
- PASS: canonical_payload_readback_matches_validated_records

Semantic validation authority: Explicit supplied human approval plus exact preservation of approved operands, comparisons, enumeration/policy units and source basis. No re-annotation, derived-result unit or standalone provenance unit was introduced.

RQ2 QUERY REQUIREMENTS FINAL HUMAN APPROVAL AND FREEZE COMPLETE
