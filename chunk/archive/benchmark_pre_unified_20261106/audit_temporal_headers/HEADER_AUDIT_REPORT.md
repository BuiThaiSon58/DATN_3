# Audit temporal headers trên benchmark mới

> AAM 6T/2026 trang 10 đã được kiểm tra trực tiếp trên ảnh PDF và lưu trong `pdf_verified_cases.jsonl`. Các candidate khác giữ cấp bằng chứng do script ghi; `READ_OK` không đồng nghĩa đã duyệt trực quan.

## Phạm vi

- Đã quét **3281 chunks** trên **815 trang có chunk**: 496 table rows và 2785 text chunks.
- **1022 value-level headers** thuộc 479 structured rows.
- Việc quét text chỉ phát hiện candidate header; chưa coi đó là mapping vì chưa có bbox cột.

## Coverage của structured headers

- Rule classes: `{"EXPLICIT_POINT": 362, "EXPLICIT_QUARTER": 142, "ENDPOINT_WITH_STATEMENT_CONTEXT": 216, "EXPLICIT_RANGE": 102, "NON_TEMPORAL_FALSE_TABLE": 34, "YEAR_ONLY": 166}`.
- Status: `{"COVERED_DIRECT": 606, "NEEDS_DURATION_OR_TABLE_SEMANTICS": 216, "NOT_APPLICABLE": 34, "NEEDS_PARENT_OR_STATEMENT_CONTEXT": 166}`.
- Header structured hoàn toàn ngoài ontology: **0**; chi tiết `{}`.

`YEAR_ONLY` và endpoint trên flow statement không được coi là tự giải quyết: chúng cần parent/duration hoặc reporting context.

## Relative headers quan sát trong text chunks

- Unique candidates sau khử trùng lặp: **107**.
- Các candidate này nằm trên **76 trang**.
- Phân loại: `{"END_OF_PREVIOUS_FISCAL_YEAR": 2, "END_PERIOD__BEGIN_YEAR": 64, "YEAR_TO_REPORTING_END": 6, "CURRENT__PREVIOUS_PERIOD": 5, "END_PERIOD_ONLY": 10, "SAME_PERIOD_PREVIOUS_YEAR": 2, "END_PERIOD__BEGIN_PERIOD": 18}`.
- HIGH/MEDIUM candidates: **103**; trong đó **99** nằm trên trang chưa có table row và cần reparse.
- Theo trang: **74** trang HIGH/MEDIUM; **71** trang chưa có table row.
- Nguồn context dự kiến: `{"CURRENT_PAGE": 85, "PREVIOUS_PAGE": 3, "DOCUMENT_HEADER_OR_FIRST_PAGE": 19}`.

- Đọc trang PDF: `{"READ_OK": 107}`.
- Cấp bằng chứng: `{"OBSERVED_OCR_PDF_PAGE_READ": 77, "PDF_TEXT_LAYER_CONFIRMED": 30}`.

## Các trường hợp không được tự động suy luận

- `Số cuối kỳ/Số đầu năm`: cần reporting endpoint, fiscal calendar và snapshot semantics.
- `Số cuối kỳ/Số đầu kỳ`: cần interval riêng của bảng; đầu kỳ không luôn đồng nghĩa đầu năm.
- `Kỳ này/Kỳ trước`: cần PDF định nghĩa kỳ trước là kỳ liền trước hay cùng kỳ năm trước.
- `Cùng kỳ năm trước`: phải xác định kỳ hiện tại của cùng nhóm cột trước khi dịch một năm.
- `Lũy kế từ đầu năm`: cần fiscal start và reporting endpoint.
- Trang continuation không lặp header: chỉ kế thừa trang trước khi có bằng chứng continuation.

## Danh sách HIGH/MEDIUM cần xử lý

| Document | Trang | Candidate | Có table row | Nguồn context |
|---|---:|---|---|---|
| AAM_Baocaotaichinh_6T_2026_Soatxet | 7 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 8 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 9 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 10 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 11 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 14 | CURRENT__PREVIOUS_PERIOD | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 27 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 28 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 29 | CURRENT__PREVIOUS_PERIOD | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 29 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 29 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 29 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 29 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 30 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 30 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 31 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 32 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 32 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 32 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 32 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 33 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 33 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 34 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 34 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 35 | CURRENT__PREVIOUS_PERIOD | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 35 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 35 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 35 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 35 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 36 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 36 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 37 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 38 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 39 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 41 | YEAR_TO_REPORTING_END | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 42 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 43 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 44 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 45 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 45 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_6T_2026_Soatxet | 45 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 2 | END_PERIOD__BEGIN_YEAR | không | PREVIOUS_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 3 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 4 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 5 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 9 | CURRENT__PREVIOUS_PERIOD | không | PREVIOUS_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 14 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 15 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 17 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 18 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 19 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 21 | END_PERIOD__BEGIN_YEAR | có | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q2_2026 | 24 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 2 | END_PERIOD__BEGIN_YEAR | không | PREVIOUS_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 3 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 4 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 5 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 9 | CURRENT__PREVIOUS_PERIOD | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 12 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 12 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 13 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 13 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 13 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 15 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 16 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 16 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 17 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 19 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 20 | END_PERIOD__BEGIN_YEAR | có | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 23 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAM_Baocaotaichinh_Q4_2025 | 25 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| AAT_Baocaotaichinh_Q2_2025_Hopnhat | 30 | END_PERIOD__BEGIN_YEAR | không | DOCUMENT_HEADER_OR_FIRST_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 11 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 12 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 13 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 23 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 23 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 24 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 24 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 27 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 27 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 28 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_6T_2025_Soatxet | 30 | END_PERIOD__BEGIN_YEAR | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 8 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 9 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 10 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 20 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 21 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 24 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 24 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 26 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 31 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2025 | 32 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 23 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 23 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 24 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 24 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 27 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 27 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 29 | END_PERIOD__BEGIN_PERIOD | có | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 29 | END_PERIOD__BEGIN_PERIOD | có | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 34 | END_PERIOD_ONLY | không | CURRENT_PAGE |
| ADP_Baocaotaichinh_Q2_2026 | 35 | END_PERIOD__BEGIN_PERIOD | không | CURRENT_PAGE |

## Giới hạn

Các text candidates được ghi `OBSERVED_IN_OCR_TEXT_NOT_COLUMN_ALIGNED`. Chúng chưa phải `PDF_VERIFIED` và có thể là nội dung dòng/narrative thay vì header. Cần table reparse và kiểm tra geometry trước khi dùng để phát hành period.
