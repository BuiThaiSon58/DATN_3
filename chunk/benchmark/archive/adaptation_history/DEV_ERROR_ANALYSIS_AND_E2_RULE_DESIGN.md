# SG-STR — Adaptation split, dev error analysis and E2 rule design

## 1. Vai trò dữ liệu

Tập deferred cũ được chuyển thành **adaptation benchmark** và chia theo PDF, tách doanh nghiệp giữa hai phía:

- `adaptation/dev`: 20 PDF, 19 PDF có table rows, 1.926 Gold rows được duyệt. Được phép đọc Gold/PDF và dùng để thiết kế E2.
- `adaptation/test`: 15 PDF, 14 PDF có table rows, 997 Gold rows được duyệt. Chỉ dùng để kiểm tra tổng quát hóa nội bộ sau khi chốt một vòng thay đổi; không dùng trong báo cáo này.
- Dev gồm ABI, BCE, FPT, HPG và PDF `vi_*`; test gồm BID, GAS, VTP.

Việc chia theo doanh nghiệp tránh để cùng một template báo cáo xuất hiện ở cả dev và test. Tập độc lập chính thức sẽ được xây dựng riêng sau khi khóa SG-STR.

## 2. Kết quả Semantic V3 hiện tại trên adaptation-dev

| Metric | Kết quả |
|---|---:|
| Gold rows được đánh giá | 1.926 |
| Đúng trước SG-STR | 1.120 (58,15%) |
| Initial mismatches | 806 |
| Mismatch sửa đúng | 193/806 (23,95%) |
| False corrections | 0 |
| Đúng sau SG-STR | 1.313 (68,17%) |
| Final mismatches | 613 |
| E1 PASS | 1.912/1.936 (98,76%) |
| E2 PASS | 923/1.936 (47,68%) |
| KEEP_VERIFIED / RECONCILE / ABSTAIN | 698 / 225 / 1.013 |

Kết quả xác nhận safety hiện tốt nhưng coverage của E2 thấp. Nút thắt chính không phải E1 hoặc thiếu schema; nó nằm ở việc thu thập, ghép scope và materialize temporal semantics.

## 3. Phân rã ABSTAIN

| Failure reason | Tổng ABSTAIN | Initial mismatch | Vốn đúng |
|---|---:|---:|---:|
| `HEADER_CONTEXT_INCOMPLETE` | 459 | 236 | 223 |
| `DURATION_CUE_SCOPE_UNVERIFIED` | 245 | 61 | 184 |
| `RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED` | 204 | 204 | 0 |
| `OCR_DATE_TOKEN_INVALID` | 61 | 55 | 6 |
| `E1_NOT_SUCCESSFUL` | 21 | 9 | 12 |
| `PARENT_ASSIGNMENT_AMBIGUOUS` | 7 | 7 | 0 |
| `RANGE_START_UNVERIFIED` | 4 | 4 | 0 |
| `TABLE_AS_OF_DATE_MISSING` | 3 | 3 | 0 |

Trong 613 final mismatches:

- 350 records chủ yếu có bare year/year-only child headers.
- 210 records dùng `Năm nay/Năm trước` hoặc `Kỳ này/Kỳ trước`.
- 8 records có duration cue nhưng composition chưa hoàn chỉnh.
- 6 records dùng relative balance headers.
- 5 records có explicit date nhưng chưa hoàn thành RANGE hoặc scope.

## 4. Nguyên nhân theo pipeline thực tế

### 4.1. Bare year không được ghép với header cha

Các child headers như `năm 2026`, `năm 2025` tồn tại và có geometry, nhưng E2 chưa thu thập hoặc xác minh được cue ở dòng phía trên, ví dụ `Ngày 30 tháng 06`, `Lũy kế từ đầu năm đến cuối kỳ này`, hoặc tiêu đề báo cáo.

Hậu quả là cùng một year token có thể đại diện cho POINT hoặc RANGE. E2 giữ ABSTAIN là đúng theo safety, nhưng collector/composer chưa tận dụng hết bằng chứng nguồn.

### 4.2. Relative comparative header thiếu table-scoped base period

204 initial mismatches dùng `Năm nay/Năm trước` hoặc `Kỳ này/Kỳ trước`. E2 nhận diện quan hệ so sánh nhưng chưa chứng minh được base period thuộc đúng bảng. Nhóm này tập trung mạnh trong các PDF BCE.

Không được giải quyết bằng cách áp reporting period của tài liệu cho mọi bảng. Cần một cue cục bộ hoặc statement/table scope chứng minh bảng là quý, YTD, bán niên hay năm.

### 4.3. OCR date normalization chưa ghép token đa dòng

55 mismatch bị `OCR_DATE_TOKEN_INVALID`. Phần lớn vẫn có year token hợp lệ, nhưng ngày/tháng nằm ở dòng hoặc token khác, hoặc OCR làm hỏng dấu phân cách. Đây là lỗi collection/normalization, không phải bằng chứng PDF thực sự mơ hồ.

### 4.4. Duration cue có nhưng scope chưa xác minh

61 mismatch và 184 provenance vốn đúng bị chặn bởi `DURATION_CUE_SCOPE_UNVERIFIED`. E2 nhìn thấy duration cue ở page/table context nhưng chưa chứng minh parent span bao phủ đúng numeric columns.

### 4.5. Bảng bốn cột bị mất parent grouping

7 records ABI có bốn child headers `Năm 2025/Năm 2024` lặp hai lần. Gold chứa cả YTD và quarter ranges. Không thể phân giải chỉ từ year token; cần dựng hai parent groups theo geometry. C8 phải tiếp tục chặn nếu grouping không duy nhất.

### 4.6. E1 không phải nút thắt chính

Chỉ 21 approved records ABSTAIN do E1, trong đó 9 là initial mismatches. Nên audit riêng các row có nhãn tổng hợp hoặc bảng dày đặc, nhưng không cần thay đổi trọng số E1 trong vòng E2 này.

## 5. Thiết kế quy tắc E2 đề xuất

### Rule E2-S1 — Scoped multiline header composition

Xây dựng đường dẫn có truy vết:

`table region → parent/header line(s) → child year/date → numeric column`.

Điều kiện phát hành:

- Mọi node có token IDs hoặc bbox nguồn.
- Parent span giao với đúng nhóm numeric columns.
- Quan hệ parent–child duy nhất theo geometry.
- Không dùng year token đơn lẻ để quyết định POINT/RANGE.

Nếu có nhiều phép ghép hợp lệ, trả `ABSTAIN(PARENT_ASSIGNMENT_AMBIGUOUS)`.

### Rule E2-S2 — Table-scoped relative comparative resolver

`Năm nay/Năm trước` và `Kỳ này/Kỳ trước` chỉ được materialize khi xác minh được base period của chính bảng:

1. Ưu tiên explicit parent cue trong table region.
2. Sau đó mới dùng statement/page cue nếu bbox hoặc section boundary chứng minh scope.
3. Document reporting period chỉ là fallback có điều kiện; không broadcast qua nhiều bảng.
4. Previous period được dịch theo cùng loại kỳ và lịch tài chính, không trừ cố định 365 ngày.

Nếu không xác minh được base-period type hoặc scope, giữ `RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED`.

### Rule E2-S3 — Source-preserving OCR date reconstruction

Cho phép ghép date expression từ các token/dòng kề nhau khi:

- Các token nằm trong cùng header cell hoặc cùng column span.
- Thứ tự token theo geometry tạo đúng một biểu thức ngày hợp lệ.
- Chuỗi sau normalization vẫn truy ngược được về token IDs/bbox.
- Không thay đổi chữ số ngoài các phép chuẩn hóa OCR đã công bố.

Nếu có hơn một ngày hợp lệ hoặc token nằm ngoài scope, không phát hành.

### Rule E2-S4 — Duration scope verifier

Duration cue như `Quý II`, `6 tháng`, `9 tháng`, `lũy kế`, `cho năm kết thúc` phải được gắn với một parent group cụ thể. Chỉ tạo RANGE khi:

- Duration type được xác minh.
- Endpoint của từng child column được xác minh.
- Start date được xác định duy nhất theo duration và fiscal calendar đã xác minh.
- Parent coverage đạt C8.

Không suy RANGE chỉ từ endpoint hoặc tên file.

### Rule E2-S5 — Four-column parent-group reconstruction

Với child year lặp lại, trước tiên cluster numeric columns theo khoảng cách ngang và parent-span overlap. Mỗi group phải có parent cue riêng, ví dụ `Quý` và `Lũy kế`.

- Không broadcast một parent sang group còn lại.
- Không ghép chéo start/end giữa cột.
- Nếu một group thiếu parent, atomic finalization giữ ABSTAIN toàn record.

### Rule E2-S6 — Explicit opening/end snapshot resolver

`Số cuối kỳ/Số đầu năm` chỉ phát hành POINT khi table/report as-of date và fiscal opening date được xác minh đúng scope. `Số đầu kỳ` không tự động đồng nghĩa đầu quý. Nếu thiếu table as-of date, giữ `TABLE_AS_OF_DATE_MISSING`.

## 6. Thứ tự triển khai

1. S1 + S3: sửa collection/composition và OCR normalization có truy vết.
2. S4 + S5: duration semantics và parent-group coverage.
3. S2: relative comparative resolver dựa trên table-scoped base period.
4. S6: hoàn thiện nhóm relative snapshot nhỏ.
5. Chạy regression trên adaptation-dev và legacy regression set sau mỗi thay đổi.
6. Chỉ sau khi chốt một vòng rule mới chạy adaptation-test; không sửa rule trực tiếp theo lỗi test.

## 7. Tiêu chí nghiệm thu vòng cải tiến

- Mismatch recovery trên dev tăng nhưng false corrections vẫn bằng 0 hoặc được báo cáo rõ.
- Mọi emitted period có value–column–header trace đầy đủ.
- Không giảm C7/C8 hoặc broadcast parent cue.
- Các record vốn đúng không bị RECONCILE sai.
- Failure reasons phân biệt rõ collection, scope, semantic, completion và upstream.
- Adaptation-test chỉ được mở sau khi code/config của vòng cải tiến được chốt.

