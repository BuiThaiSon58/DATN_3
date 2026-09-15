# CURRENT_STATE.md

**Project:** Đồ án tốt nghiệp  
**Snapshot date:** 2026-09-15  
**State version:** 1.1

> File này phản ánh operational state hiện tại.
> Không dùng để thay thế MASTER_CONTEXT hoặc DECISION_LOG.

---

## 1. Current Research Phase

Current phase:

```text
Final benchmark migration / annotation
before final RQ1a + RQ1b
```

Immediate goal:

```text
complete pool v2 annotation
→ fix metadata / validator consistency
→ regenerate Gold Evidence
→ validate
→ freeze benchmark
→ run RQ1a
→ run RQ1b
→ finalize RQ2
```

Final experiment chưa nên chạy tại snapshot này.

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
data/output/query_candidates.jsonl
```

Historical SHA256:

```text
2b26508cbbdfc5510e82042c685a4b0d0bdfbfc1826ad004c9a5f13ce8cb8ca5
```

Historical lock:

```text
data/output/query_candidates.lock.json
```

Historical lock SHA256:

```text
d809c9cd7c9f60a21f3fbeacfed08d1146e634a823a6d395e95ba5217f938e5c
```

This pool is no longer the final benchmark because Q070/Q084 query text changed.

---

## 7. Candidate Pool v2 — Current Migration Target

Current status:

```text
READY_FOR_ANNOTATION
```

Counts from delta audit:

```text
Queries: 87
Candidates/query: 30
Total query-candidate pairs: 2610
Unique candidate chunks: 841
Pool structural errors: 0
```

Pool file:

```text
data/output/query_candidates_v2.jsonl
```

Last known SHA256:

```text
4a10993d03d2f943660a6c60a6e86ba805e8018231ff9d38745a9ae48124726b
```

Lock:

```text
data/output/query_candidates_v2.lock.json
```

Last known lock SHA256:

```text
216c24dc779d78887f4a995b73507a9232e0f5f66e52f67ff34f4e93dce42d9e
```

Pool v2 is not yet considered final frozen benchmark.

---

## 8. Candidate Gold Provenance Migration

Previous Gold Candidate Provenance file:

```text
data/gold/candidate_provenance.jsonl
```

Last known old-file SHA256:

```text
8378f5505cc0a3b747c0e0c156d99c0e27ba991381763d7b220f9992ab9aafae
```

v1 historical state:

```text
842 unique chunks
842 ANNOTATED
```

v2 audit:

```text
Total unique chunks: 841
Safe provenance reuse: 838
New provenance annotations required: 3
Content mismatch: 0
```

Three new chunks:

```text
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0019_text_003

VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0027_text_005

VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0030_text_001
```

Current verified completion state:

```text
838 reusable
3 pending commit / final verification
```

Do not write:

```text
841/841 complete
```

until the actual final v2 file is verified.

---

## 9. Proposed Gold Provenance for the 3 New Chunks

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

These annotations were reviewed conceptually in the session but final file commit is still NOT YET VERIFIED.

---

## 10. Relevance Migration

Old relevance file:

```text
data/gold/candidate_annotations.jsonl
```

Last known old-file SHA256:

```text
cec91f5087813eac6732dcc4585d8b9faa3714ad1092584f4c014393dc7cadcc
```

Historical v1:

```text
Pairs: 2610
Annotated: 2610
relevance=1: 97
queries with ≥1 relevant candidate: 64
queries without relevant candidate in Top-30: 23
```

v2 delta audit:

```text
Total pairs: 2610
Safe relevance reuse: 2550
Pairs requiring query-version review: 60
Content mismatch: 0
```

The 60 pairs are:

```text
Q070 Top-30
Q084 Top-30
```

Reason:

```text
query semantics changed
```

Final relevance commit status:

```text
NOT YET VERIFIED
```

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
proposed relevance = 1
```

The other reviewed Top-30 candidates were considered non-direct-answer candidates.

Final annotation file commit:

```text
NOT YET VERIFIED
```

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
proposed relevance = 1
```

The other reviewed Top-30 candidates were considered non-direct-answer candidates.

Final annotation file commit:

```text
NOT YET VERIFIED
```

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

## 16. Current RQ1a Status

Systems:

```text
BM25 baseline
Hard Gold
Soft Gold
```

Hard:

```text
strict match over required_fields
no fallback
```

Soft:

```text
BM25 min-max normalization
+
weighted provenance score
```

Current lambda:

```text
0.5
```

Field weights:

```text
company = 1.0
reporting_period = 1.0
evidence_periods = 1.0
scope = 1.0
statement_type = 1.0
```

Status:

```text
Candidate retrieval implemented: YES
Hard implemented: YES
Soft implemented: YES
Gold provenance v1 completed: YES
Gold provenance v2 final verified: NO
Relevance v2 final verified: NO
Benchmark v2 frozen: NO
Final RQ1a run: NO
```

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

These counts must be recomputed after final v2 Gold Evidence is built.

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
Final Hard Extracted run: NOT STARTED
Final Soft Extracted run: NOT STARTED
Final robustness/error analysis: NOT STARTED
```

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

Tentative design:

```text
query
→ required evidence units
→ Top-k evidence coverage
→ sufficient / insufficient
```

Potential metrics:

```text
Sufficiency@k
Evidence-unit Coverage@k
```

Status:

```text
High-level RQ2 objective: STABLE
Exact evidence-unit schema: NOT FINAL
Gold sufficiency annotation: NOT FINAL
Exact metrics: NOT FINAL
Implementation: NOT VERIFIED / NOT STARTED
Experiment: NOT STARTED
```

---

## 20. Current Known Problem P001 — 3 New Gold Provenance Records

```text
3 chunks require final annotation/commit verification
```

Do not claim:

```text
841 / 841 completed
```

until actual v2 file is checked.

---

## 21. Current Known Problem P002 — 60 Relevance Reviews

```text
Q070: 30 pairs
Q084: 30 pairs
```

The session produced review conclusions, but final file commit is not yet verified.

---

## 22. Current Known Problem P003 — Stale Embedded Query Provenance

Observed in Q070/Q084 v2 candidate artifacts:

```text
new query text
+
old query_provenance.evidence_periods = RANGE
```

Current authoritative query provenance is:

```text
evidence_periods = []
```

This is metadata inconsistency.

Required fix:

```text
sync embedded query_provenance
from authoritative queries.jsonl
```

Do not reretrieve BM25 solely for this repair.

After file-byte change:

```text
regenerate pool SHA256
regenerate lock
```

Expected candidate changes:

```text
candidate membership = 0 changes
rank = 0 changes
BM25 score = 0 changes
```

---

## 23. Current Known Problem P004 — Validator Conflict

Latest audit found:

```text
validator:
expects all five required fields for Q025–Q089
```

while runtime semantics allow:

```text
Q070/Q084:
4 required fields
```

Validator must support semantic `required_fields`.

Current fix status:

```text
NOT YET CONFIRMED
```

---

## 24. Current Known Problem P005 — Gold Evidence v2

Existing Gold Evidence file:

```text
data/gold/gold_evidence.jsonl
```

Last known SHA256:

```text
02808313d3d34418c60d5fe486d0ced269f406e67103b2e3aa0d0946067fb90e
```

This belongs to the pre-v2 relevance state.

Required:

```text
regenerate after final v2 relevance annotation
```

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

## 26. Current Known Problem P007 — Reproducibility Snapshot

Last audited Git state:

```text
HEAD:
ed09609815ba69c70b93eb424f55e27a2115baad
```

Last audited worktree state:

```text
DIRTY
```

Current state after that audit:

```text
UNKNOWN
```

Final experiment needs a run manifest containing at least:

```text
Git commit / worktree state
query SHA
pool SHA
candidate_provenance SHA
candidate_annotations SHA
gold_evidence SHA
config
TOP_N
Soft lambda
field weights
timestamp
```

---

## 27. Current Work Unit

Last completed:

```text
candidate pool v2 generation
+
v1→v2 delta audit
+
Q070/Q084 semantic review
```

Current:

```text
1. finalize 3 new candidate provenance annotations
2. finalize 60 Q070/Q084 relevance labels
3. synchronize stale query_provenance metadata
4. verify/fix query validator
```

Next:

```text
1. regenerate candidate_provenance v2
2. regenerate candidate_annotations v2
3. regenerate Gold Evidence v2
4. validate complete benchmark
5. freeze hashes and manifest
6. run final RQ1a
7. run final RQ1b
8. error analysis
```

---

## 28. Freeze Acceptance Criteria

Before final RQ1 experiments:

```text
queries                         = 87
candidates/query                = 30
query-candidate pairs           = 2610
unique candidate chunks         = 841

Gold Candidate Provenance       = complete
relevance annotation            = complete

query ↔ pool metadata           = MATCH
duplicate candidate/query       = 0
content mismatch                = 0
unannotated                     = 0

Q070 evidence_periods           = []
Q084 evidence_periods           = []

Q070 required_fields            = 4
Q084 required_fields            = 4

final pool hash                 = recorded
final lock hash                 = recorded
Gold provenance hash            = recorded
relevance hash                  = recorded
Gold Evidence hash              = recorded
```

Exact final hashes after repair are currently:

```text
UNKNOWN
```

---

## 29. Current TODO

### Immediate

1. Finalize three new Candidate Gold Provenance records.
2. Commit/review all 60 Q070/Q084 relevance pairs.
3. Sync embedded Q070/Q084 `query_provenance`.
4. Verify candidate membership/rank/score unchanged after metadata sync.
5. Fix/verify validator.
6. Regenerate Gold Evidence v2.
7. Run full benchmark validation.

### Freeze

8. Record final hashes.
9. Create run manifest.
10. Update config pins to final v2 pool/lock.
11. Ensure final code/worktree state is reproducible.

### RQ1a

12. Run BM25.
13. Run Hard Gold.
14. Run Soft Gold.
15. Evaluate All queries.
16. Evaluate Candidate-conditional queries.
17. Perform per-query error analysis.

### RQ1b

18. Run Hard Extracted.
19. Run Soft Extracted.
20. Compute Gold→Extracted degradation.
21. Group errors by provenance field/type.

### RQ2

22. Freeze exact sufficiency annotation schema.
23. Annotate sufficiency requirements.
24. Implement set-level evaluation.
25. Run RQ2 on frozen RQ1 rankings.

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
- Identified stale embedded `query_provenance` in Q070/Q084 candidate artifacts.
- Confirmed stale metadata does not by itself require reretrieval.
- Clarified RQ2 contribution as evidence-set sufficiency evaluation.
- Kept exact evidence-unit operationalization tentative.
- Revised contribution framing away from confidence-aware novelty claims.

---

## 31. Update Checklist

```text
[ ] 3 new provenance records committed?
[ ] Q070 30/30 relevance committed?
[ ] Q084 30/30 relevance committed?
[ ] stale query_provenance fixed?
[ ] validator fixed?
[ ] Gold Evidence v2 regenerated?
[ ] full validation passed?
[ ] final pool hash recorded?
[ ] final lock hash recorded?
[ ] final annotation hashes recorded?
[ ] run manifest created?
[ ] final RQ1a complete?
[ ] final RQ1b complete?
[ ] RQ2 design frozen?
```

Do not infer completion from planned work.