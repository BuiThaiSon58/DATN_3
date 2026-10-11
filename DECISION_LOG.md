# DECISION_LOG.md

**Project:** Đồ án tốt nghiệp  
**Log version:** 1.3
**Last updated:** 2026-10-11

> Không xóa decision cũ.
> Nếu decision không còn áp dụng, đổi thành DEPRECATED và ghi decision superseding.

---

## Status Values

- `ACTIVE` — đang áp dụng.
- `TENTATIVE` — chưa freeze/chốt hoàn toàn.
- `OPTIONAL` — chỉ làm nếu đủ thời gian.
- `DEPRECATED` — không còn áp dụng.

---

# Active Decisions

## D001 — Current thesis direction

**Date:** 2026-09-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Đề tài tập trung vào:

**OCR-based provenance extraction and normalization from financial report PDFs for evidence ranking and evidence sufficiency evaluation.**

Multi-Agent/LangGraph không phải contribution chính.

### Reason

Research focus là provenance của financial PDF, ranking robustness và sufficiency.

### Impact

- **dataset:** cần Gold/Extracted provenance.
- **schema:** provenance fields được quản lý rõ.
- **experiment:** RQ1 + RQ2.
- **report:** không framing agent orchestration là novelty chính.

---

## D002 — RQ1 split

**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

RQ1 gồm:

```text
RQ1a: Gold/accurate Candidate Provenance
RQ1b: Extracted/imperfect Candidate Provenance + robustness
```

### Reason

Cần tách upper-bound effect của correct provenance khỏi effect khi provenance tự động có lỗi.

### Impact

- **dataset:** Gold và Extracted provenance phải tách.
- **schema:** cùng provenance field set.
- **experiment:** Gold vs Extracted controlled comparison.
- **report:** RQ1a/RQ1b phải báo riêng.

---

## D003 — Same-Information Principle

**Date:** 2026-08  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Hard và Soft nhận cùng provenance information cho cùng query.

Không để Soft nhận thêm Gold metadata.

### Reason

Đảm bảo fair controlled comparison.

### Impact

- **dataset:** `required_fields` phải được freeze.
- **schema:** same query provenance fields cho Hard và Soft.
- **experiment:** khác biệt chỉ nằm ở cách sử dụng provenance.
- **report:** phải nêu Same-Information explicitly.

---

## D004 — Frozen Candidate Pool

**Date:** 2026-08  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

First-stage candidate pool phải được freeze trước khi so sánh:

```text
baseline
Hard
Soft
```

### Reason

Không trộn candidate-generation difference với reranking difference.

### Impact

- **dataset:** shared candidate pool.
- **schema:** pool có query-candidate membership authoritative.
- **experiment:** all methods use same pool.
- **report:** controlled experiment.

---

## D005 — Separate Candidate-generation Failure from Reranking Failure

**Date:** 2026-08  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Nếu relevant evidence không nằm trong frozen Top-N:

```text
candidate-generation failure
```

không phải reranking failure.

### Reason

Reranker không thể phục hồi candidate không có trong pool.

### Impact

- **dataset:** cần biết query nào có relevant candidate trong pool.
- **schema:** không đổi.
- **experiment:** report All và Candidate-conditional.
- **report:** không đổ lỗi cho reranker khi evidence ngoài pool.

---

## D006 — Annotation Review Batch Size

**Date:** 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Khi review annotation lớn, ưu tiên batch khoảng:

```text
40 records
```

khi phù hợp.

### Reason

Dễ kiểm soát chất lượng và correction.

### Impact

- **dataset:** không đổi schema.
- **schema:** none.
- **experiment:** none.
- **report:** none.

---

## D007 — PDF Only When Necessary

**Date:** 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Không yêu cầu PDF cho mọi annotation.

Chỉ yêu cầu PDF/page image khi OCR/text/layout hiện tại không đủ xác minh.

### Reason

Giảm manual overhead nhưng vẫn bảo vệ Gold quality.

### Impact

- **dataset:** chỉ các ambiguous record cần visual verification.
- **schema:** none.
- **experiment:** Gold quality.
- **report:** annotation methodology.

---

## D008 — Financial Table Cell Interpretation

**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Financial value phải được hiểu theo:

```text
row identity + column identity + cell value
```

### Reason

Một số riêng lẻ không có đủ financial meaning nếu mất row/column context.

### Impact

- **dataset:** Gold evidence cần giữ cell context.
- **schema:** row/column information quan trọng.
- **experiment:** tránh false relevance.
- **report:** financial-table annotation rule.

---

## D009 — Query Schema Normalization Before Annotation

**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Nếu query batches khác schema:

```text
normalize schema before annotation
```

### Reason

Không để annotation rules phụ thuộc batch format.

### Impact

- **dataset:** normalized query records.
- **schema:** one active query schema.
- **experiment:** consistent input.
- **report:** reproducibility.

---

## D010 — Gold vs Extracted Provenance

**Date:** 2026-08  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Gold provenance:

```text
human-verified ground truth
```

Extracted provenance:

```text
automatic machine-generated provenance
may be incomplete or wrong
```

### Reason

Cần phân biệt ground truth và machine output.

### Impact

- **dataset:** two provenance views.
- **schema:** same semantic fields where possible.
- **experiment:** RQ1a vs RQ1b.
- **report:** separate Gold and Extracted definitions.

---

## D011 — RQ2 Remains Downstream of RQ1

**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

RQ2 dùng ranking/evidence output của RQ1.

Không mở rộng RQ2 thành một thesis độc lập.

### Reason

Giữ scope phù hợp khóa luận đại học.

### Impact

- **dataset:** reuse RQ1 query/evidence universe.
- **schema:** RQ2 có thể bổ sung sufficiency labels.
- **experiment:** RQ2 after RQ1 freeze.
- **report:** RQ2 là downstream evaluation.

---

## D012 — RQ3 Optional

**Date:** 2026-08  
**Status:** OPTIONAL  
**Supersedes:** none

### Decision

RQ3 chỉ thực hiện nếu còn đủ thời gian sau RQ1 và RQ2.

### Reason

Bảo vệ core thesis scope.

### Impact

- **dataset:** none required now.
- **schema:** none.
- **experiment:** no current dependency.
- **report:** RQ3 không phải core requirement.

---

## D014 — Literature Review Source Quality

**Date:** 2026-08  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Ưu tiên:

```text
peer-reviewed
foundational
established work
```

Không claim “chưa ai làm” nếu chưa có evidence mạnh.

### Reason

Bảo đảm research gap có căn cứ.

### Impact

- **dataset:** none.
- **schema:** none.
- **experiment:** none.
- **report:** literature/research gap quality.

---

## D015 — Context Management Workflow

**Date:** 2026-09-09  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Project context được quản lý bằng:

```text
MASTER_CONTEXT.md
CURRENT_STATE.md
DECISION_LOG.md
```

Priority:

```text
latest instruction/file
→ CURRENT_STATE
→ latest ACTIVE decision
→ MASTER_CONTEXT
→ old chats
```

### Reason

Tránh context drift.

### Impact

- **dataset:** none.
- **schema:** none.
- **experiment:** version decisions traceable.
- **report:** none.

---

## D016 — BM25 Top-30 Controlled Candidate Pool

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** T001

### Decision

Current controlled RQ1 benchmark uses:

```text
BM25
→ Top-30 candidates per query
→ frozen candidate pool
```

Dense/Hybrid is not the active first-stage retriever in current RQ1 benchmark.

### Reason

Current implementation/config and benchmark use `TOP_N=30`.

A single shared first-stage pool is needed for controlled Hard/Soft comparison.

### Impact

- **dataset:** 30 candidates/query.
- **schema:** pool unchanged structurally.
- **experiment:** BM25 Top-30 shared by RQ1a/RQ1b.
- **report:** describe active baseline as BM25, not Semantic/Hybrid.

---

## D017 — Candidate Provenance Is Intrinsic; Relevance Is Query-specific

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Gold Candidate Provenance:

```text
chunk_id → provenance
```

is intrinsic to the chunk.

Relevance:

```text
(query_id, chunk_id) → relevance
```

is query-specific.

`appears_in_queries` is audit metadata only.

Frozen candidate pool is authoritative query ↔ candidate mapping.

### Reason

Candidate provenance describes what the chunk actually is.

Relevance describes whether that chunk answers a specific query.

Query-conditioned candidate provenance would introduce leakage.

### Impact

- **dataset:** safe provenance reuse by unchanged chunk identity.
- **schema:** provenance and relevance remain separate.
- **experiment:** query requirements are compared against intrinsic candidate provenance.
- **report:** distinguish provenance compatibility from relevance.

---

## D018 — Temporal Evidence Requirement Rule

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

`evidence_periods` belongs in `required_fields` only when temporal identity is part of the fact required by the query.

If time only identifies the source report for a non-temporal policy narrative:

```text
reporting_period = required
evidence_periods = []
evidence_periods not required
```

Do not use:

```text
NOTES → evidence_periods=[]
```

POINT_IN_TIME and RANGE are distinct temporal types.

### Reason

Report period and fact/evidence period have different semantics.

Q070/Q084 exposed this distinction.

### Impact

- **dataset:** Q070/Q084 use empty `evidence_periods`.
- **schema:** keep both reporting and evidence periods.
- **experiment:** Hard/Soft use semantically justified fields.
- **report:** explicitly distinguish report-time from evidence-time.

---

## D019 — RQ1b Uses Uncorrected Extracted Candidate Provenance

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

RQ1b keeps constant:

```text
queries
Gold Query Provenance
required_fields
frozen candidate pool
BM25 scores/ranks
Gold relevance
Gold Evidence
matcher
Soft lambda
field weights
```

Only change:

```text
Candidate Provenance:
Gold → Extracted
```

Machine-extracted provenance must not be repaired using Gold before RQ1b.

### Reason

RQ1b measures degradation caused by provenance extraction error.

Changing candidate pool or correcting Extracted Provenance with Gold would confound the experiment.

### Impact

- **dataset:** preserve machine provenance as generated.
- **schema:** Gold and Extracted remain separate views.
- **experiment:** Hard Extracted / Soft Extracted use same frozen Top-30.
- **report:** robustness under imperfect provenance.

---

## D020 — Research Contribution Framing Without Confidence-aware Claim

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** D013

### Decision

Do not frame current contribution as:

```text
novel Hard-vs-Soft ranking algorithm
```

or:

```text
confidence-aware provenance reranker
```

when confidence is not used in current Soft implementation.

Current contribution framing:

```text
1. operational financial provenance representation
2. controlled provenance-aware ranking evaluation
3. Gold-vs-Extracted robustness/error analysis
4. evidence-set sufficiency evaluation
5. reproducible benchmark methodology
```

### Reason

Current Soft uses deterministic field-match scoring and fixed lambda.

The strongest research value is methodological/empirical rather than algorithmic novelty.

### Impact

- **dataset:** no confidence field required for current RQ1.
- **schema:** no change.
- **experiment:** no confidence-aware claim without actual experiment.
- **report:** avoid overclaiming novelty.

---

## D021 — Retrieval Invalidation Rule

**Date:** 2026-09-14  
**Status:** ACTIVE  
**Supersedes:** none

### Decision

Changing only:

```text
Gold Query Provenance
required_fields
annotation metadata
```

does not require BM25 retrieval again if query text/corpus/retriever are unchanged.

Changing:

```text
query text
corpus/searchable content
tokenizer
retrieval configuration
```

requires a compatible retrieval/pool version.

### Reason

BM25 ranking depends on textual retrieval inputs, not Gold Query Provenance.

### Impact

- **dataset:** metadata repair may preserve candidate ranks.
- **schema:** authoritative query metadata must remain synchronized.
- **experiment:** no unnecessary reretrieval for annotation-only changes.
- **report:** pool version must match actual retrieval inputs.

---

### D022 — Active v2 benchmark and isolated experiment outputs

Date: 2026-09-15  
Status: ACTIVE  
Supersedes: none (operational version selection under D004, D017, D018 and D021)

Storage-path update (2026-10-09): the original paths below record the decision-time layout. The same active pool/lock now live in `data/output/rq1/shared/v2/`; Gold outputs in `data/output/rq1/rq1a/v2/`; Extracted outputs/comparison analysis in `rq1b/v2/`. At that date RQ2 remained outside RQ1 under `data/output/rq2/`. This was a storage relocation with unchanged artifact bytes and experiment design; see `data/output/relocation_manifest_20261009.json`. D024 records the later 2026-10-11 Gold organization and RQ2 archive paths; D022's benchmark/scoring decision is unchanged.

Decision:
Use `data/output/query_candidates_v2.jsonl` and its separate v2 lock for active
RQ1 runs. Preserve v1 pool/lock and historical outputs. Retrieve again only the
text-changed Q070/Q084 when corpus and retrieval compatibility checks pass;
reuse the other 85 candidate lists without rescoring. Review all 60 new-version
query–candidate relevance pairs, including retained candidates. Reuse Candidate
Gold Provenance only after checking source/content identity.

The user-approved correction of embedded `query_provenance.evidence_periods`
to `[]` for Q070/Q084 is a query-level metadata correction after retrieval.
Re-pin v2 pool hashes without changing candidate membership, ranks, scores or
candidate machine provenance. Do not describe corrected embedded metadata as
untouched extractor output: the production query extractor still emits RANGE.
Hard/Soft continue to read `gold_query_provenance` and `required_fields` from
`data/queries/queries.jsonl`, not the embedded pool query metadata.

Store active results under `data/output/v2/`; use frozen-only execution and keep
annotation-preparation/Gold-Evidence-building stages disabled during ranking.
Changing to extracted mode later must follow D019 on the same benchmark inputs.

Reason:
Query text changes invalidate the corresponding old retrieval result. Separate
versions preserve reproducibility and prevent stale v1 rankings/annotations from
being presented as v2 results. Correcting query metadata is not permission to
repair extracted candidate provenance using Gold.

Impact:
- dataset: v2 is active; v1 and annotation backups remain historical artifacts.
- schema: no canonical schema or matcher change; query-specific required fields remain explicit.
- experiment: Gold runs use v2 pins and isolated paths; no BM25 rerun during Hard/Soft.
- report: identify benchmark version and distinguish current v2 results from historical v1; no statistical or RQ1b robustness claim from Gold results alone.

---

## D023 — RQ2 human-approved query requirements and semantic exclusions freeze

**Date:** 2026-10-11

**Status:** ACTIVE

**Supersedes:** the requirements representation/annotation portion of T003 only; support/evaluation operationalization remains tentative.

### Decision

Canonical query-to-required-evidence-units Gold is frozen as release v1 in `data/gold/rq2/query_requirements.jsonl`, with `rq2_exclusions.jsonl` and `manifest.json` alongside it. The human reviewer explicitly approved all 64 remaining drafts after the separate difficult-query review and escalation adjudication; approval was not inferred from READY classification or AI draft generation.

Population: 87 unchanged RQ1 queries = 81 human-approved RQ2 eligible queries + six human-approved semantic exclusions (Q031, Q050, Q051, Q058, Q062, Q085). The eligible file contains 155 units (117 NUMERIC_FACT, 38 NARRATIVE_ASSERTION), calculated directly from the merged file. Eligible records have nonempty requirements; excluded records have null requirements, never empty lists. Exclusions do not remove or rewrite any RQ1 query or change RQ1 relevance/provenance/candidates.

Preserve the six previously approved annotation rules:

1. Closed enumeration: each substantive condition in a queried closed list is a unit.
2. Narrative policy: separate substantive policy dimensions, not sentences/clauses.
3. General and specific rules may be separate when the specific rule adds materially necessary information not fully implied by the general rule.
4. Calculations require operands; derived answers are not extra evidence units.
5. Unrecoverable canonical financial-role ambiguity may justify explicit human-approved RQ2 exclusion, not guessed roles or aggregates.
6. Signed/absolute arithmetic representation does not change Gold when the required operands are the same.

The 16 previously frozen eligible difficult queries and Q065 retain their approved semantics and source basis. Q065 has two operands, RATIO operation and PDF layout verification provenance. Only expressly authorized Q017/Q030 note cleanup and Q073 separate-statement wording cleanup were applied. Q017/Q030 OCR value warnings remain: requirement approval does not certify numerical values.

Requirements and exclusions must not be changed based on RQ2 outcomes. A factual annotation correction requires a documented new version, never a silent edit of frozen Gold. No ranking/method outcome was used to decide requirements.

### Scope boundary

`query_requirements_final=true`, `support_mapping_final=false`, `evaluation_ready=false`. No `unit_support.jsonl`, candidate-to-unit labels, pool sufficiency or RQ2 metric result was created. Support-annotation rules, exact Coverage/Sufficiency operationalization and K remain to be specified/frozen. This decision does not declare the RQ2 experiment complete and does not supersede D011's downstream scope.

### Evidence and impact

- **dataset:** 81 eligible and six excluded IDs form a disjoint complete partition of the unchanged 87-query benchmark.
- **schema:** canonical query_id/query_text/query_type/answer_operation/required_evidence_units with uniform approval/source provenance; exclusions are separate.
- **experiment:** future evaluators read canonical requirements, never old working drafts; support/evaluation remain NOT STARTED.
- **report:** manifest status FROZEN refers to requirements/exclusions only. Finalization evidence is archived under `data/gold/rq2/audit_trail/requirement_merge/finalization_report.md` and `finalization_manifest.json`; authoritative release status/hashes are in `data/gold/rq2/manifest.json`.

---

## D024 — RQ-specific Gold storage and non-canonical RQ2 audit archive

**Date:** 2026-10-11

**Status:** ACTIVE

**Supersedes:** earlier RQ2 working-history storage convention only, at the user's explicit request; no RQ1/RQ2 scientific decision is changed.

### Decision

RQ1 Gold files live in `data/gold/rq1/`: `candidate_annotations.jsonl`, `candidate_provenance.jsonl`, `gold_evidence.jsonl`, plus the historical `candidate_provenance.before_statement_taxonomy_migration.jsonl` backup. The backup is not active Gold. The four files were moved byte-identically and Python readers' paths were updated; parameters, annotations and results are unchanged.

RQ2 authoritative files remain at the top level of `data/gold/rq2/`: `query_requirements.jsonl`, `rq2_exclusions.jsonl`, `manifest.json`, `README.md`; `unit_support.jsonl` is reserved for a later approved support phase and is absent now.

All 34 pre-existing RQ2 output/audit files were moved intact to `data/gold/rq2/audit_trail/`, preserving versions and folder hierarchy. `data/output/rq2/` is retained and currently empty. **The archive is not canonical Gold.** Its drafts, historical exclusions/review statuses and reports must never be recursively loaded as experimental Gold. Use explicit canonical file paths; the current archive index is `audit_trail/current_artifact_index.json`.

Do not rewrite frozen manifests/reports to update historical paths or code hashes. Resolve old paths using:

- `data/gold/rq2/audit_trail/relocation_manifest.json` for former RQ2 output paths;
- `data/output/gold_relocation_manifest_20261011.json` for former root-level RQ1 Gold paths and Python path-only changes.

Historical backup configs and migration snapshots stay unchanged. Archived generators' original RQ2 working paths are historical; moving history does not authorize replay or regeneration. New folder/file names use descriptive roles rather than discussion shorthand.

### Reason and impact

- **dataset:** organize by research question while preserving Gold bytes and complete audit history; no query, unit, metric or population is changed by relocation.
- **schema:** archive location is explicitly distinguished from canonical authority even within `data/gold/`.
- **implementation:** path updates in config, RQ1b analysis/evidence exporter and two annotation scripts; syntax/path/hash checks passed, no retrieval/ranking/evaluation rerun.
- **report:** preserve original generation-time provenance, resolve paths through manifests and do not equate archival cleanup with experiment or Git/release completion.

---

# Tentative Decisions

## T002 — Evaluation K

**Status:** TENTATIVE

Previously discussed:

```text
5
10
20
```

Current implemented/reporting emphasis:

```text
MRR
nDCG@5
Hit@1
Hit@5
Recall@5
```

Expansion to additional K values is not yet frozen.

---

## T003 — RQ2 Required Evidence Units

**Date:** 2026-09-14  
**Status:** TENTATIVE

**Update 2026-10-11:** requirements representation, human-approved requirements/exclusions and canonical release are adopted/frozen under D023. This tentative entry now applies only to the remaining unit-support policy, set-level sufficiency/coverage rules and K; it must not be read as saying query requirements are still draft.

### Decision under consideration

Represent each query using:

```text
required_evidence_units
```

and define evidence-set sufficiency as coverage of all required units.

Potential metrics:

```text
Sufficiency@k
Evidence-unit Coverage@k
```

### Reason

Individual relevant chunks may still be insufficient for multi-evidence questions.

### Impact if adopted

- **dataset:** requires Gold sufficiency/evidence-unit annotation.
- **schema:** requires RQ2-specific schema.
- **experiment:** evaluate Top-k evidence sets from BM25/Hard/Soft.
- **report:** RQ2 becomes explicitly set-level.

Query requirements are now final under D023. The complete operationalization, including support mapping and exact metric/K rules, is not yet final; no RQ2 experiment has been run.

---

# Deprecated Decisions

## D013 — Previous Confidence-aware Contribution Framing

**Date:** 2026-08 / 2026-09  
**Status:** DEPRECATED  
**Superseded by:** D020

### Old Decision

Contribution was previously framed around:

```text
provenance extraction
normalization
uncertainty/confidence
confidence-aware provenance use
robustness
evidence sufficiency
```

### Reason Deprecated

Current Soft/RQ1b implementation does not use provenance confidence.

Keeping confidence-aware wording would overstate the implemented experiment.

---

## T001 — Candidate Pool Top-N Around 20

**Status:** DEPRECATED  
**Superseded by:** D016

### Old Decision

Top-N≈20 was previously considered but not frozen.

### Reason Deprecated

Current controlled benchmark uses:

```text
TOP_N = 30
```

---

# Decision Template

```text
### DXXX — Short decision name
Date: YYYY-MM-DD
Status: ACTIVE / TENTATIVE / OPTIONAL / DEPRECATED
Supersedes: [ID or none]

Decision:
...

Reason:
...

Impact:
- dataset:
- schema:
- experiment:
- report:
```
