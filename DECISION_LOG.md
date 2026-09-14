# DECISION_LOG.md

**Project:** Đồ án tốt nghiệp  
**Log version:** 1.0  
**Last updated:** 2026-09-09

> Mỗi quyết định có ID cố định.  
> Không xóa quyết định cũ; nếu không còn dùng, đổi STATUS thành DEPRECATED và ghi quyết định thay thế.

---

## Status values

- `ACTIVE` — đang áp dụng.
- `TENTATIVE` — đang dùng tạm/chưa chốt.
- `DEPRECATED` — không còn áp dụng.
- `OPTIONAL` — chỉ làm nếu đủ thời gian.

---

## Active Decisions

### D001 — Current thesis direction
**Date:** 2026-09-09  
**Status:** ACTIVE

Đề tài ưu tiên hiện tại tập trung vào:

**OCR-based provenance extraction and normalization from financial report PDFs for evidence ranking and evidence sufficiency evaluation.**

Multi-Agent/LangGraph không phải contribution chính.

---

### D002 — RQ1 split
**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE

RQ1 được tách thành:
- RQ1a: Gold/accurate provenance;
- RQ1b: Extracted/uncertain provenance + robustness.

---

### D003 — Same-Information principle
**Date:** 2026-08  
**Status:** ACTIVE

Hard Filtering và Soft Reranking phải được cung cấp cùng provenance information.

Không được để Soft nhận nhiều gold metadata hơn Hard.

---

### D004 — Frozen candidate pool
**Date:** 2026-08  
**Status:** ACTIVE

First-stage retrieval tạo candidate pool trước.

Candidate pool phải được freeze trước khi so sánh:
- baseline;
- hard;
- soft.

Mục tiêu: controlled/fair evaluation.

---

### D005 — Separate retrieval failure from reranking failure
**Date:** 2026-08  
**Status:** ACTIVE

Nếu gold evidence không nằm trong Top-N candidate pool thì đây là:
**candidate-generation failure**, không phải reranking failure.

---

### D006 — Annotation review batch size
**Date:** 2026-09  
**Status:** ACTIVE

Review annotation theo batch khoảng **40 records/lần** để dễ kiểm soát chất lượng.

---

### D007 — PDF only when necessary
**Date:** 2026-09  
**Status:** ACTIVE

Không yêu cầu PDF cho mọi annotation record.

Chỉ yêu cầu PDF/page image khi:
- OCR/layout ambiguous;
- header mất;
- row-column mapping không rõ;
- continuation table;
- rotation;
- period/cell association không chắc chắn.

---

### D008 — Financial table cell interpretation
**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE

Một số liệu tài chính phải được hiểu theo:

```text
row identity + column identity + cell value
```

Không được tách số khỏi row/column context.

---

### D009 — Query schema normalization before annotation
**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE

Nếu query từ các batch khác nhau không cùng schema:
**normalize schema trước khi tiếp tục annotation**.

---

### D010 — Gold vs Extracted provenance
**Date:** 2026-08  
**Status:** ACTIVE

Gold provenance:
- human-verified;
- ground truth.

Extracted provenance:
- automatic;
- can be uncertain/wrong;
- may include confidence.

---

### D011 — RQ2 remains downstream of RQ1
**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE

RQ2 phải phát triển từ output của RQ1.

Không mở rộng RQ2 thành một đề tài độc lập quá lớn.

---

### D012 — RQ3
**Date:** 2026-08  
**Status:** OPTIONAL

RQ3 chỉ làm nếu còn đủ thời gian sau RQ1 và RQ2.

---

### D013 — Research contribution framing
**Date:** 2026-08 / 2026-09  
**Status:** ACTIVE

Không framing contribution là:
> “So sánh Hard vs Soft.”

Contribution phải gắn với:
- provenance extraction;
- normalization;
- uncertainty/confidence;
- confidence-aware use of provenance;
- robustness;
- evidence sufficiency.

---

### D014 — Literature review source quality
**Date:** 2026-08  
**Status:** ACTIVE

Ưu tiên:
- peer-reviewed;
- foundational;
- established work.

Không phụ thuộc quá nhiều vào preprints 2026.

Không claim “chưa ai làm” nếu chưa có bằng chứng mạnh.

---

### D015 — Context management workflow
**Date:** 2026-09-09  
**Status:** ACTIVE

Từ nay quản lý context bằng 3 file:

1. `MASTER_CONTEXT.md` — context ổn định.
2. `CURRENT_STATE.md` — trạng thái công việc hiện tại.
3. `DECISION_LOG.md` — lịch sử quyết định và phiên bản.

Khi chat gần đầy:
- update CURRENT_STATE;
- append decision mới vào DECISION_LOG;
- chỉ update MASTER_CONTEXT khi thay đổi lớn về đề tài/RQ/pipeline/rules.

---

## Tentative Decisions

### T001 — Candidate pool Top-N
**Status:** TENTATIVE

Top-N từng thảo luận ở mức 20 nhưng chưa được coi là giá trị cuối cùng.

Giá trị thực nghiệm mới hơn phải ghi vào CURRENT_STATE và khi chốt thì tạo decision ACTIVE mới.

---

### T002 — Evaluation K
**Status:** TENTATIVE

Các K hiện được cân nhắc:
- 5;
- 10;
- 20.

---

## Deprecated Decisions

Chưa ghi decision deprecated cụ thể trong phiên bản đầu.

Khi thay đổi, dùng format:

```text
### DXXX — Old decision
Date:
Status: DEPRECATED
Superseded by: DYYY

Old:
...

Reason deprecated:
...
```

---

## Decision Template

Copy block này khi có quyết định mới:

```text
### DXXX — Short decision name
Date: YYYY-MM-DD
Status: ACTIVE / TENTATIVE / DEPRECATED / OPTIONAL
Supersedes: [ID nếu có]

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
