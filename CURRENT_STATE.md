# CURRENT_STATE.md

**Project:** Đồ án tốt nghiệp  
**Snapshot date:** 2026-10-11
**State version:** 1.8

> File này phản ánh operational state hiện tại.
> Không dùng để thay thế MASTER_CONTEXT hoặc DECISION_LOG.

---

## 1. Current Research Phase

Current phase: **RQ1a/RQ1b execution and analysis completed; RQ2 query requirements and semantic exclusions human-approved and frozen. RQ2 support mapping, metric/K specification and evaluation remain pending; repository release verification and thesis writing remain.**

- 841/841 candidate provenance and 2610/2610 relevance records are ANNOTATED.
- Gold Evidence has 87 records, 97 positive query-chunk pairs, 65 candidate-answerable queries and 22 misses.
- Hard Gold / Soft Gold / evaluation completed using pinned v2; no retrieval or chunking in that run.
- Completion means data merge/runtime checks and the recorded experiment succeeded. It does NOT mean every independent validator passed or final research sign-off.
- Standalone query validator now accepts explicitly annotated required-field subsets: 87 queries PASS, 0 warnings. The obsolete query-ID-based five-field rule was removed; no query, matcher or ranking change was made (section 23).
- Per-query diagnostics and representative cases have been inspected; 10 RQ1a figures (PNG/PDF) are available.
- Controlled RQ1b Hard/Soft Extracted outputs, combined evaluation and run manifest are complete. The run used in-memory configuration overrides and did not modify `config.py`.
- A separate post-hoc RQ1b error-analysis artifact contains unique-chunk comparison, Gold-pair impact, query transitions, representative cases and statistical tests. It was not used by retrieval or ranking. The wording/schema-finalized `rq1b_error_analysis_v2` artifact is validated and frozen at the artifact level (sections 18, 37 and 38).
- Six RQ1b error-analysis figures (PNG/PDF pairs) were generated from the validated artifact without modifying its inputs.
- RQ2 requirements v1: 81/81 eligible queries HUMAN_APPROVED, 155 evidence units, six HUMAN_APPROVED_EXCLUSION; all 87 RQ1 queries are retained unchanged. Requirements freeze does not certify OCR numerical values or establish supporting chunks.
- Canonical Gold: `data/gold/rq1/` and top-level files in `data/gold/rq2/`. RQ2 historical drafts/reviews are archived under `data/gold/rq2/audit_trail/`, which is non-canonical; `data/output/rq2/` is currently empty.
- Next: specify/annotate and freeze RQ2 unit support, finalize sufficiency/coverage rules and K before evaluation. Also review/stage and commit the coherent snapshot, perform push/fresh-clone verification, draft Results/Discussion and resolve the local dependency-environment limitation. Requirements annotation itself is no longer pending.

---

## 2. Current Thesis Direction

```text
PDF
→ OCR / document parsing
→ provenance extraction
→ provenance normalization
→ BM25 candidate generation
→ provenance-aware ranking
→ evidence sufficiency
```

Active:

```text
RQ1a
RQ1b
RQ2
```

RQ3:

```text
OPTIONAL
```

---

## 3. Current Query Dataset

Current total:

```text
87 queries
```

Current query source:

```text
data/queries/queries.jsonl
```

Last known SHA256:

```text
970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc
```

Two queries changed relative to previous frozen version:

```text
Q070
Q084
```

The other 85 queries were unchanged in the v1→v2 delta audit.

---

## 4. Q070 Current Version

Current text:

```text
Theo thuyết minh BCTC riêng giữa niên độ Q1/2025 của VNM,
chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?
```

Gold Query Provenance:

```text
company = VNM

reporting_period =
type: QUARTER
label: 2025-Q1
start: 2025-01-01
end: 2025-03-31

evidence_periods = []

scope = SEPARATE
statement_type = NOTES
```

Current required_fields:

```text
company
reporting_period
scope
statement_type
```

Reason:

```text
Q1/2025 identifies the source report.
The accounting-policy fact itself is not period-specific.
```

---

## 5. Q084 Current Version

Current text:

```text
Theo thuyết minh BCTC hợp nhất giữa niên độ Q2/2026 của VNM,
chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?
```

Gold Query Provenance:

```text
company = VNM

reporting_period =
type: QUARTER
label: 2026-Q2
start: 2026-04-01
end: 2026-06-30

evidence_periods = []

scope = CONSOLIDATED
statement_type = NOTES
```

Current required_fields:

```text
company
reporting_period
scope
statement_type
```

Reason:

```text
Q2/2026 identifies the source report.
The inventory-policy fact itself is not period-specific.
```

---

## 6. Candidate Pool v1 — Historical

Historical pool:

```text
Queries: 87
Candidates/query: 30
Total pairs: 2610
Unique chunks: 842
```

File:

```text
data/output/rq1/shared/v1/query_candidates.jsonl
```

Historical SHA256:

```text
2b26508cbbdfc5510e82042c685a4b0d0bdfbfc1826ad004c9a5f13ce8cb8ca5
```

Historical lock:

```text
data/output/rq1/shared/v1/query_candidates.lock.json
```

Historical lock SHA256:

```text
d809c9cd7c9f60a21f3fbeacfed08d1146e634a823a6d395e95ba5217f938e5c
```

This pool is no longer the final benchmark because Q070/Q084 query text changed.

---

## 7. Candidate Pool v2 - Active Runtime Benchmark

Version: `rq1a_pool_v2_q070_q084_semantic_fix`.

```text
Queries: 87
Candidates/query: 30
Total query-candidate pairs: 2610
Unique candidate chunks: 841
Duplicate query/candidate pairs: 0
```

Pool: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`

SHA256:
```text
52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f
```

Lock: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`

SHA256:
```text
3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be
```

Both hashes are pinned in current config. Pool/lock are frozen artifacts used by the completed v2 run. This is distinct from full validator/reproducibility sign-off.

Historical initial-v2 hashes, BEFORE the user-approved embedded query metadata correction:
- pool: `4a10993d03d2f943660a6c60a6e86ba805e8018231ff9d38745a9ae48124726b`
- lock: `216c24dc779d78887f4a995b73507a9232e0f5f66e52f67ff34f4e93dce42d9e`

Only Q070/Q084 were retrieved again; the other 85 query candidate lists were copied unchanged.

| Query | Retained pairs | Added pairs | Removed pairs |
|---|---:|---:|---:|
| Q070 | 19 | 11 | 11 |
| Q084 | 20 | 10 | 10 |

Global pair delta: 2589 retained, 21 added, 21 removed. Global chunk delta: 838 retained, 3 introduced, 4 removed. Rank changes of retained candidates are not new pairs.

`migration_status=READY_FOR_DELTA_AUDIT`, `annotation_migrated=false` and `benchmark_ready_for_experiments=false` inside the migration lock are historical creation-time fields, not updated completion facts. Do not overwrite these artifacts during context maintenance; read current completion state and actual annotation files separately.

---

## 8. Candidate Gold Provenance Migration - Completed

Canonical: `data/gold/rq1/candidate_provenance.jsonl`.
Current SHA256:
```text
772a8449450307dfb64cafeb75f1638688a52ce889aeb34d2b8ddb7ef6156085
```

Verified current state: **841 unique records, 841 ANNOTATED; 0 UNANNOTATED / NEEDS_REVIEW / NEED_FIX / NEEDS_PDF_CHECK status records.** Status completeness is not proof of a fresh exhaustive PDF audit.

Historical v1: 842 records, 842 ANNOTATED; hash `8378f5505cc0a3b747c0e0c156d99c0e27ba991381763d7b220f9992ab9aafae`.
Migration reused 838 intrinsic provenance annotations after source checks and added three newly reviewed records:

```text
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0019_text_003
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0027_text_005
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0030_text_001
```

Four obsolete active records were removed from active membership, not erased from backups. `appears_in_queries` was synchronized to v2. Canonical source fields and pool candidate machine provenance were preserved.

---

## 9. Accepted Gold Provenance for the 3 New Chunks

### Chunk 1

```text
chunk_id:
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0019_text_003

company = VNM
reporting_period = 2025-Q1
evidence_periods = []
scope = SEPARATE
statement_type = NOTES
```

Observed content is accounting-policy narrative related to investment accounting.

No evidence period is required from the narrative itself.

### Chunk 2

```text
chunk_id:
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0027_text_005

company = VNM
reporting_period = 2026-Q2
evidence_periods = []
scope = CONSOLIDATED
statement_type = NOTES
```

Observed content is investment impairment/accounting-policy narrative.

### Chunk 3

```text
chunk_id:
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0030_text_001

company = VNM
reporting_period = 2026-Q2
evidence_periods = []
scope = CONSOLIDATED
statement_type = NOTES
```

Observed content concerns trademark accounting/amortization policy.

The “3 years” mentioned in the policy is a useful-life parameter, not an evidence period.

These annotations were supplied/reviewed by the user, accepted against schema and chunk content, and merged into the canonical file. All three are ANNOTATED; no source text or machine context was changed.

---

## 10. Relevance Migration - Completed

Canonical: `data/gold/rq1/candidate_annotations.jsonl`.
Current SHA256:
```text
d28e61c623a8920ca6d9c9e742f148d8afa436c5e2c6b0133ac7704a615cf05c
```

Verified: 2610 unique query-chunk pairs, all ANNOTATED, exact v2 membership; 97 positive pairs and 2513 negative pairs. 65 queries have at least one positive and 22 have none in the pool.

- 2550 annotations retained for unchanged queries.
- All 60 Q070/Q084 pairs were reviewed and imported: 2 positive, 58 negative.
- Retained candidate IDs alone were not accepted as relevance reuse for changed queries.

Historical v1: 2610 ANNOTATED, 97 positive pairs, 64 answerable queries / 23 misses. Old hash: `cec91f5087813eac6732dcc4585d8b9faa3714ad1092584f4c014393dc7cadcc`.

All 60 temporary records were completed and canonical import verified. The temporary files were deleted during the 2026-09-16 cleanup after comparison with canonical records (section 35). This is not a claim that the changes have been committed to Git.

---

## 11. Current Q070 Review Result

Session review identified the direct answer candidate as:

```text
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_001
```

BM25 rank in v2:

```text
3
```

Content includes section:

```text
5. Hàng tồn kho
```

and describes:

```text
lower of cost and net realizable value
weighted-average cost
costs to bring inventory to present location/condition
```

Current review conclusion:

```text
confirmed relevance = 1
```

The other reviewed Top-30 candidates were considered non-direct-answer candidates.

Canonical file import: VERIFIED. The other 29 candidates for this query are relevance=0; Git commit status is separate.

---

## 12. Current Q084 Review Result

Session review identified the direct answer candidate as:

```text
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_003
```

BM25 rank in v2:

```text
22
```

Content includes section:

```text
6. Hàng tồn kho
```

and describes:

```text
lower of cost and net realizable value
weighted-average cost
```

Current review conclusion:

```text
confirmed relevance = 1
```

The other reviewed Top-30 candidates were considered non-direct-answer candidates.

Canonical file import: VERIFIED. The other 29 candidates for this query are relevance=0; Git commit status is separate.

---

## 13. Current Annotation Rules

Active:

1. Candidate Gold Provenance is intrinsic to `chunk_id`.
2. Do not query-condition Candidate Gold Provenance.
3. Relevance is pair-specific `(query_id, chunk_id)`.
4. `appears_in_queries` is audit metadata only.
5. Frozen pool is authoritative query ↔ candidate mapping.
6. Provenance can be reused only when source/content identity is unchanged.
7. Relevance can be reused only when query semantics and candidate content are unchanged.
8. Machine-extracted provenance must not be repaired using Gold.
9. PDF is requested only when text/layout is insufficient.
10. `NOTES` does not imply `evidence_periods=[]`.
11. `evidence_periods` is required only when temporal identity matters to the answer fact.
12. report period may identify the source without becoming evidence period.
13. POINT_IN_TIME ≠ RANGE.
14. Financial value requires row + column + value identity.

---

## 14. Current Retrieval Design

Current first-stage retriever:

```text
BM25
```

Current Top-N:

```text
30
```

Last audited BM25 parameters:

```text
k1 = 1.5
b = 0.75
```

Searchable content includes:

```text
text
row_label
table_title
section
```

Current controlled flow:

```text
BM25 Top-30
→ freeze
→ baseline / Hard / Soft
```

Dense/Hybrid:

```text
NOT ACTIVE in current RQ1 benchmark
```

---

## 15. Retrieval Invalidation Rule

If changed:

```text
query text
corpus
searchable content
tokenizer
BM25 configuration
```

then:

```text
reretrieve / build compatible candidate pool
```

If only changed:

```text
Gold Query Provenance
required_fields
annotation metadata
```

then:

```text
no BM25 reretrieval required
```

Metadata sync does not justify changing candidate IDs/ranks/scores.

---

## 16. Current RQ1a Status - v2 Run Completed

Systems: BM25 frozen baseline, Hard Gold, Soft Gold.
Hard: all required matches equal 1, no fallback, preserves relative BM25 order.
Soft: min-max BM25 plus weighted provenance score; lambda=0.5; five configured weights=1.0, averaging only required fields. Confidence is not used.

Verified run:
```text
queries: 87
input pairs: 2610
Hard kept: 413
Soft ranked: 2610
same-information check: PASS
chunking/retrieval executed during this run: NO
Gold provenance/relevance unchanged by run: YES
historical v1 outputs preserved: YES
```

Output files:
```text
data/output/rq1/rq1a/v2/hard_filtering_gold.jsonl
data/output/rq1/rq1a/v2/soft_reranking_gold.jsonl
data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json
data/output/rq1/rq1a/v2/evaluation/per_query_metrics.jsonl
data/output/rq1/rq1a/v2/evaluation/hard_diagnostics.json
data/output/rq1/rq1a/v2/evaluation/soft_diagnostics.json
```

Observed filesystem mtimes (local Asia/Saigon): Hard 2026-09-15 21:58:38; Soft 21:58:38; evaluation 21:58:40. These are mtimes, not a full run manifest.

### All queries - 87

| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.425990132727 | 0.369568321836 | 0.356321839080 | 0.528735632184 | 0.440613026820 |
| Hard Gold | 0.674233716475 | 0.671566279879 | 0.632183908046 | 0.735632183908 | 0.724137931034 |
| Soft Gold | 0.559966661691 | 0.550697746376 | 0.459770114943 | 0.712643678161 | 0.664750957854 |

### Candidate-conditional - fixed subset of 65

| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.570171408419 | 0.494652984612 | 0.476923076923 | 0.707692307692 | 0.589743589744 |
| Hard Gold | 0.902435897436 | 0.898865636146 | 0.846153846154 | 0.984615384615 | 0.969230769231 |
| Soft Gold | 0.749493839494 | 0.737087752842 | 0.615384615385 | 0.953846153846 | 0.889743589744 |

Source: actual `data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json`. These are observed Gold-mode results, not statistical superiority or extracted-mode robustness evidence. `metric_degradation={}` because extracted runs were not included. Comparing v1 and v2 is not a controlled matcher ablation: query/pool/annotation versions changed.

---

## 17. Historical RQ1a Metrics — STALE

The following results are historical and must not be used as final thesis results.

### All 87 — historical pre-v2

```text
BM25
MRR       0.424509812281
nDCG@5    0.366856461176
Hit@1     0.356321839080
Hit@5     0.528735632184
Recall@5  0.434865900383
```

```text
Hard Gold
MRR       0.637452107280
nDCG@5    0.632636937267
Hit@1     0.597701149425
Hit@5     0.689655172414
Recall@5  0.678160919540
```

```text
Soft Gold
MRR       0.549703935911
nDCG@5    0.544074727117
Hit@1     0.448275862069
Hit@5     0.712643678161
Recall@5  0.664750957854
```

Historical candidate-conditional query count:

```text
64
```

Historical candidate misses:

```text
23
```

These are historical v1 counts only. Recomputed v2 counts are 65 answerable / 22 misses (section 16); do not mix the subsets.

---

## 18. Current RQ1b Status

RQ1b reuses:

```text
same queries
same frozen Top-30
same Gold relevance
same Gold Evidence
same required_fields
same matcher
same lambda / weights
```

Only difference:

```text
Candidate Provenance:
Gold → Extracted
```

Extracted provenance construction:

```text
IMPLEMENTED
```

Current sources:

```text
company
← document_metadata

reporting_period
← reporting_period_detail / metadata

scope
← document_metadata

evidence_periods
← context.evidence_periods

statement_type
← context.statement_type
```

Rules:

```text
no Gold fallback
no manual repair using Gold
```

Confidence:

```text
NOT USED in current Soft scoring
```

Status:

```text
Final Hard Extracted run: COMPLETE
Final Soft Extracted run: COMPLETE
Combined RQ1b evaluation: COMPLETE
RQ1b run manifest: COMPLETE
Deterministic error-analysis artifact: COMPLETE; WORDING/SCHEMA-FINALIZED V2
Paired statistical tests: COMPLETE; FINAL REPORTING LABELS VALIDATED
Thesis Results/Discussion: NOT YET DRAFTED
```

Current RQ1b paths:

```text
data/output/rq1/rq1b/v2/hard_filtering_extracted.jsonl
data/output/rq1/rq1b/v2/soft_reranking_extracted.jsonl
data/output/rq1/rq1b/v2/evaluation/
data/output/rq1/rq1b/v2/rq1b_run_manifest.json
data/output/rq1/rq1b/v2/error_analysis/
```

Controlled-run validation:

```text
87 queries
2610 frozen query-candidate pairs
841 unique chunks
65 candidate-answerable queries
22 candidate-miss queries
97 Gold pairs in the frozen pool
retrieval executed: false
preprocessing executed: false
canonical inputs unchanged: true
```

Candidate-conditional Gold-to-Extracted absolute degradation:

| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| Hard | 0.295512820513 | 0.396765734577 | 0.276923076923 | 0.307692307692 | 0.461538461538 |
| Soft | 0.034853479853 | 0.053058537402 | 0.030769230769 | 0.030769230769 | 0.058974358974 |

Error-analysis state:

```text
341/841 unique chunks have a semantic Gold-Extracted mismatch
322 evidence_periods mismatches
34 statement_type mismatches
15 chunks overlap both fields
48/97 Gold pairs filtered by Hard Extracted
21 queries lose all Gold under Hard Extracted
22 unique chunks form the priority all-Gold-lost review set
22/22 priority chunks reviewed from existing Gold/source evidence and current-code trace
historical generation-time cause fully established: false
```

Statistical-testing policy/results:

- View: the fixed 65-query candidate-conditional subset.
- Hit@1/Hit@5: two-sided exact McNemar.
- RR, nDCG@5 and Recall@5: two-sided Monte Carlo paired permutation, 20,000 resamples.
- Unadjusted 95% paired bootstrap confidence intervals: 20,000 resamples. The canonical JSON key is `unadjusted_paired_bootstrap_95_ci_mean_difference`.
- Primary and secondary comparison families were defined for this post-hoc analysis. Holm correction is applied separately within each family; significance claims use Holm-adjusted p-values.
- Primary Hard Gold vs Hard Extracted: all five metrics remain significant after Holm correction.
- Primary Soft Gold vs Soft Extracted: nDCG@5 remains significant after Holm correction; RR, Hit@1, Hit@5 and Recall@5 do not.
- Secondary Hard Extracted vs Soft Extracted: nDCG@5, Hit@5 and Recall@5 remain significant after Holm; RR and Hit@1 do not.
- Statistical significance does not establish practical importance, external generalizability or evidence sufficiency.

Current reporting rule: distinguish an observed or current-implementation-reproduced failure mechanism from a historical generation-time cause. The finalized artifact uses `mechanism_status`, `mechanism_items`, `observed_or_reproduced_mechanism_label_counts_overlapping`, `historical_generation_cause_confirmed=false` and `historical_generation_cause_fully_established=false`. Do not claim that the original extraction failed through a specific historical code branch without a contemporaneous generation-time trace or log.

---

## 19. Current RQ2 Status

Stable goal:

```text
evaluate whether retrieved evidence set
is sufficient to support the full query
```

Stable distinction:

```text
relevance ≠ sufficiency
```

Requirements representation is now frozen; downstream support/evaluation is not:

```text
query
→ required evidence units
→ unit support mapping (NOT STARTED)
→ Top-k evidence coverage (NOT IMPLEMENTED / NOT RUN)
→ sufficient / insufficient
```

Potential metrics, not yet frozen with operational rules or K:

```text
Sufficiency@k
Evidence-unit Coverage@k
```

Status:

```text
High-level RQ2 objective: STABLE
Query requirements schema/data: COMPLETE / FROZEN v1
Eligible requirements: 81 HUMAN_APPROVED / 155 units
Semantic exclusions: 6 HUMAN_APPROVED_EXCLUSION
Canonical RQ1 population: 87, unchanged
Open escalation / unresolved requirements / canonical drafts: 0 / 0 / 0
Unit-support Gold: NOT STARTED
Full sufficiency annotation: NOT FINAL (support mapping absent)
Exact coverage/sufficiency rules and K: NOT FINAL
Set-level evaluator / RQ2 experiment: NOT STARTED
Evaluation ready: false
```

Canonical files: `data/gold/rq2/query_requirements.jsonl`, `data/gold/rq2/rq2_exclusions.jsonl`, `data/gold/rq2/manifest.json`. Exclusions are Q031, Q050, Q051, Q058, Q062, Q085 and apply only to RQ2. `required_evidence_units=null` denotes an excluded query with ambiguous requirements, not a zero-unit eligible query.

`unit_support.jsonl` does not exist. Requirements/source citations do not constitute candidate-to-unit support labels. Frozen requirements must not be revised based on future RQ2 outcomes; factual corrections require a documented new version. D023 records the requirements freeze; T003 remains tentative only for the remaining support/evaluation operationalization.

Historical files may still say AI_ASSISTED_DRAFT or NEEDS_ESCALATION; current authority is canonical Gold, not old statuses. Use `data/gold/rq2/audit_trail/current_artifact_index.json` and relocation manifests to locate history (sections 40-41, D024). Archive files are not experimental Gold even though they reside beneath `data/gold/`.

---

## 20. P001 - Three New Gold Provenance Records - RESOLVED

All three user-reviewed annotations were validated against record content/schema and merged into canonical provenance. Evidence periods=[], statement_type=NOTES. Statement source is PARAGRAPH_TEXT for p0019_text_003 and p0027_text_005, SECTION_TITLE for p0030_text_001.

Correction audit for each of the three full IDs in section 8:
- `gold_provenance.evidence_periods`: null -> []; non-temporal accounting-policy narrative.
- `gold_provenance.statement_type`: null -> NOTES; paragraph/notes heading supports source section.
- matching provenance_source fields: null -> PARAGRAPH_TEXT / SECTION_TITLE as above.
- annotation_status: NEEDS_REVIEW in temp (UNANNOTATED in canonical before merge) -> ANNOTATED.
- company/reporting_period/scope: retained from document metadata.
- PDF needed: NO for these supplied chunks; no claim of new PDF verification.

The correction was accepted by the user and completed; source text/context/document_metadata remain unchanged.

---

## 21. P002 - 60 Relevance Reviews - RESOLVED

Q070 30/30 and Q084 30/30 are now ANNOTATED in canonical relevance. Each query has one confirmed positive. The 60 records were joined by `(query_id, chunk_id)` and checked against new Top-30 membership. No labels were inferred from provenance compatibility.

---

## 22. P003 - Embedded Query Provenance - Corrected; Cause Clarified

The initial v2 embedded RANGE values were NOT proven stale copies: fresh production extraction from the new Q070/Q084 texts produced the same ranges. The parser conflated report-identifying quarter with evidence period.

User-approved correction (PDF needed NO; based on explicit query semantics):
```text
Q070 query_provenance.evidence_periods:
RANGE 2025-Q1 -> []
Q084 query_provenance.evidence_periods:
RANGE 2026-Q2 -> []
```

Only those embedded fields were edited, then the three v2 pool-hash fields in its lock were re-pinned. Candidate IDs, list order, ranks, scores and machine provenance were not changed. Current hashes are in section 7.

Hard/Soft runtime reads Gold Query Provenance and required_fields from `queries.jsonl`; pool v2 query records have no required_fields field. Both queries require company/reporting_period/scope/statement_type only.

The query extractor itself was NOT fixed and still emits RANGE for these texts. Do not treat corrected embedded query metadata as original extraction output or apply this correction to candidate extracted provenance.

---

## 23. P004 - Validator Conflict - RESOLVED

Read-only execution of `src.rq1a.query_validation.validate_queries` against current queries returned FAIL on 2026-09-15:
- Q070: Q025-Q089 must contain all five required fields in canonical order.
- Q084: same error.
- parse/schema/provenance errors: none in that validation result.

Historical cause: `_validate_required_fields` hard-coded the five-field rule for Q025-Q089. Runtime already accepted explicit non-empty valid four-field requirements and did not invoke the full standalone validator in `main.py`.

Completed correction in `src/rq1a/query_validation.py`: removed the fixed five-field/canonical-order rule and its unused constant. Validate a non-empty list of unique, allowed field names with valid corresponding provenance values; required evidence_periods cannot be empty. The existing full provenance schema/date checks remain. No query-ID exception, automatic field selection or semantic inference was introduced. Whether a temporal constraint is appropriate remains an annotation responsibility under D018, not something inferred by this validator.

Latest read-only validation, confirmed 2026-09-17: **87 queries PASS, 0 warnings**. Regression probes accepted valid subsets and rejected empty lists, duplicates, unknown names, invalid containers/elements and empty/null required values. Input records were not mutated. Q070/Q084 remain unchanged with four required fields.

This fixes an independent validation inconsistency, not the ranking algorithm. Frozen pool, queries, annotations, config, matcher, Hard/Soft and saved evaluation results were unchanged. No experiment rerun was needed or performed for this fix. PASS for these checks is not full reproducibility/research sign-off.

---

## 24. P005 - Gold Evidence v2 - RESOLVED

Canonical: `data/gold/rq1/gold_evidence.jsonl`.
SHA256:
```text
15776e8fc4d771f2551b5ce215a39ae682c8619daef18bf0743f277d6af4b9bc
```

87 records with exactly `query_id` and `gold_evidence`. Derived/checked from completed v2 relevance, 97 positive pairs, 65 queries with non-empty Gold, 22 empty.

During migration Q070/Q084 were temporarily absent from active Gold Evidence to force evaluator rejection while relevance was pending. After review both records were restored using confirmed positive IDs, not by copying empty temporary placeholders. All other 85 query records were retained.

Historical pre-v2 hash: `02808313d3d34418c60d5fe486d0ced269f406e67103b2e3aa0d0946067fb90e`.

---

## 25. Current Known Problem P006 — Pool-level Gold Evidence

Current Gold Evidence methodology derives Gold from relevant candidates in frozen Top-30.

Therefore:

```text
candidate miss
```

means:

```text
no annotated relevant evidence in the frozen Top-30
```

It must not automatically be interpreted as:

```text
corpus-level retrieval recall failure
```

without an independent exhaustive corpus-level Gold set.

---

## 26. P007 - Reproducibility Snapshot - OPEN

Current read-only Git check:
```text
HEAD: 6ee91f41343c695b1941c77ca65b2b063895101c
worktree: DIRTY
```

The older `ed09609815ba69c70b93eb424f55e27a2115baad` belongs to a previous audit.
On 2026-09-17, Git reports modified CURRENT_STATE, DECISION_LOG, config, canonical Gold, queries, requirements.txt and src/rq1a/query_validation.py; .gitattributes, .gitignore, v2 pool/lock/output, migration backup directories, audit output and plot_evaluation.py are untracked. Temporary annotation files and three one-shot migration scripts have been removed (section 35). This context update changes CURRENT_STATE only; the existing DECISION_LOG worktree change predates it. No changes are staged; current snapshot has not been committed/pushed by the assistant. Remote freshness/push access: NOT VERIFIED.

No complete run manifest binding code/worktree, config, query/pool/annotation hashes and outputs was found for the completed v2 Gold experiment. Migration manifests are not experiment run manifests. Mtimes do not establish historical code identity.

Required future run provenance: Git commit/worktree diff, query/pool/lock/Gold hashes, config, TOP_N, lambda/weights, timestamp, output hashes. Existing input hashes are recorded in section 32 but must not be presented as an automatically captured run-time manifest.

Parent v1 lock lacked retriever code hashes. Migration verified corpus hash, query retrieval fingerprint, BM25 settings and pinned the audited current implementation. Exact historical implementation identity remains unproven. OLD_QUERIES full-file hash differs from old lock's full query hash although query ID/text/order fingerprint matches; manifest records this limitation.

---

## 27. Current Work Unit

Completed: v2 migration/delta audit; 60 relevance reviews; 3 new Gold provenance annotations; canonical merge; embedded query correction/re-pin; v2 config selection; Hard Gold/Soft Gold/evaluation.

Also completed: read-only implementation/output audit, per-query diagnostic analysis, RQ1a and RQ1b evaluation visualization, scoped cleanup, standalone validator repair, RQ1b wording/schema finalization and Git/dependency housekeeping. Current: preserve and review the coherent snapshot, commit/push it, verify a fresh clone and draft the final Results/Discussion narrative. Do not restart annotation, BM25, Hard/Soft or evaluation merely because older artifacts report them as pending.

Also completed on 2026-10-11: RQ2 final human approval/requirements merge/freeze, archival relocation and RQ1 Gold path organization (sections 40-41).

Next: specify and annotate RQ2 supporting chunk sets, freeze support/coverage rules and K, then implement set-level evaluation on existing frozen rankings. Review/commit/push and fresh-clone verification are still not claimed complete.

---

## 28. Validation / Freeze Acceptance Status

```text
queries / candidates per query / pairs = 87 / 30 / 2610
unique candidate chunks                = 841
Gold provenance complete               = 841 ANNOTATED
relevance complete                     = 2610 ANNOTATED
Gold Evidence records                  = 87
query IDs/text/order vs v2 pool         = MATCH
candidate/annotation coverage          = MATCH
duplicate pairs/chunk IDs              = 0
Q070/Q084 embedded evidence_periods    = []
Q070/Q084 required_fields               = 4
pool/lock SHA pins                       = MATCH
runtime matching/evaluation validation  = PASS
same-information                        = PASS
standalone query validator              = PASS, 87 queries / 0 warnings (section 23)
RQ1b experiment run manifest            = COMPLETE
final error-analysis manifest            = COMPLETE (`rq1b_error_analysis_v2`)
full release/fresh-clone reproducibility = NOT YET VERIFIED
RQ2 eligible requirements/exclusions    = FROZEN, 81 / 6
RQ2 required evidence units             = 155
RQ2 support mapping/evaluation          = NOT STARTED / NOT STARTED
```

Only Q070/Q084 embedded provenance was manually synchronized; do not claim every embedded machine query provenance equals Gold query provenance. Gold/Extracted distinctions remain intact at candidate level. Schema/coverage checks are not an exhaustive new temporal-semantic/PDF audit of all 841 chunks.

---

## 29. Current TODO

### Validation / reproducibility

1. Standalone validator conflict with D018 is RESOLVED. Reconcile local OpenCV installation with requirements before claiming environment reproducibility; do not change dataset/matcher or rerun v2 evaluation for this validator-only fix.
2. Preserve current code/worktree/config/input/output snapshot with a complete run manifest; verify commit/push rather than assume.
3. Reconcile stale auxiliary metadata deliberately: initial delta audit, sync manifest, creation-time v2 lock flags and unique-candidate preparation file. Do not use those as current authoritative annotation state. Temporary Gold Evidence placeholders were deleted on 2026-09-16, not imported into canonical Gold.
4. Complete/report any outstanding whole-dataset temporal audit separately; current ANNOTATED counts do not certify exhaustive semantic review.

### RQ1a

5. Consolidate the completed v2 per-query/Hard/Soft audit and figures into the thesis. Gold run, both evaluation views and initial diagnostic analysis are complete (sections 33-34).
6. Statistical significance tests have not been established by this run; do not claim significance.
7. Do NOT rerun BM25: baseline is frozen v2 rank. Re-running main overwrites v2 ranking/evaluation outputs; snapshot first when needed.

### RQ1b

8. Hard Extracted / Soft Extracted, combined evaluation, degradation analysis and paired tests are complete. Do not rerun them for presentation-only corrections.
9. RQ1b wording/schema finalization is COMPLETE: post-hoc family wording, canonical unadjusted paired-bootstrap CI metadata and mechanism terminology are frozen in `rq1b_error_analysis_v2`.
10. Scientific counts, metrics, CIs, p-values and Holm significance decisions were verified unchanged; no retrieval, ranking or combined evaluation was rerun.
11. Commit/push the coherent RQ1b snapshot, perform fresh-clone verification and draft Results/Discussion.

### RQ2

13. Requirements/exclusions are COMPLETE / FROZEN. Finalize support-annotation guidelines, set-level coverage/sufficiency rules and primary/secondary K; do not re-annotate approved requirements based on results.
14. Annotate supporting chunk sets for the frozen 81-query requirements, validate and human-freeze `unit_support.jsonl`; do not treat existing source locators or RQ1 relevance as support labels.
15. Only after support Gold and the evaluation specification are ready, implement the set-level evaluator and run RQ2 downstream on frozen rankings. No retrieval/ranking rerun is implied.

---

## 30. Last Session Delta

### 2026-09-14 to 2026-09-15

- Clarified final RQ1 controlled design.
- Confirmed BM25 Top-30 as current candidate pool.
- Confirmed candidate provenance is intrinsic and relevance is pair-specific.
- Confirmed RQ1b uses the same pool and changes only Candidate Provenance Gold → Extracted.
- Confirmed Extracted Provenance must not be repaired using Gold.
- Confirmed current Soft does not use provenance confidence.
- Corrected Q070 temporal semantics.
- Corrected Q084 temporal semantics.
- Removed applicability wording from Q070/Q084.
- Set Q070/Q084 `evidence_periods=[]`.
- Set Q070/Q084 to four required provenance fields.
- Generated/audited candidate pool v2.
- Pool v2:
  - 87 queries;
  - 2610 pairs;
  - 841 unique chunks;
  - 838 provenance records safely reusable;
  - 3 new provenance annotations required;
  - 2550 relevance pairs safely reusable;
  - 60 pairs require query-version review.
- Reviewed Q070 Top-30 and identified `p0020_text_001` as the direct answer candidate.
- Reviewed Q084 Top-30 and identified `p0028_text_003` as the direct answer candidate.
- Initially described embedded Q070/Q084 query provenance as stale; later source inspection established fresh parser output with incorrect temporal semantics (section 22).
- Confirmed stale metadata does not by itself require reretrieval.
- Clarified RQ2 contribution as evidence-set sufficiency evaluation.
- Kept exact evidence-unit operationalization tentative.
- Revised contribution framing away from confidence-aware novelty claims.

---

### Completion delta - 2026-09-15

- Created three scoped temp files: 60 relevance pairs, 36 unique provenance records and 2 pending Gold Evidence placeholders.
- Accepted the user's three new provenance annotations; all 36 temporary provenance records now ANNOTATED.
- Imported all 60 user-completed relevance records (2 positive/58 negative); reused 2550 existing records.
- Canonical provenance now 841/841 ANNOTATED; canonical relevance 2610/2610 ANNOTATED.
- Rebuilt canonical Gold Evidence for 87 queries: 97 positive pairs, 65 answerable/22 misses.
- Preserved pre-merge Gold files under `data/migrations/finalize_gold_q070_q084/`; earlier v1 snapshots remain under `data/migrations/sync_gold_to_pool_v2/`.
- User explicitly corrected only embedded evidence_periods for Q070/Q084 to []; v2 lock hashes updated, candidate rankings and machine provenance preserved.
- Switched config pool/lock/pins and output paths to v2. Gold-only frozen run completed with Hard keeping 413 and Soft ranking 2610; same-information PASS.
- Verified protected input and historical output hashes unchanged by the run. No BM25/chunking or extracted-mode experiment executed.
- Rechecked standalone validator: still two required-field errors. Current HEAD/worktree and exact hashes recorded; full run manifest is still missing.

---

### Latest maintenance delta - verified 2026-09-17

- Fixed standalone required_fields validation under the existing D018 rule; 87 queries PASS, 0 warnings.
- Added .gitattributes and .gitignore, and declared matplotlib>=3.10,<4 in requirements.txt.
- Rechecked 52 active Python files, dataset joins/ranks/hashes and saved evaluation/ranking consistency. No main.py run, retrieval, Gold overwrite or evaluation rewrite.
- Identified local OpenCV dependency mismatch; environment unchanged. Commit/push and complete run manifest remain pending. See section 36 for scope and limitations.

---

## 31. Update Checklist

```text
[x] 3 new provenance records merged into canonical file (not a Git commit claim)
[x] Q070 30/30 relevance merged
[x] Q084 30/30 relevance merged
[x] embedded query_provenance corrected and v2 lock re-pinned
[x] standalone validator fixed and current query set passes
[x] Gold Evidence v2 rebuilt from completed relevance
[x] runtime/coverage/evaluator checks passed
[x] performed query/runtime/evaluator consistency checks passed
[ ] full environment/reproducibility acceptance completed
[x] current pool, lock and annotation hashes recorded
[x] complete RQ1b experiment run manifest created
[x] RQ1a v2 Gold execution/evaluation complete
[x] read-only implementation/output consistency audit completed
[x] evaluation plotting script and 10 PNG/PDF figure pairs created
[x] scoped temporary-file/one-shot-script cleanup completed
[ ] final reproducibility/research sign-off
[x] RQ1b execution complete
[x] RQ1b error-analysis artifact wording/schema final-frozen (`rq1b_error_analysis_v2`)
[x] paired RQ1b statistical tests completed
[x] six RQ1b error-analysis PNG/PDF figure pairs generated and visually checked
[ ] RQ1b Results/Discussion drafted
[x] RQ2 query requirements/exclusions frozen
[ ] RQ2 support Gold, metric rules and K frozen
```

Do not infer completion from planned work or conflate annotation file updates with Git commits.

---

## 32. Current Files, Schema and Source-of-Truth Notes

### Active paths and runtime

- queries / Gold Query Provenance / required_fields: `data/queries/queries.jsonl`.
- frozen pool and candidate machine snapshots: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`.
- frozen lock: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`.
- Gold Candidate Provenance: `data/gold/rq1/candidate_provenance.jsonl`.
- query-specific relevance: `data/gold/rq1/candidate_annotations.jsonl`.
- RQ1 evaluator Gold: `data/gold/rq1/gold_evidence.jsonl` (not query-file placeholders).
- RQ2 authoritative requirements/exclusions: `data/gold/rq2/query_requirements.jsonl` and `data/gold/rq2/rq2_exclusions.jsonl`; release metadata: `data/gold/rq2/manifest.json`.
- RQ2 non-canonical audit history: `data/gold/rq2/audit_trail/`. `data/output/rq2/` is currently empty; do not recursively load archive files as Gold.
- Gold and Extracted outputs/evaluation: `data/output/rq1/` (sections 16 and 18).
- RQ1b error analysis/statistics: `data/output/rq1/rq1b/v2/error_analysis/`.

Current config: TOP_N=30; frozen-only=True; REBUILD_CHUNKS=False; CANDIDATE_POOL_BUILD_ONCE=True; FINAL_QUERY_SET_PENDING=False; PREPARE_CANDIDATE_PROVENANCE=False; PREPARE_CANDIDATE_PROVENANCE_BATCHES=False; BUILD_GOLD_EVIDENCE=False; RUN_HARD_FILTERING=True; RUN_SOFT_RERANKING=True; RUN_EVALUATION=True; RERANK_PROVENANCE_MODES=("gold",). RQ1b was run with a recorded in-memory override to Extracted mode; `config.py` remains Gold mode. Re-running `python -B main.py` therefore runs/writes Gold-mode v2 outputs and does not reproduce RQ1b unless the mode is deliberately changed or the manifest procedure is followed.

BM25 baseline evaluation observes candidate.rank. Hard/Soft use final_rank. Implementation detail: Soft's secondary tie-break uses stored normalized/rounded `base_score`, not an independently stored raw BM25 score; MASTER_CONTEXT's "raw BM25" shorthand should not be read literally.

### Actual canonical schemas

- candidate annotations: query_id, chunk_id, relevance, negative_type, annotation_status, annotation_note, annotator.
- candidate provenance: chunk_id, document_id, source_file, source_location, chunk_type, text, context, document_metadata, appears_in_queries, gold_provenance, provenance_source, annotation_status, annotation_note, annotator.
- gold_provenance/provenance_source: company, reporting_period, evidence_periods, scope, statement_type.
- Gold Evidence: query_id, gold_evidence only; no rank/status in canonical records.
- Periods: reporting object; evidence list of POINT_IN_TIME or RANGE. Unknown fields were null while pending; verified policy chunks use [].

Historical temporary schema: `gold_evidence_q070_q084_temp.jsonl` had extra annotation_status/annotation_note and two NEEDS_REVIEW empty placeholders, NOT a new canonical schema. Temporary provenance had 36 ANNOTATED records and relevance had 60 ANNOTATED records. All three temporary files were deleted on 2026-09-16 after canonical verification; their placeholder statuses are not current annotation work remaining.

### Auxiliary artifacts / history

- `audit_pool_delta.py`: DELETED on 2026-09-16; formerly a comparison helper requiring the corresponding v1 annotation snapshot.
- `migrate_candidate_pool_v2.py`: DELETED on 2026-09-16; formerly the one-shot migration. Its original extracted query metadata differed from the later approved embedded correction.
- `sync_gold_to_pool_v2.py`: DELETED on 2026-09-16; formerly one-shot preparation, not a finalization runner. Do not instruct future sessions to execute these absent scripts.
- `data/output/rq1/shared/audit/pool_delta_report.*`: historical pre-annotation delta; hashes/status are not the latest completion state.
- `data/migrations/sync_gold_to_pool_v2/manifest.json`: pending/pre-finalization snapshot, retains old pool hash. Do not interpret it as current run manifest.
- `data/output/rq1/shared/unique_candidates_for_provenance.jsonl`: not refreshed in the v2 canonical sync; do not use it as active membership source. PREPARE flag is off.
- `candidate_provenance.before_statement_taxonomy_migration.jsonl`: historical backup, not active provenance.

### Historical input hashes (audit snapshot, not retroactive run manifest)

| Artifact | SHA256 |
|---|---|
| queries.jsonl | 970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc |
| chunks.jsonl | 9790df4a6d13c5737c37d635cc90dd882c3c7fd6ee4e064719225051e2594e26 |
| query_candidates_v2.jsonl | 52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f |
| query_candidates_v2.lock.json | 3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be |
| candidate_provenance.jsonl | 772a8449450307dfb64cafeb75f1638688a52ce889aeb34d2b8ddb7ef6156085 |
| candidate_annotations.jsonl | d28e61c623a8920ca6d9c9e742f148d8afa436c5e2c6b0133ac7704a615cf05c |
| gold_evidence.jsonl | 15776e8fc4d771f2551b5ce215a39ae682c8619daef18bf0743f277d6af4b9bc |
| config.py | 31604bbd859a79e7103bc50c42c407d6ed6500d263841666b02dace35305db10 |

The config hash in this historical table is not the current runtime hash. On 2026-10-11, `config.py` SHA-256 is `768b058c61cc82b12e3a36293102abaa2b3a9145ad8e41805080e593e175d495` after the Gold path-only update. RQ1 dataset/pool/lock hashes above remain unchanged. Resolve relocated Gold paths using `data/output/gold_relocation_manifest_20261011.json`; do not rewrite original run hashes.

Corpus still has 2383 chunks; document-level freeze/migration is unchanged by this session. No new RQ, scoring formula, canonical schema, or confidence-aware method was adopted. MASTER_CONTEXT stays version 1.1/content unchanged; D022 records the active benchmark version choice.

---

## 33. Read-only Evaluation Audit and Diagnostic Findings - 2026-09-16

Session audit read the implementations and call sites in main.py, config.py, provenance_matching.py, hard_filter.py, soft_reranker.py and ranking_metrics.py, together with current v2 inputs/outputs. It did not run retrieval, alter annotations or overwrite experiment outputs.

Checks completed during the session:

- Structural loading/validation of BM25, Gold Evidence and method outputs passed.
- In-memory evaluation reproduced the saved aggregate metrics and all 261 per-query records; Hard/Soft diagnostics also matched saved results.
- In-memory Hard/Soft calls with no output path reproduced saved rankings under current inputs/config. This establishes current reproducibility, not historical proof of the code version used on September 15.
- Both methods had the same required_fields and field_matches for all 2610 pairs.
- Canonical relevance membership matched v2 pairs; relevance=1 membership matched the separate Gold Evidence file.
- Pool/lock pins matched. Current input hashes in section 32 were rechecked unchanged on September 16.

### Diagnostics from current v2 files

Hard filters 2197/2610 pairs and retains 413. All 97/97 relevant query-chunk pairs survive; filtered_gold_audit is empty. Failed-field counts are overlapping: company=1221, reporting_period=1459, evidence_periods=1884, scope=857, statement_type=997. They must not be summed as distinct filtered candidates.

Soft promotes 60 relevant pairs, leaves 37 unchanged and demotes 0. Rank change is BM25 rank minus Soft final rank; mean=4.79381443299, median=2. Relevant provenance score mean/median=1.0/1.0. For 2513 non-relevant pairs, mean=0.488818145643 and median=0.4; 316 non-relevant pairs still score 1.0. Provenance compatibility is not content relevance. No-demotion in this Gold run is not evidence of extracted-mode robustness.

Candidate-conditional Hit@5 query counts: BM25=46/65, Hard=64/65, Soft=62/65. The subset is fixed from frozen pool + Gold Evidence, not selected separately by method. There are 29 queries with multiple Gold IDs and 31 queries with BM25 best Gold rank 1.

| Query | BM25 best Gold rank | Hard best Gold rank | Soft best Gold rank | Observation |
|---|---:|---:|---:|---|
| Q069 | 5 | 1 | 3 | Historical Hard-loss case no longer applies to current v2 |
| Q070 | 3 | 1 | 1 | Revised policy query has four required fields |
| Q080 | 10 | 1 | 2 | Current Hard retains the Gold evidence |
| Q084 | 22 | 5 | 7 | Soft improves 15 positions but still misses Top-5 |
| Q017 | 26 | 2 | 11 | Hard hits Top-5; Soft does not |
| Q032 | 13 | 8 | 10 | Both methods miss Top-5 despite retaining Gold |
| Q044 | 30 | 1 | 5 | Largest Soft per-pair promotion: 25 positions |

Among answerable queries, Soft misses Top-5 for Q017/Q032/Q084; Hard misses only Q032. Historical v1 claims of four Gold losses at Q069/Q070/Q080 must not be mixed with these results. Changes across benchmark versions are not a controlled matcher ablation.

### Unresolved implementation/validation findings

- Historical standalone query validator conflict: subsequently RESOLVED (section 23). Other findings below remain open.
- Audit probes found missing finite-number validation for scores/weights and incomplete period interval validation (including start > end). These are validation gaps; they do not establish corrupted values in the current run. No fix was applied.
- The evaluator alone is not an annotation-sync/hash gate. The session explicitly checked sync/pins; do not assume any future evaluator invocation does so automatically.
- main.py can overwrite current v2 ranking/evaluation outputs. Failure/skip paths can leave existing files, so file existence alone is not evidence of a fresh successful run.
- No complete historical experiment manifest was found. Exact historical code identity remains unproven even though current in-memory outputs match.
- The original RQ1a-only audit had no statistical-significance or Gold-to-Extracted result. Those RQ1b results are now recorded in section 18 and section 37. RQ2 sufficiency is still not measured by these ranking metrics.

Audit conclusion: current v2 descriptive Gold results are internally consistent, with open validation/reproducibility issues. No critical metric-calculation discrepancy was observed in the performed checks. This is not a new exhaustive PDF/temporal annotation audit.

---

## 34. Evaluation Visualization and Presentation Preparation

Implemented root script `plot_evaluation.py`. It supports two independent read-only modes:

- `--evaluation-dir`: reads ranking_metrics.json, per_query_metrics.jsonl, hard_diagnostics.json and soft_diagnostics.json; validates consistency and prints summaries/representative queries before plotting.
- `--error-analysis-dir`: reads the seven frozen RQ1b error-analysis files, validates counts/joins/statistical fields and manifest output hashes, then plots error-analysis statistics.

No Gold labels, ranking outputs or experimental metrics are generated by the plotter.

```powershell
py plot_evaluation.py --evaluation-dir data/output/rq1/rq1a/v2/evaluation
python plot_evaluation.py --error-analysis-dir data/output/rq1/rq1b/v2/error_analysis
```

At least one of `--evaluation-dir` or `--error-analysis-dir` is required. Optional `--output-dir` changes the figure destination when plotting one input folder. Default destinations are the respective input folder's `figures/` directory. Re-running replaces figure files only; it does not run main.py. PNG uses 300 dpi; PDF is vector; no interactive plt.show() by default.

Verified output: 10 figures / 20 files, each stem below has .png and .pdf:

1. `01_rq1a_candidate_conditional` - primary ranking comparison on the fixed 65-query subset.
2. `02_improvement_over_bm25` - absolute metric gains, not percentage changes.
3. `03_candidate_pool_coverage` - 65 answerable / 22 pool misses, not corpus-level recall.
4. `04_hard_gold_filtering` - candidate filtering and Gold survival.
5. `04b_hard_field_failures` - overlapping mismatch counts, not stacked exclusive categories.
6. `05_soft_gold_rank_movement` - promoted/unchanged/demoted relevant pairs.
7. `06_provenance_vs_relevance` - aggregate mean/median scores and non-relevant score=1 count; no invented raw distribution.
8. `07_soft_rank_change_distribution` - actual per-Gold-pair rank changes.
9. `08_q084_case_study` - ranks read from per-query output; no invented query text from that file.
10. `09_all_vs_candidate_conditional` - two views of the same benchmark, not independent datasets.

Plot validation passed; representative images were visually inspected. In-memory invalid-input probes covered duplicate per-query records, inconsistent aggregates and rank-change sign inconsistencies. No separate test script was created. The four source evaluation files were unchanged.

Recommended main-slide figures: 01, 04, 06 and optionally 08; others support the report/appendix. These are presentation suggestions, not a new research decision. Slide-ready provenance representation/matching content was supplied in chat; no actual presentation file was created in this session.

Interpretation constraints for these RQ1a figures: they visualize Gold results only; their historical `metric_degradation={}` means no degradation result in that RQ1a file, not zero degradation. RQ1b degradation and statistical tests now live in separate artifacts described in sections 18 and 37. Neither experiment measures corpus-level miss rates or RQ2 evidence sufficiency.

RQ1b error-analysis visualization validation passed and source hashes remained unchanged. Six additional stems (12 files, PNG/PDF) are present under `data/output/rq1/rq1b/v2/error_analysis/figures/`:

1. `10_rq1b_provenance_mismatch_overview` - 500 no-mismatch vs 341 mismatch chunks; field counts overlap.
2. `11_rq1b_failure_mechanisms` - overlapping observed/current-implementation-reproduced mechanism labels, not proven historical causes.
3. `12_rq1b_hard_extracted_impact` - 49/97 Gold pairs survive, 48/97 are filtered; 21/65 answerable queries lose all Gold.
4. `13_rq1b_gold_to_extracted_degradation` - paired mean degradation with unadjusted 95% bootstrap CIs and Holm-based significance markers.
5. `14_rq1b_filtered_gold_failed_fields` - all 48 filtered Gold pairs fail evidence_periods; 9 also fail statement_type; counts overlap.
6. `15_rq1b_priority_mechanisms` - mechanism profile for the 22 priority unique chunks; not a corpus prevalence estimate.

The figures and finalized JSON/JSONL artifact use consistent captions/metadata for the current-vs-historical mechanism distinction and the unadjusted-CI/Holm-significance distinction. Figure 15 now explicitly states that its labels are not established historical generation-time causes.

---

## 35. Cleanup and Latest Session Delta - 2026-09-16

Removed from data/gold after checking against canonical files:

- `candidate_annotations_q070_q084_temp.jsonl` - 60 reviewed pairs already imported.
- `candidate_provenance_q070_q084_temp.jsonl` - 36 reviewed records already imported; temporary appears_in_queries was scoped to the two queries.
- `gold_evidence_q070_q084_temp.jsonl` - two obsolete empty NEEDS_REVIEW placeholders, not authoritative Gold.

Removed root one-shot scripts after checking runtime references:

- `audit_pool_delta.py`
- `migrate_candidate_pool_v2.py`
- `sync_gold_to_pool_v2.py`

These scripts were not part of the current main/src execution path. They were untracked at deletion; do not claim Git can restore their exact source. A recoverable source copy has NOT been verified. Migration data/manifests/backups remain, but those are not a substitute for the deleted implementation when reproducing the migration itself.

Preserved: main.py, config.py, plot_evaluation.py, all src modules, historical config snapshots including config.before_hard_soft_run_20260911.py, both frozen pools/locks, canonical Gold, migration archives and experiment/figure outputs. Cleanup hash comparisons found only the intended deletions; active data/config/experiment files were not modified. Syntax checks of 52 active Python files and non-running imports of main/plot_evaluation passed. No retrieval, chunking or experiment was triggered by cleanup.

Current annotation work remaining is NOT represented by the deleted placeholder files. The validator policy conflict was subsequently resolved (section 23). RQ1b execution and the scoped priority error analysis are now complete (sections 18 and 37). Still open: environment consistency, Git/release tracking, thesis Results/Discussion and exact RQ2 design. An exhaustive temporal-content audit cannot be inferred from ANNOTATED counts.

The earlier v1.3 context refresh preserved MASTER_CONTEXT v1.1 and DECISION_LOG v1.2 byte-for-byte; the current snapshot advances CURRENT_STATE to v1.4. No new decision was adopted or deprecated. MASTER_CONTEXT's research sequence is a design roadmap, not a claim that already completed annotation/RQ1a steps are still pending; the operational state above takes precedence.

---

## 36. Pre-push Maintenance and Verification - Snapshot 2026-09-17

### Completed changes outside experiment logic

- `src/rq1a/query_validation.py`: validates the explicit annotated required-field subset; no five-field rule tied to query IDs. This implements existing D018, not a new research design.
- `.gitattributes`: `*.json -text` and `*.jsonl -text` disable Git text/newline conversion for hash-sensitive artifacts. Python/Markdown/text files use LF checkout. Git attribute checks confirmed text conversion disabled for active query/corpus/pool/lock files. No dataset renormalization, lock re-pin or Git index rewrite was performed. A fresh-clone round trip has not been tested.
- `.gitignore`: ignores Python caches/local environments and .env credential files, while preserving benchmark data and experiment outputs. Ignore checks passed. This does not remove any already tracked secret or prove that all secrets are absent.
- `requirements.txt`: added `matplotlib>=3.10,<4`; installed matplotlib is 3.10.9. No package was installed/uninstalled as part of this maintenance.

### Validation evidence

- 52 active Python files passed syntax checks; main/plot_evaluation imports succeeded without executing their entry points.
- Query validator: 87/87 PASS, zero warnings; invalid-input probes still reject malformed required_fields.
- Pool: 87 queries, 30 candidates each, 2610 distinct query-chunk pairs; candidate IDs reference the 2383-chunk corpus.
- Canonical provenance: 841 unique ANNOTATED records with exact pool chunk membership. Relevance: 2610 ANNOTATED pairs; Gold Evidence matches the 97 positives.
- Current query/pool IDs, text and order match; candidate ranks are continuous; query/corpus/pool/lock SHA256 checks pass.
- Evaluation validation passed for 261 per-query records. Saved Hard/Soft final ranks, ranking sizes and relevant ranks agree with per-query metrics. Counts remain 65 answerable / 22 pool misses; Hard retains 97/97 Gold; Soft promotes 60, leaves 37 unchanged, demotes 0.
- Hash comparisons across the workspace confirmed the maintenance changed only the validator, requirements and the two new Git configuration files. The subsequent verification was read-only. This context update is separate; it does not change experimental artifacts.
- Secret-pattern scan found no matches for the tested key/token formats; not an exhaustive security audit. No Git-visible file exceeded 50 MiB; largest observed file was about 10.17 MiB.

### Remaining limitations / release readiness

- Local interpreter has `opencv-python 5.0.0.93`; `opencv-python-headless` is not installed, whereas requirements declares `opencv-python-headless>=4.10,<5`. Do not claim environment parity. This did not change saved evaluation; preprocessing was not re-executed. Resolve in a controlled environment, not by silently adjusting requirements to the current machine.
- Earlier repository-wide strict line-by-line JSONL screening flagged 22 historical/archive files using legacy formatting. These were not active v2 inputs and were not repaired; a JSONL-format warning is not proof of corrupted historical content.
- Prior git diff --check reported Markdown trailing spaces in context files. These are formatting warnings, not ranking/data failures; unchanged DECISION_LOG may still carry its two pre-existing warnings. No blanket whitespace cleanup or version bump of unchanged context files is authorized here.
- Git worktree is dirty and no files were staged at inspection. A local checkpoint commit/push is reasonable, but successful remote push, fresh-clone execution and full release reproducibility have NOT been established.
- No complete experiment run manifest or dependency lock has been created. No new RQ1a/RQ1b/statistical/sufficiency experiment was run for these maintenance changes.

Next: review/stage the coherent v2 snapshot (including current queries and their dependent lock/pool/Gold files), preserve code/config/input/output provenance, verify remote status, and address environment consistency before the next experimental phase. Do not exclude current queries while committing a lock that pins their current hash.

---

## 37. RQ1b Execution, Error Analysis and Statistical Testing - Snapshot 2026-09-21, finalization status updated 2026-10-06

### Experiment completion

RQ1b was completed on the same pinned v2 benchmark as RQ1a. Only Candidate Provenance changed from Gold to Extracted. The run used `src.pipeline.run` with in-memory overrides `RERANK_PROVENANCE_MODES=("extracted",)` and `RUN_EVALUATION=False`, followed by the shared evaluator writing to a separate RQ1b evaluation directory. `config.py` was not modified. Retrieval, preprocessing and chunking were not executed.

The run manifest records input/code/output hashes, the Git commit, Python version, the in-memory overrides, validation results and limitations:

```text
data/output/rq1/rq1b/v2/rq1b_run_manifest.json
```

### Generated and validated error-analysis artifact

Generator:

```text
src/evaluation/rq1b_analysis.py
```

Invocation:

```powershell
python -m src.evaluation.rq1b_analysis
```

The generator refuses to overwrite an existing artifact. It hashes all canonical inputs before and after generation, writes through a temporary directory and publishes only after validation. The wording/schema-finalized instance passed those checks and is frozen as `rq1b_error_analysis_v2` at the artifact level.

Output:

```text
data/output/rq1/rq1b/v2/error_analysis/
├── chunk_provenance_comparison.jsonl  # 841 unique chunks
├── gold_pair_error_audit.jsonl        # 97 Gold query-chunk pairs in pool
├── per_query_transitions.jsonl        # 65 candidate-answerable queries
├── representative_cases.jsonl         # 8 cases
├── statistical_tests.json
├── summary.json
└── manifest.json
```

Validation passed:

- all input hashes still match the RQ1b source artifacts;
- all manifest output hashes match;
- JSON/JSONL parsing and expected record counts pass;
- all 22 priority unique chunks have `REVIEWED_EXISTING_EVIDENCE` based on existing human Gold/PDF notes, frozen source text/table context and current-code tracing;
- no canonical Gold, Extracted snapshot, query, pool or ranking file was modified;
- no retrieval, Hard/Soft rerun or evaluation rerun occurred during error-analysis generation.

Failure-mechanism interpretation remains intentionally scoped. The current implementation reproduces several mechanisms, including date-role rejection, chunk-local header-context loss, multi-row-header flattening, statement-section carry-over and missing comparative-period propagation. Labels describe observed provenance differences or mechanisms reproduced with the current implementation; they do not establish the historical generation-time cause. Without a contemporaneous generation-time trace or log, that historical cause could not be fully established.

### Statistical tests

Tests use paired values from the same 65 candidate-answerable queries. The primary family contains Hard Gold vs Hard Extracted and Soft Gold vs Soft Extracted across five metrics. Secondary comparisons are Hard Extracted vs Soft Extracted and each Extracted method vs BM25. Exact McNemar is used for binary Hit metrics; Monte Carlo paired permutation and paired bootstrap use a fixed seed and 20,000 resamples. Bootstrap intervals are unadjusted 95% paired CIs; statistical significance is determined using Holm-adjusted p-values within each comparison family. The families were defined for this post-hoc analysis and must not be described as preregistered.

Primary corrected results:

- Hard Gold vs Hard Extracted: RR, nDCG@5, Hit@1, Hit@5 and Recall@5 are significant after Holm correction.
- Soft Gold vs Soft Extracted: only nDCG@5 is significant after Holm correction; corrected evidence is insufficient for RR, Hit@1, Hit@5 and Recall@5 at alpha 0.05.

These results support only paired claims on this fixed benchmark/subset. They do not by themselves establish practical importance, external generalizability, universal method superiority or RQ2 sufficiency.

### Remaining work

```text
[x] controlled RQ1b run
[x] RQ1b run manifest
[x] aggregate/per-query metrics and diagnostics
[x] final-frozen wording/schema error-analysis artifact (`rq1b_error_analysis_v2`)
[x] 22 priority unique chunks reviewed from available evidence
[x] paired statistical tests and corrected p-values
[x] six error-analysis figure pairs generated from validated files
[ ] RQ1b outputs/code/context staged and committed
[ ] remote push/fresh-clone reproducibility verified
[ ] RQ1b Results and Discussion drafted
[ ] environment dependency mismatch resolved
[ ] RQ2 exact design frozen
```

Git state at artifact generation remains dirty because the RQ1b outputs, analysis artifact and generator are not yet tracked. File creation is not a commit or push claim.

---

## 38. Latest Session Delta - 2026-10-06

### Changes completed

- Extended `plot_evaluation.py` with independent `--error-analysis-dir` support while preserving the existing `--evaluation-dir` mode.
- Added read-only validation for the seven RQ1b error-analysis files: record counts, unique IDs/pairs, mismatch-field totals, Hard Gold-pair conservation, all-Gold-lost query membership, priority-chunk counts, statistical p-value/CI shape and manifest output hashes.
- Generated and visually inspected six RQ1b error-analysis figures, each as PNG (300 dpi) and PDF vector, under `data/output/rq1/rq1b/v2/error_analysis/figures/`.
- Re-ran plotting validation: 841 chunks, 341 mismatches, 97 Gold pairs, 49 Hard survivors, 48 Hard-filtered Gold pairs, 21 all-Gold-lost queries, 22 priority unique chunks and 65 paired statistical queries. Validation PASS; all seven source-file SHA256 values remained unchanged during plotting.
- No query, frozen pool, Gold annotation, Extracted snapshot, ranking output or evaluation metric was modified. Retrieval, preprocessing, Hard, Soft and evaluation were not executed.

### Wording finalization completed

- Unsupported preregistration wording was removed from scientific artifacts. Primary and secondary comparison families are explicitly described as being defined for this post-hoc analysis.
- Bootstrap intervals are explicitly reported through `unadjusted_paired_bootstrap_95_ci_mean_difference` as unadjusted 95% paired bootstrap confidence intervals. Statistical significance remains based on Holm-adjusted p-values within each comparison family.
- Canonical error-analysis keys now use `mechanism_status`, `mechanism_items` and `observed_or_reproduced_mechanism_label_counts_overlapping`; legacy readers remain explicit compatibility paths only.
- Historical generation-time causes remain unestablished where contemporaneous traces are unavailable. Figure 15 now carries this disclaimer directly.
- The generator, all seven error-analysis files, manifest and six figure pairs were regenerated/revalidated from frozen ranking/evaluation inputs.

### Scientific invariants after finalization

- Counts remain 841 unique chunks, 341 mismatches, 322 evidence-period mismatches, 97 Gold pairs, 49 Hard Extracted survivors, 48 filtered Gold pairs, 65 candidate-answerable queries and 21 all-Gold-lost queries.
- Filtered-field combinations remain 39 `evidence_periods` only and 9 `evidence_periods+statement_type`.
- Seed remains 20260921 and resamples remain 20,000.
- Hard Gold to Extracted remains significant after Holm for 5/5 metrics. Soft Gold to Extracted remains significant only for nDCG@5; non-significance is not equivalence or proof of no effect.
- Every mean, CI, raw p-value, Holm-adjusted p-value and significance decision matched the pre-wording artifact exactly.
- No retrieval, candidate generation, Hard/Soft ranking or ranking evaluation was rerun. Canonical scientific inputs remained byte-identical by SHA256.

RQ1b wording finalization: **COMPLETE**. Git/release reproducibility remains incomplete until commit/push and fresh-clone verification.

### Current repository state observed on 2026-10-06

```text
HEAD: 17f28c93b04b41636d66eb0168a4971dda8a1cc6
RQ1b outputs/error-analysis/module and CURRENT_STATE: staged modifications/additions
plot_evaluation.py: modified but unstaged
error-analysis figures: untracked
prompt.md: untracked; purpose/provenance not determined in this session
commit/push/fresh-clone verification: NOT COMPLETED
```

Do not delete or commit `prompt.md` based only on this context update; its role is UNKNOWN and requires user confirmation or an independent content audit.

---

## 39. Output directory reorganization — 2026-10-09

RQ1 outputs now live under `data/output/rq1/`: Gold results in `rq1a/v1` and `rq1a/v2`, Extracted results and controlled comparison analyses in `rq1b/v2`, and common frozen pools/locks/audits in `shared`. RQ2 stays under `data/output/rq2/`.

Historical layout as of 2026-10-09: the RQ2 storage sentence above was superseded by the explicit 2026-10-11 archival move in section 41; it does not describe the current location of RQ2 history.

Method evidence is split into `rq1a/v2/method_evidence` (Gold) and `rq1b/v2/method_evidence` (Extracted). Its original four-method manifest/README remain under `shared/method_evidence`.

The relocation changes paths only: 73 RQ1 files were moved with identical SHA-256, and all five RQ2 audit files retained their locations and hashes. No retrieval, Hard/Soft ranking, metric evaluation or figure generation was executed. Experiment parameters, query/Gold annotations and frozen pool/lock bytes remain unchanged.

Active paths in config.py and the analysis/evidence exporters were updated. Path references in this document now point to relocated artifacts. Historical run manifests, code/config hashes and lock path strings retain their original generation-time meaning; the file-by-file mapping is `data/output/relocation_manifest_20261009.json`. D022's original output paths are historical storage locations; its benchmark/scoring decision is unchanged by this storage migration.

See `data/output/README.md` for the current layout and read-only access guidance. No commit or push is claimed by this reorganization.

---

## 40. RQ2 final human approval, merge and requirements freeze — 2026-10-11

The 87-query semantic audit identified 69 READY queries and 18 difficult queries. Difficult-query v3 froze 16 eligible requirements and two exclusions (Q051/Q058). READY annotation then produced 64 AI-assisted drafts and five escalations. Explicit human adjudication approved Q065 after PDF layout verification and excluded Q031/Q050/Q062/Q085; it did not auto-approve the 64 drafts. A separate final human instruction explicitly approved all remaining 64 before canonical merge.

Final requirements release v1:

| Population / annotation | Count |
|---|---:|
| RQ1 canonical queries, unchanged | 87 |
| RQ2 eligible queries, all HUMAN_APPROVED | 81 |
| RQ2 semantic exclusions, all HUMAN_APPROVED_EXCLUSION | 6 |
| Required evidence units, counted from canonical merge | 155 |
| NUMERIC_FACT / NARRATIVE_ASSERTION units | 117 / 38 |
| Unresolved / open escalation / draft among eligible canonical requirements | 0 / 0 / 0 |

The excluded IDs are Q031, Q050, Q051, Q058, Q062, Q085. Eligible/excluded IDs are disjoint and cover all 87 canonical IDs exactly once. Exclusions retain null requirements and do not alter RQ1 queries, Gold or candidate membership.

Canonical paths/hashes:

| Artifact | SHA-256 |
|---|---|
| `data/queries/queries.jsonl` | `970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc` |
| `data/gold/rq2/query_requirements.jsonl` | `688b69b4a74353f282fa6cad82858dfd483aab93999f1ea98008c691e26252e3` |
| `data/gold/rq2/rq2_exclusions.jsonl` | `b7fff78e252058cf0f620af07e43e19976403e49a2f1e29c6571af074a90669d` |

`data/gold/rq2/manifest.json` has status FROZEN, `query_requirements_final=true`, `support_mapping_final=false`, `evaluation_ready=false`. This is not a whole-RQ2 experiment or support-Gold completion claim.

Q065 keeps exactly two NUMERIC_FACT operands (net sales code 10 and total PAT code 60, Quarter II/2026, HPG consolidated, VND), RATIO operation and page-6 PDF verification provenance. No ratio-result unit was created. All 16 previously frozen eligible requirement sets and their approved rules were preserved. Only authorized cleanup was applied: Q017/Q030 review notes retain OCR numerical-value warnings; Q073's separate-statement wording was clarified without changing its one-unit LOOKUP semantics. Human approval of requirements is not certification of OCR values.

Freeze/readback validation passed: IDs, approval counts, null exclusions, unit IDs/types/counts, canonical query text, source/operation preservation and output hashes. The finalization preserved 120 protected pre-existing files; only live README/index documentation was updated. Finalization evidence is now under `data/gold/rq2/audit_trail/requirement_merge/finalization_report.md` and `finalization_manifest.json`.

Support mapping, pool sufficiency and RQ2 evaluation: NOT STARTED. `unit_support.jsonl` was not created. No retrieval, Hard/Soft ranking, metrics, statistical test or experiment was run during requirements finalization. The exact support/coverage policy and K still require a separate specification/freeze.

---

## 41. Gold storage and RQ2 audit archival — 2026-10-11

At the user's explicit request, all 34 existing RQ2 output files and their directories were moved from `data/output/rq2/` to `data/gold/rq2/audit_trail/`. The output directory is retained and empty. All 34 hashes matched; 83 protected files, including the three canonical RQ2 data/manifest files, remained unchanged. No historical artifact was deleted or rewritten. A new archive README, current index and relocation manifest document the move.

`audit_trail/` is non-canonical even though it is under `data/gold/rq2/`. Downstream code must use the explicitly named top-level canonical files, never recursive archive/draft discovery. Historical statuses and original source/code/path hashes remain audit snapshots, not current Gold state. Resolve old RQ2 output paths through `data/gold/rq2/audit_trail/relocation_manifest.json`; use `current_artifact_index.json` for current locations. Historical generators still contain their original RQ2 working paths; path relocation is not authorization to rerun them.

The four files formerly directly under `data/gold/` now reside under `data/gold/rq1/`:

- `candidate_annotations.jsonl`
- `candidate_provenance.jsonl`
- `gold_evidence.jsonl`
- `candidate_provenance.before_statement_taxonomy_migration.jsonl` (historical backup, not active Gold)

Their SHA-256 values are unchanged. Active path references were updated in `config.py`, `src/evaluation/rq1b_analysis.py`, `src/evaluation/export_method_evidence.py`, `scripts/rq2_b2a_resolution.py` and `scripts/annotate_ready_query_requirements.py`. Pipeline/Hard/Soft readers use the updated config paths. Syntax checks for those five Python files and existence checks for the three active Gold paths passed; TOP_N=30 and SOFT_LAMBDA=0.5 remain unchanged. RQ1/RQ2 artifacts and query/chunk data (116 protected files) retained their hashes.

The file/code mapping is `data/output/gold_relocation_manifest_20261011.json`. Old backup configs and migration snapshots remain unchanged. Frozen manifests intentionally retain generation-time paths/code hashes; resolve the four Gold path changes through the relocation manifest instead of silently changing their provenance. No retrieval, ranking, evaluation or annotation was rerun, and no commit/push/fresh-clone claim is made.
