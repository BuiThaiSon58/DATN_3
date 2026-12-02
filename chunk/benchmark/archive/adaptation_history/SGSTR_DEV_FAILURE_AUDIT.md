# Audit lỗi SG-STR trên adaptation-dev

## 1. Phạm vi và nguyên tắc

Audit này chỉ sử dụng tập `adaptation/dev`. Tập `adaptation/test` chưa được chạy và không được dùng để thiết kế quy tắc.

- Inference: SG-STR Semantic V3, không truy cập Gold.
- Hậu kiểm: đối chiếu output với 1.926 record Gold `HUMAN_APPROVED` đã xác minh từ PDF.
- Đối tượng audit sâu: 613 record vẫn sai sau SG-STR.
- Candidate pool, chunk, PDF và Gold không bị sửa.

Các con số trong báo cáo là **OBSERVED** từ artifacts. Nhận định về nguyên nhân và thứ tự sửa là **INFERRED** từ transition, reason code và evidence trace; không được dùng thay cho xác minh PDF ở vòng phát triển quy tắc.

## 2. Kết quả tổng thể

| Chỉ số | Kết quả |
|---|---:|
| Gold records | 1.926 |
| Extracted đúng ban đầu | 1.120 |
| Initial mismatches | 806 |
| Mismatch được sửa đúng | 193/806 (23,95%) |
| Final correct | 1.313/1.926 (68,17%) |
| Final mismatches | 613 |
| False correction theo định nghĩa hiện tại | 0 |

Phân rã quyết định theo tính đúng cuối cùng:

| Quyết định | Đúng cuối cùng | Sai cuối cùng | Tổng |
|---|---:|---:|---:|
| `ABSTAIN` | 425 | 579 | 1.004 |
| `KEEP_VERIFIED` | 695 | 3 | 698 |
| `RECONCILE` | 193 | 31 | 224 |

Điểm cần lưu ý: `false_correction=0` không đồng nghĩa mọi `RECONCILE` đều đúng. Có 31 record vốn sai được thay bằng một period set khác nhưng vẫn không khớp Gold. Ngoài ra có 3 record sai được phát hành `KEEP_VERIFIED`. Vì vậy, audit safety phải xem cả **wrong publication**, không chỉ false correction trên những record vốn đúng.

## 3. SG-STR thất bại ở đâu?

Trong 613 final mismatches:

| Giai đoạn lỗi | Records | Tỷ lệ |
|---|---:|---:|
| E2 — kiểm tra scope | 272 | 44,37% |
| E2 — composition header | 236 | 38,50% |
| E2 — chuẩn hóa nguồn/ngày OCR | 55 | 8,97% |
| E2 — phát hành semantic sai | 34 | 5,55% |
| E1 — không định vị duy nhất | 9 | 1,47% |
| E2 — hoàn thiện period | 7 | 1,14% |

**Kết luận chính:** 604/613 lỗi (98,53%) xảy ra sau E1. Nút thắt không phải chủ yếu là định vị dòng, mà là E2 chưa ghép và phân giải đúng cấu trúc temporal của bảng.

### 3.1. Chi tiết reason code

| Reason code | Records | Diễn giải |
|---|---:|---|
| `HEADER_CONTEXT_INCOMPLETE` | 236 | E2 có dòng/cột nhưng chưa tạo được header path đủ để phát hành kỳ. |
| `RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED` | 204 | Có nhãn quan hệ như năm/kỳ hiện tại–so sánh nhưng chưa chứng minh được scope cấp bảng. |
| `DURATION_CUE_SCOPE_UNVERIFIED` | 61 | Có duration cue nhưng quan hệ của cue với các cột chưa được xác minh. |
| `OCR_DATE_TOKEN_INVALID` | 55 | Token ngày tồn tại nhưng normalization không tạo được ngày hợp lệ. |
| Wrong `RECONCILE` | 31 | E2 phát hành period set nhưng sai loại kỳ, sai start hoặc thiếu kỳ so sánh. |
| E1 `NO_UNIQUE_ROW_MATCH` | 9 | Không chọn được một dòng nguồn duy nhất. |
| `PARENT_ASSIGNMENT_AMBIGUOUS` | 7 | Không xác định duy nhất parent header chi phối cột nào. |
| `RANGE_START_UNVERIFIED` | 4 | Có ngữ nghĩa khoảng/end nhưng chưa xác minh start. |
| Wrong `KEEP_VERIFIED` | 3 | E2 đồng ý với Extracted dù Extracted không khớp Gold. |
| `TABLE_AS_OF_DATE_MISSING` | 3 | Không tìm được ngày snapshot đúng scope. |

### 3.2. Sai sót khi hệ thống vẫn phát hành kết quả

34 record sai không phải ABSTAIN:

- 31 `RECONCILE` sai: 22 record tập trung trong `BCE_Baocaotaichinh_Q2_2025_Congtyme.pdf`, 4 trong BCE Q3/2026, 3 trong HPG Q4/2024 và 2 trong BCE Q1/2025 hợp nhất.
- 3 `KEEP_VERIFIED` sai: đều thuộc `ABI_Baocaotaichinh_Q3_2025.pdf`, trang 20.

Các mẫu đã quan sát:

- Gold là lũy kế H1 nhưng E2 phát hành riêng Q2 (`01/04–30/06`).
- Gold có hai kỳ so sánh nhưng E2 chỉ phát hành một kỳ.
- Gold là `POINT_IN_TIME` nhưng E2 phát hành `RANGE`.
- Extracted dùng ngày đầu năm/end date nhưng E2 giữ nguyên dù loại kỳ hoặc năm so sánh sai.

Đây là nhóm cần sửa trước vì ảnh hưởng trực tiếp đến safety: hệ thống không từ chối mà phát hành một provenance không đúng.

## 4. Bằng chứng nguồn có tồn tại không?

Toàn bộ 613 record có Gold mapping kèm token hoặc bbox nguồn cho từng value. Điều này chỉ chứng minh rằng người annotation đã tìm thấy bằng chứng trong PDF; **không có nghĩa inference được phép đọc Gold**, và cũng không chứng minh OCR hiện tại đã thu thập được đầy đủ bằng chứng ấy.

Tuy vậy, đối chiếu trace cho thấy phần lớn lỗi không phải “PDF không có thông tin”, mà là SG-STR chưa biến thông tin nguồn thành header path và canonical period đúng:

- `HEADER_CONTEXT_INCOMPLETE`: Gold có 504 value mappings; 398 mappings là RANGE và 106 là POINT.
- `RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED`: 408 mappings, trong đó 376 RANGE.
- `DURATION_CUE_SCOPE_UNVERIFIED`: 122 mappings, gồm 56 RANGE và 66 POINT.
- `OCR_DATE_TOKEN_INVALID`: 110 mappings, gồm 66 RANGE và 44 POINT.

Vì thế không được giải quyết bằng cách mặc định mọi ngày là POINT hoặc broadcast một duration cue cho toàn bảng. Cần phục hồi đúng quan hệ `table → parent → child → numeric column` rồi mới phân giải semantics.

## 5. Mức độ tập trung theo cấu trúc/PDF

Các cụm lớn nhất trong 613 mismatch:

- ABI 6T/2026: 73 `HEADER_CONTEXT_INCOMPLETE`, 61 `DURATION_CUE_SCOPE_UNVERIFIED`, 24 lỗi OCR ngày.
- BCE Q3/2026 hợp nhất: 50 relative-scope failures.
- BCE 6T/2026 riêng: 45 relative-scope failures.
- FPT Q2/2024 riêng: 44 header-context failures.
- BCE Q1/2024 riêng: 31 relative-scope failures.
- FPT Q3/2024 riêng: 30 header-context failures.
- BCE Q1/2025 riêng: 29 relative-scope failures.

Kết quả này cho thấy lỗi lặp theo template bảng. Một quy tắc tổng quát đúng scope có thể giải quyết nhiều record, nhưng hiệu quả trên dev không chứng minh khả năng tổng quát hóa sang công ty/template chưa thấy.

## 6. Chẩn đoán theo từng thành phần

### E1 — định vị dòng nguồn

- Chỉ 9/613 final mismatches không có unique row match.
- E1 không phải nút thắt chính trong population hiện tại.
- Không có căn cứ ưu tiên tối ưu lại trọng số E1 trước khi sửa E2.

### E2 — header collection và composition

- 236 lỗi trực tiếp ở `HEADER_CONTEXT_INCOMPLETE`.
- Một ví dụ đã quan sát: OCR chứa hai ngày trên cùng dòng; composer gán cả dòng làm parent cho cột đầu và để cột sau không có parent.
- Bare year hoặc child year đã được đọc, nhưng thiếu quan hệ riêng giữa ngày/thời lượng và từng numeric column.

### E2 — scope validation

- 272 lỗi, là nhóm lớn nhất.
- Hệ thống nhìn thấy cue nhưng chưa chứng minh cue chi phối đúng cột hoặc đúng bảng.
- Không nên giảm C7/C8 hoặc broadcast cue để tăng coverage; cần cải thiện evidence collection và span reconstruction.

### E2 — normalization

- 55 lỗi OCR ngày, nhỏ hơn lỗi composition/scope nhưng vẫn đủ lớn để xử lý độc lập.
- Chỉ nên sửa bằng phép chuẩn hóa có thể truy ngược token nguồn; không tự điền ngày từ query hoặc Gold.

### E2 — semantic publication

- 34 record được phát hành sai, quan trọng hơn về safety so với các ca ABSTAIN.
- Cần bắt buộc atomic completeness: đủ period cho mọi value và đúng semantic type trước khi `KEEP_VERIFIED`/`RECONCILE`.

## 7. Thứ tự xử lý đề xuất

1. **Chặn wrong publication (34 record).** Kiểm tra đủ số value, đủ cột so sánh, loại POINT/RANGE và start/end trước khi phát hành.
2. **Scoped Header Composition.** Tách multiline/two-date header thành parent–child path riêng cho từng cột, giữ token/bbox và column span.
3. **Relative Period Relationship Resolver.** Chỉ dịch current/comparative period khi current period type, fiscal calendar và quan hệ cột đều được xác minh.
4. **Duration scope verifier.** Khôi phục cue thuộc parent/multiline header mà không broadcast sang cột ngoài phạm vi.
5. **OCR date normalization có truy vết.** Xử lý token ngày lỗi nhưng không suy kỳ từ tên file/query.
6. **E1 residual audit.** Xử lý riêng 9 record sau khi các lỗi E2 lớn đã ổn định.

## 8. Artifacts

- `dev/sgstr_semantic/failure_audit.csv`: 613 record, một dòng cho mỗi final mismatch.
- `dev/sgstr_semantic/failure_audit_summary.json`: thống kê máy đọc được.
- `adaptation/audit_sgstr_dev_failures.py`: script tái tạo audit từ artifacts hiện có.

Tập `adaptation/test` vẫn chưa có output SG-STR và chưa được dùng để chọn hoặc sửa quy tắc.
