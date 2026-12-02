# Relative-header Temporal Gold — PDF-assisted annotation

## Phạm vi và nguyên tắc

- Đầu vào: 435 `table_row` records được tái dựng trên 48 trang của 6 PDF độc lập.
- Nguồn quyết định nhãn: PDF nguồn và hình học/OCR dùng để định vị bằng chứng trên đúng trang.
- Không dùng output SG-STR, C2, query period hoặc các trường period do parser sinh làm đáp án.
- Gold này chỉ xác nhận ánh xạ `value_index → cột nguồn → header → kỳ`; không chứng nhận độ đúng số học của raw OCR.
- Các PDF độc lập với corpus RQ1c cũ, nhưng 435 records đã được dùng trong audit/phát triển cơ chế reparse và header resolver. Vì vậy Gold này phù hợp cho development/error analysis, không được tự gọi là held-out test của phiên bản phương pháp đã điều chỉnh trên chính các trang này.

## Kết quả

- `HUMAN_APPROVED`: 435 records / 901 value mappings.
- `NEEDS_REVIEW`: 0 records.
- Số page groups đã xác minh: 48.

## Quyết định nguồn đáng chú ý

- ADP Q2/2025: dùng ngày in trong PDF là 31/03/2025 cho `Số cuối kỳ`; `Số đầu kỳ` nối với số liệu so sánh năm kết thúc 31/12/2024. Không dùng 01/04/2025 do parser suy ra.
- ADP Q2/2026: `Số cuối kỳ` là 30/06/2026; `Số đầu kỳ` nối với năm kết thúc 31/12/2025 theo ghi chú số liệu so sánh ở PDF.
- Các bảng có child headers `Số lượng/Giá trị`, `Giá gốc/Dự phòng`, `Giá trị sổ sách/Giá trị hợp lý` chỉ nhận kỳ từ parent header có phạm vi cột được nhìn thấy trực tiếp trên PDF.

## Phân bố theo tài liệu

| PDF | Approved records |
|---|---:|
| `AAM_Baocaotaichinh_6T_2026_Soatxet.pdf` | 95 |
| `AAM_Baocaotaichinh_Q2_2026.pdf` | 148 |
| `AAM_Baocaotaichinh_Q4_2025.pdf` | 152 |
| `ADP_Baocaotaichinh_6T_2025_Soatxet.pdf` | 13 |
| `ADP_Baocaotaichinh_Q2_2025.pdf` | 12 |
| `ADP_Baocaotaichinh_Q2_2026.pdf` | 15 |

## File đầu ra

- `relative_header_value_period_gold.jsonl`: các record đã có ánh xạ đầy đủ và duy nhất.
- `relative_header_value_period_need_review.jsonl`: các record chưa đủ bằng chứng; không được tính là negative.
- `relative_header_value_period_gold_manifest.json`: hash đầu vào/đầu ra và thống kê toàn vẹn.

Gold sealed 479 records hiện có không bị thay đổi bởi lần annotation này.
