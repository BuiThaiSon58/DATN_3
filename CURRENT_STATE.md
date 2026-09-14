# CURRENT_STATE.md

**Project:** Đồ án tốt nghiệp  
**Snapshot date:** 2026-09-09  
**State version:** 1.0

> Đây là file thay đổi thường xuyên nhất.  
> Chỉ ghi “hiện tại đang ở đâu”, không dùng file này để viết lịch sử dài.

---

## 1. Current Research Phase

**Phase hiện tại:** Dataset preparation + evidence/provenance annotation

**Mục tiêu hiện tại:**
- hoàn thiện annotation;
- clean dataset;
- validate query ↔ evidence ↔ intended document;
- chuẩn bị gold provenance cho RQ1a;
- sau đó mới xây extracted provenance cho RQ1b.

---

## 2. Current Thesis Direction

```text
PDF
→ OCR / document parsing
→ provenance extraction
→ provenance normalization
→ evidence retrieval
→ provenance-aware reranking
→ evidence sufficiency
```

**RQ đang active:** RQ1a, RQ1b, RQ2.

**RQ3:** chỉ optional nếu đủ thời gian.

---

## 3. Current Dataset State

### Evidence annotation

- Từng có khoảng: **588 records `UNANNOTATED`**
- Workflow review: **~40 records/batch**
- AI assistant được dùng để annotate trước.
- ChatGPT dùng để review/check.
- PDF chỉ được yêu cầu khi extracted text không đủ xác minh.

### Current annotation status

```text
Total evidence records: [UPDATE]
Annotated: [UPDATE]
UNANNOTATED: [UPDATE]
Needs review: [UPDATE]
Confirmed correct: [UPDATE]
Needs PDF verification: [UPDATE]
```

### Current batch

```text
Last completed batch: [UPDATE]
Current batch: [UPDATE]
Next batch: [UPDATE]
```

---

## 4. Current Query Dataset

```text
Total selected queries: [UPDATE]
Valid / accepted queries: [UPDATE]
Need normalization: [UPDATE]
Need evidence verification: [UPDATE]
Rejected / removed: [UPDATE]
```

Current rules:
- intended_document phải rõ;
- period/company/scope phải nhất quán;
- phải có gold evidence;
- calculation query phải đủ operands;
- batch khác schema phải normalize trước khi annotate.

---

## 5. Current Schemas

### Query provenance fields

Các field từng dùng:

```text
company
reporting_period
evidence_periods
scope
statement_type
```

> Nếu dataset/query file mới có schema khác, cập nhật mục này theo file mới nhất.

### Evidence/chunk fields

Ví dụ cấu trúc hiện có:

```json
{
  "chunk_id": "...",
  "document_id": "...",
  "source_file": "...",
  "source_location": {
    "page": 0,
    "bbox": {}
  }
}
```

**Current exact schema file:** `[UPDATE filename/path]`

---

## 6. Current Annotation Rules

Active rules:
- không tự invent provenance field;
- giữ label consistency;
- không yêu cầu PDF nếu text đã đủ;
- chỉ yêu cầu đúng page khi layout/OCR ambiguous;
- table value phải đi cùng row + column identity;
- continuation table/header/orientation phải được kiểm tra cẩn thận.

---

## 7. Current Retrieval Design

Current high-level design:

```text
Query
→ BM25 / Dense / Hybrid
→ Top-N candidate pool
→ Freeze candidate pool
→ Baseline / Hard / Soft
→ Metrics
```

### Values chưa chốt / cần cập nhật

```text
Top-N candidate pool: [NOT FINAL / UPDATE]
Dense model: [UPDATE]
BM25 implementation: [UPDATE]
Fusion method: [UPDATE]
K for evaluation: 5 / 10 / 20 (tentative)
```

---

## 8. Current RQ1a Design

Compare:
- Semantic/Hybrid baseline;
- Same-Information Hard Provenance Filtering;
- Soft Provenance Reranking.

Input provenance:
- Gold / verified provenance.

Candidate pool:
- shared and frozen.

Status:

```text
Dataset ready: [YES/NO]
Gold provenance ready: [YES/NO]
Candidate retrieval implemented: [YES/NO]
Experiment started: [YES/NO]
```

---

## 9. Current RQ1b Design

Goal:
- evaluate extracted/uncertain provenance;
- compare robustness under extraction errors/noise.

Expected systems:
- baseline;
- hard filtering with extracted provenance;
- soft reranking with extracted provenance;
- confidence-aware soft reranking.

Status:

```text
Provenance extractor implemented: [YES/NO]
Normalizer implemented: [YES/NO]
Confidence output available: [YES/NO]
Extraction evaluation ready: [YES/NO]
RQ1b experiment started: [YES/NO]
```

---

## 10. Current RQ2 Design

Goal:
Evaluate whether retrieved evidence set is sufficient to answer the query.

Current status:

```text
Definition finalized: PARTIAL
Dataset/labels finalized: [UPDATE]
Implementation started: [YES/NO]
```

Keep RQ2 downstream of RQ1 and avoid expanding it into a separate thesis.

---

## 11. Current Files / Versions

Fill this every time a major file changes.

```text
Latest query dataset:
[UPDATE]

Latest evidence dataset:
[UPDATE]

Latest annotation file:
[UPDATE]

Latest schema:
[UPDATE]

Latest provenance extractor:
[UPDATE]

Latest retrieval experiment:
[UPDATE]

Latest report/proposal:
[UPDATE]
```

---

## 12. Current Known Problems

At the moment, watch for:
- schema inconsistency across query batches;
- OCR errors in financial tables;
- horizontal/rotated scans;
- row-column association errors;
- continuation tables;
- provenance_source inconsistency;
- wrong period / comparison-column assignment;
- hard negatives with similar semantic content.

Add new unresolved issues here:

```text
[P001] [UPDATE]
[P002] [UPDATE]
[P003] [UPDATE]
```

---

## 13. Current TODO

### Immediate
1. Continue reviewing remaining annotation batches.
2. Fix records marked NEED_FIX.
3. Request PDF only for ambiguous pages.
4. Recompute number of remaining UNANNOTATED.
5. Validate schema consistency.

### After annotation
6. Finalize gold provenance dataset.
7. Validate query ↔ gold evidence ↔ intended document.
8. Implement provenance extractor + normalizer.
9. Evaluate extraction accuracy/confidence.
10. Build and freeze first-stage candidate pools.
11. Run RQ1a.
12. Run RQ1b.
13. Perform robustness/error analysis.
14. Continue to RQ2.

---

## 14. Last Session Delta

Use this section only for the newest chat/session.

### 2026-09-09

- Created a 3-file context management workflow:
  - MASTER_CONTEXT.md
  - CURRENT_STATE.md
  - DECISION_LOG.md
- CURRENT_STATE is now the operational snapshot for ongoing work.
- Master Context should not be rewritten after every annotation batch.
- Decision changes should be recorded in DECISION_LOG.

---

## 15. Update Checklist

Before moving to a new chat, update only what changed:

```text
[ ] Current phase
[ ] Dataset counts
[ ] Last/current/next batch
[ ] Latest filenames
[ ] Current schema
[ ] Unresolved issues
[ ] Experiment status
[ ] TODO
[ ] Last Session Delta
```

Do NOT rewrite stable thesis theory here.
