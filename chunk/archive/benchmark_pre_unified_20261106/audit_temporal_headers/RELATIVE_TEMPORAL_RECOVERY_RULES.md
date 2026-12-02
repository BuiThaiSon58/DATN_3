# Bộ quy tắc bổ sung khôi phục temporal header

## 1. Phạm vi và nguyên tắc

Bộ quy tắc này mở rộng E2 của SG-STR cho các header không ghi đầy đủ ngày, nhưng không thay
đổi E1. Chunking chỉ phát hiện raw header, geometry và parent/child scope; việc phát hành kỳ
canonical hoặc `ABSTAIN` được thực hiện trong SG-STR. Mọi kỳ phát hành phải truy được về PDF
nguồn. Không dùng query, Gold hoặc output C2 để tạo kỳ.

Thứ tự ưu tiên bằng chứng:

1. ngày bắt đầu–kết thúc ghi rõ trong header;
2. duration cue cùng ngày kết thúc;
3. header tương đối cùng reporting context được trích từ PDF;
4. không đủ bằng chứng thì `ABSTAIN`.

Ngày hoặc range ghi rõ không được bị reporting metadata ghi đè. Metadata chỉ hợp lệ khi có
`source=PDF_DOCUMENT_HEADER` hoặc bằng chứng PDF tương đương; tên file và query không đủ.

## 2. Document temporal context bắt buộc

```json
{
  "reporting_period": {
    "type": "QUARTER|HALF_YEAR|NINE_MONTH|YEAR|CUSTOM",
    "start": "YYYY-MM-DD",
    "end": "YYYY-MM-DD"
  },
  "fiscal_calendar": {
    "start": "MM-DD",
    "end": "MM-DD"
  },
  "statement_type": "BALANCE_SHEET|INCOME_STATEMENT|CASH_FLOW|NOTES",
  "source_text": "...",
  "source_page": 1,
  "source_bbox": null,
  "status": "PDF_VERIFIED|SOURCE_EXTRACTED|UNKNOWN"
}
```

Nếu không xác định được fiscal calendar thì không được mặc định năm tài chính bắt đầu 01/01.

## 3. Quy tắc trực tiếp

| ID | Header | Kết quả |
|---|---|---|
| T1 | Ngày cụ thể | `POINT_IN_TIME(date)` khi statement/table semantics là snapshot |
| T2 | Start–end cụ thể | `RANGE(start,end)` |
| T3 | Quý N/YYYY | `RANGE` của riêng quý N |
| T4 | N tháng kết thúc ngày D | Suy start từ D theo duration đã ghi |
| T5 | Từ đầu năm đến D | `RANGE(fiscal_year_start,D)` |

Một ngày kết thúc đơn độc không đủ để phân biệt POINT, quý riêng, H1 hoặc YTD.

## 4. Quy tắc header tương đối

| ID | Semantic | Biến thể | Điều kiện | Kết quả |
|---|---|---|---|---|
| R1 | `END_OF_REPORTING_PERIOD` | Số cuối kỳ, cuối kỳ | reporting end xác minh; snapshot semantics | `POINT_IN_TIME(reporting_end)` |
| R2 | `BEGINNING_OF_FISCAL_YEAR` | Số đầu năm, đầu năm | fiscal start xác minh | `POINT_IN_TIME(fiscal_year_start)` |
| R3 | `BEGINNING_OF_PERIOD` | Số đầu kỳ, đầu kỳ | interval của chính bảng xác minh | `POINT_IN_TIME(table_interval_start)` |
| R4 | `CURRENT_REPORTING_PERIOD` | Kỳ này, kỳ hiện tại | flow statement và duration xác minh | `RANGE(reporting_start,reporting_end)` |
| R5 | `SAME_PERIOD_PREVIOUS_YEAR` | Cùng kỳ năm trước | kỳ hiện tại của cùng nhóm cột xác minh | dịch cả start/end hoặc point lùi một năm |
| R6 | `PREVIOUS_PERIOD` | Kỳ trước | quan hệ “previous” được định nghĩa trên PDF | kỳ liền trước cùng duration; nếu không rõ thì abstain |
| R7 | `YEAR_TO_REPORTING_END` | Lũy kế từ đầu năm đến cuối kỳ này | fiscal start và reporting end xác minh | `RANGE(fiscal_year_start,reporting_end)` |
| R8 | `END_OF_PREVIOUS_FISCAL_YEAR` | Cuối năm trước | fiscal calendar xác minh | `POINT_IN_TIME(previous_fiscal_year_end)` |
| R9 | `END_OF_PREVIOUS_PERIOD` | Cuối kỳ trước | interval trước được bảng/PDF định nghĩa | endpoint của interval đó; nếu không rõ thì abstain |

## 5. Phân biệt snapshot và flow

- `BALANCE_SHEET`: các cột cuối kỳ/đầu năm là `POINT_IN_TIME`.
- `INCOME_STATEMENT` và `CASH_FLOW`: số liệu kỳ hiện tại/cùng kỳ thường là `RANGE`, nhưng
  phải có duration hoặc reporting-period type từ nguồn.
- `NOTES`: không kế thừa máy móc statement type của tài liệu. Phải xác định bảng ghi số dư
  tại thời điểm hay biến động trong kỳ.

Reporting end chỉ cung cấp endpoint. Start chỉ được suy khi duration/fiscal semantics đã rõ.

## 6. Bảng nhiều nhóm kỳ

Một reporting period cấp tài liệu không đủ cho bảng đồng thời chứa “Quý” và “Lũy kế”. Mỗi
parent header phải có bbox và tập child columns riêng. C8 kiểm tra coverage; C7 chặn mọi
relative resolution xung đột với ngày/range ghi rõ.

## 7. Ngữ cảnh trang trước và đầu tài liệu

- Dùng trang hiện tại trước.
- Chỉ đọc trang trước khi bảng tiếp trang hoặc header bị lược bỏ.
- Dùng đầu tài liệu cho reporting period/fiscal calendar cấp báo cáo.
- Không dùng một header của bảng khác trên trang trước nếu không có tín hiệu continuation.
- Mọi phép kế thừa phải lưu `source_page`, `source_bbox` và quan hệ `CONTINUED_FROM_PAGE`.

## 8. Điều kiện bắt buộc phải abstain

- reporting context chỉ đến từ tên file/query;
- không biết fiscal calendar;
- “kỳ trước” không phân biệt được kỳ liền trước và cùng kỳ năm trước;
- header tương đối không có phạm vi cột duy nhất;
- statement/table semantics không phân biệt được POINT và RANGE;
- ngày rõ ràng xung đột với reporting context;
- suy start chỉ từ endpoint mà không có duration;
- bảng chỉ tồn tại dưới dạng text chunk, chưa có value–column mapping.

Các trang mục lục hoặc bảng phi tài chính bị detector nhận nhầm thành `table_row` phải được
loại ở bước table-type validation; không áp dụng temporal recovery cho các chuỗi ngày/năm
trong mục lục.

## 9. Output truy vết tối thiểu

Mỗi mapping phải lưu `value_index`, raw value, source column, raw child/parent header,
reporting-context evidence, phép biến đổi được dùng, canonical period và C7/C8 result.

