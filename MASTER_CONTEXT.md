# MASTER_CONTEXT.md

**Project:** Đồ án tốt nghiệp  
**Current priority version:** Nghiên cứu xử lý OCR / provenance cho báo cáo tài chính  
**Version:** 1.0  
**Last updated:** 2026-09-09

---

## 1. Phiên bản đề tài hiện tại

### Tiếng Việt
**Trích xuất và chuẩn hóa thông tin nguồn từ báo cáo tài chính PDF để hỗ trợ xếp hạng bằng chứng và đánh giá độ đầy đủ trong hỏi–đáp.**

### Tiếng Anh
**OCR-Based Provenance Extraction and Normalization from Financial Report PDFs for Evidence Ranking and Sufficiency Evaluation in Question Answering.**

> Multi-Agent/LangGraph không phải contribution chính. Nếu có sử dụng agent thì chỉ xem như implementation/orchestration.

---

## 2. Pipeline nghiên cứu tổng thể

```text
Financial Report PDF
        ↓
OCR / Document Parsing
        ↓
Provenance Extraction
        ↓
Provenance Normalization
        ↓
Provenance Metadata
        ↓
Evidence Retrieval / Candidate Generation
        ↓
RQ1: Provenance-aware Evidence Ranking
        ↓
RQ2: Evidence Sufficiency Evaluation
        ↓
Optional: Downstream QA / grounded answer generation
```

---

## 3. Bài toán nghiên cứu

Báo cáo tài chính có nhiều đoạn/bảng giống nhau về mặt ngữ nghĩa nhưng khác:
- công ty;
- kỳ báo cáo;
- năm/quý;
- báo cáo hợp nhất / công ty mẹ;
- loại báo cáo;
- bảng / dòng / cột;
- trang;
- kỳ so sánh.

Do đó semantic/dense retrieval có thể tìm đúng chủ đề nhưng sai provenance.

Provenance được dùng như tín hiệu bổ sung cho retrieval/reranking.

---

## 4. RQ1 — Evidence Ranking

### RQ1a — Gold / Accurate Provenance

**Câu hỏi:**  
Khi provenance metadata là chính xác, Soft Provenance Reranking có cải thiện chất lượng truy xuất bằng chứng so với Same-Information Hard Filtering và Semantic/Hybrid Retrieval hay không?

### RQ1b — Extracted / Uncertain Provenance

**Câu hỏi:**  
Khi provenance metadata được tự động trích xuất từ PDF và có độ không chắc chắn, Confidence-Aware Soft Provenance Reranking có cải thiện chất lượng truy xuất so với Same-Information Hard Filtering và có duy trì hiệu năng tốt hơn khi provenance bị nhiễu hay không?

---

## 5. Nguyên tắc Same-Information

Hard và Soft phải nhận **cùng lượng provenance metadata**.

Ví dụ đúng:

```text
Hard:
company + reporting_period + scope + statement_type

Soft:
company + reporting_period + scope + statement_type
```

Khác biệt chỉ nằm ở **cách sử dụng provenance**.

RQ1b có thể sử dụng confidence do provenance extractor sinh ra, nhưng không được cấp thêm gold information riêng cho Soft.

---

## 6. Gold Provenance vs Extracted Provenance

### Gold provenance
- được annotate/verify thủ công;
- được coi là ground truth;
- dùng cho RQ1a và evaluation.

### Extracted provenance
- do OCR/document parser + provenance extractor + normalizer tạo ra;
- có thể có confidence;
- có thể sai dù OCR text tương đối đúng;
- dùng cho RQ1b.

---

## 7. Candidate Retrieval

First-stage retrieval theo hướng:
- BM25;
- Dense retrieval;
- Hybrid BM25 + Dense.

Workflow:

```text
Query
  ↓
Base Hybrid Retriever
  ↓
Top-N candidate pool
  ↓
FREEZE candidate pool
  ↓
├── Baseline ranking
├── Hard provenance filtering
└── Soft provenance reranking
  ↓
Evaluation
```

Không để mỗi reranker nhận candidate pool khác nhau trong controlled experiment.

---

## 8. Hard Provenance Filtering

Hard Filtering dùng provenance như điều kiện nhị phân:

```text
match    → giữ
mismatch → loại
```

Rủi ro: nếu extracted provenance sai một field, gold evidence có thể bị loại hoàn toàn.

---

## 9. Soft Provenance Reranking

Dạng tổng quát:

```text
Score(q,e)
=
content_score(q,e)
+
λ × provenance_score(q,e)
```

Ví dụ:

```text
ProvScore(q,e)
=
w_company   S_company
+ w_period  S_period
+ w_scope   S_scope
+ w_statement S_statement
+ ...
```

Confidence-aware version có thể đưa confidence của extractor vào scoring.

> Không xem công thức trên là công thức cuối cùng nếu implementation mới thay đổi.

---

## 10. RQ2 — Evidence Sufficiency

RQ2 nằm sau evidence ranking.

Phân biệt:

- **Relevance:** evidence có liên quan đến câu hỏi.
- **Sufficiency:** tập evidence có đủ thông tin để suy ra câu trả lời.

Ví dụ:

```text
Question:
Tổng tài sản tăng bao nhiêu phần trăm từ 31/12/2024 đến 30/06/2025?

Evidence chỉ có:
30/06/2025 = X
```

Evidence này relevant nhưng chưa sufficient.

Cần ít nhất:
- X tại 30/06/2025;
- Y tại 31/12/2024;
- đúng row/metric;
- đúng scope/document;
- đúng kỳ.

---

## 11. Financial PDF / OCR / Table Rules

Có thể gặp:
- native PDF;
- scanned PDF;
- bảng dọc;
- bảng ngang;
- bảng nhiều cột;
- continuation table;
- header lặp;
- thuyết minh;
- bảng cân đối;
- KQKD;
- lưu chuyển tiền tệ.

Nguyên tắc đọc cell:

```text
VALUE = row identity + column identity + cell value
```

Ví dụ:

```text
Các khoản phải thu ngắn hạn
| 30/06/2025: 641.540.446.977
| 01/01/2025: 382.019.681.921
```

Không được lấy số mà làm mất column header.

Với scan ngang:
- phát hiện orientation;
- rotate nếu cần;
- không tin raw OCR order nếu layout đã bị phá.

---

## 12. Query Dataset Rules

Query cần:
- intended document rõ ràng;
- evidence tồn tại;
- xác định được gold evidence;
- không mơ hồ không cần thiết;
- không đòi thông tin ngoài document;
- period/company/scope nhất quán;
- đủ operands nếu là câu hỏi tính toán.

Workflow:

```text
proposal generation
→ query filtering / selection
→ schema normalization
→ evidence annotation
```

Nếu các batch query khác schema:
**normalize schema trước khi annotate**.

---

## 13. Evidence Annotation Workflow

Workflow hiện tại:

1. AI annotate batch.
2. ChatGPT kiểm tra batch.
3. Kiểm tra label/provenance/evidence.
4. Chỉ yêu cầu PDF/page image nếu extracted text không đủ chắc chắn.
5. Không yêu cầu PDF cho mọi batch.

Batch kiểm tra khoảng **40 records/lần**.

Khi review annotation phải chỉ rõ:
- record nào đúng;
- record nào cần sửa;
- field nào cần sửa;
- current value;
- proposed value;
- reason;
- PDF needed: YES/NO.

---

## 14. Khi nào cần PDF/page image?

Chỉ yêu cầu khi:
- OCR phá cấu trúc bảng;
- không xác định được row-column intersection;
- header bị mất;
- continuation table;
- trang xoay;
- hai cột bị trộn;
- không biết số thuộc kỳ nào;
- ambiguous statement type;
- bbox/text extraction có vẻ sai;
- text hiện tại không đủ xác định provenance.

Nếu cần PDF, chỉ rõ **document + page**.

---

## 15. Metrics

Các metric chính:
- Recall@K;
- MRR;
- nDCG@K.

Các K từng thảo luận:
- 5;
- 10;
- 20.

Có thể bổ sung Precision@K nếu cần.

Phải tách:
- Candidate-generation failure;
- Reranking failure.

Nếu gold evidence không có trong Top-N thì reranker không thể cứu được.

---

## 16. Hard Negatives

Đặc biệt quan tâm:
- đúng metric sai year;
- đúng company sai quarter;
- đúng period sai scope;
- đúng statement sai company;
- đúng row sai comparison column;
- cùng table sai cell;
- cùng số nhưng context khác.

Error analysis nên group theo provenance mismatch type.

---

## 17. Contribution Framing

Không trình bày contribution đơn thuần là:

> “So sánh Hard và Soft.”

Contribution nên framing theo:
1. trích xuất và chuẩn hóa provenance từ financial PDF;
2. mô hình hóa uncertainty/confidence của provenance tự động;
3. confidence-aware soft provenance reranking;
4. controlled same-information evaluation;
5. robustness analysis khi provenance bị lỗi/nhiễu;
6. liên kết evidence ranking với evidence sufficiency.

Phải tách:
- research contribution;
- engineering implementation.

---

## 18. Research Gap Rules

Khi viết literature review/research gap:
- ưu tiên foundational / peer-reviewed papers;
- không phụ thuộc quá nhiều preprint 2026;
- kiểm tra độ tin cậy nguồn;
- không claim “chưa ai làm” nếu chưa đủ bằng chứng.

Gap nên đi từ:

```text
financial PDF complexity
+ numeric/table retrieval limitations
+ provenance/source metadata
+ uncertain automatic extraction
+ vulnerability of hard constraints
→ need for soft, confidence-aware provenance use
```

---

## 19. Quy tắc làm việc với file

Khi có file mới:
- đọc file trước;
- dùng schema thực tế của file;
- không tự invent field;
- không ép về schema cũ;
- nếu file mới rõ ràng là version mới hơn thì ưu tiên file mới.

Nếu có xung đột:
1. instruction/file mới nhất;
2. phiên bản đề tài “Nghiên cứu xử lý OCR”;
3. Master Context;
4. proposal/thiết kế cũ.

---

## 20. Quy tắc khi check dataset

Kiểm tra tối thiểu:
- schema consistency;
- missing field;
- invalid label;
- duplicate;
- provenance consistency;
- period consistency;
- document consistency;
- evidence/query consistency;
- annotation consistency;
- suspicious OCR/table extraction.

Dataset lớn:
- thống kê lỗi trước;
- sau đó liệt kê record cần sửa.

---

## 21. Quy tắc trả lời

Ưu tiên:
- cụ thể;
- technical;
- actionable;
- nêu chính xác field cần sửa;
- phản biện như GVHD/reviewer;
- phát hiện sớm nguy cơ “chỉ là comparison”.

Khi nói:
- **gold** → human-verified ground truth;
- **extracted** → provenance tự động suy ra từ PDF;
- **hard** → same-information hard provenance filtering;
- **soft** → provenance-based soft reranking;
- **RQ1b** → uncertainty/noise + robustness của confidence-aware method.

---

## 22. Thứ tự ưu tiên hiện tại

1. Hoàn thiện và clean dataset.
2. Hoàn thiện gold provenance annotation.
3. Validate query ↔ evidence ↔ intended document.
4. Xây provenance extractor + normalizer.
5. Đánh giá extraction accuracy/confidence.
6. Build BM25/Dense/Hybrid candidate pool.
7. Freeze candidate pool.
8. Run RQ1a.
9. Run RQ1b.
10. Error analysis + robustness analysis.
11. RQ2 Evidence Sufficiency.
12. Optional downstream QA nếu còn thời gian.

---

## 23. Rule for future sessions

Khi bắt đầu chat mới:
- đọc MASTER_CONTEXT.md;
- đọc CURRENT_STATE.md;
- đọc DECISION_LOG.md;
- ưu tiên Current State và decision ACTIVE mới nhất khi có xung đột;
- không tự quay lại thiết kế DEPRECATED.

Không cần tóm tắt lại toàn bộ context; xử lý trực tiếp task tiếp theo.
