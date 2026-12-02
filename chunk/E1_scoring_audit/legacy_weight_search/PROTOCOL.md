# Experimental Protocol — E1 Source Row Localization

## 1. Phản biện thực nghiệm cũ

Kết quả cũ chưa đủ để kết luận baseline là tối ưu vì nhãn `SOURCE_ANCHOR_CONSENSUS` được tạo từ chính B/L/V, 38 ca khó bị loại, candidate Top-5 phụ thuộc baseline và held-out đã được mở. Điều này có thể tạo circular evaluation, selection bias và candidate bias. Trường hợp R100357 phải được audit riêng trong Gold mới; không được giải quyết bằng output cũ.

## 2. Quy trình tổng thể

### Bước 1 — Tạo Gold định vị dòng nguồn

- **Mục đích:** xác định reference độc lập cho E1.
- **Dữ liệu đầu vào:** `gold_worklist.jsonl` và PDF nguồn.
- **Phương pháp:** đối chiếu trực quan nhãn dòng, chuỗi giá trị, vị trí và cấu trúc bảng; không xem B/L/V/T, temporal Gold hoặc prediction.
- **Đầu ra:** `UNIQUE_MATCH`, `NO_MATCH`, `AMBIGUOUS` hoặc `UNRESOLVED`, kèm bbox và text nguồn khi có.
- **Kiểm tra tính hợp lệ:** kiểm tra chéo toàn bộ ca khó và một mẫu ngẫu nhiên; bất đồng giữ `UNRESOLVED` cho tới khi xử lý.
- **Tiêu chí hoàn thành:** không còn trường bắt buộc bị thiếu ở record đã `RESOLVED`; `AMBIGUOUS` và `UNRESOLVED` không bị đổi thành negative.

### Bước 2 — Khóa population và split

- **Mục đích:** ngăn leakage giữa lựa chọn tham số và đánh giá cuối.
- **Dữ liệu đầu vào:** Gold đã review và metadata PDF/doanh nghiệp.
- **Phương pháp:** toàn bộ 20 PDF hiện có chỉ dùng làm open development; model selection dùng grouped cross-validation theo doanh nghiệp/PDF. Thu thập thêm PDF/doanh nghiệp chưa từng dùng cho final test.
- **Đầu ra:** manifest development folds và sealed final-test manifest.
- **Kiểm tra tính hợp lệ:** không có PDF xuất hiện ở nhiều vai trò; test không được mở trước khi khóa cấu hình.
- **Tiêu chí hoàn thành:** mọi record có đúng một split và một group.

### Bước 3 — Đánh giá candidate generation

- **Mục đích:** tách lỗi không sinh được dòng đúng khỏi lỗi chấm điểm.
- **Dữ liệu đầu vào:** Gold `UNIQUE_MATCH` và toàn bộ dòng hợp lệ trong vùng/trang nguồn.
- **Phương pháp:** xây candidate pool không dùng bộ trọng số đang tối ưu; báo cáo Candidate Recall@N. `candidates.jsonl` hiện tại chỉ là pool tạm do baseline sinh.
- **Đầu ra:** recall, danh sách missing-gold và nguyên nhân.
- **Kiểm tra tính hợp lệ:** dòng đúng không bị loại chỉ vì không thuộc Top-5 baseline.
- **Tiêu chí hoàn thành:** end-to-end chỉ được công bố khi candidate generation được audit độc lập.

### Bước 4 — Fixed-candidate scoring

- **Mục đích:** đánh giá riêng hàm S và chính sách chấp nhận.
- **Dữ liệu đầu vào:** một candidate pool cố định, Gold đã khóa và feature B/L/V/T giữ nguyên định nghĩa.
- **Phương pháp:** so sánh baseline, equal weights và grid trên simplex.
- **Đầu ra:** dự đoán Top-1 và score/margin cho từng cấu hình.
- **Kiểm tra tính hợp lệ:** cùng một pool cho mọi cấu hình; tie phải được ghi log và xử lý xác định.
- **Tiêu chí hoàn thành:** số record và candidate không đổi giữa các cấu hình.

### Bước 5 — Tối ưu trọng số

- **Mục đích:** tìm cấu hình hợp lý, không bắt buộc khác baseline.
- **Dữ liệu đầu vào:** development folds.
- **Phương pháp:** coarse grid bước 0,05; fine grid bước 0,01 chỉ quanh winner validation. Trọng số không âm và tổng bằng 1.
- **Đầu ra:** lịch sử tìm kiếm và hiệu quả theo fold/PDF.
- **Kiểm tra tính hợp lệ:** không dùng test để chọn hoặc tie-break.
- **Tiêu chí hoàn thành:** mọi cấu hình có manifest, fold, seed và metrics tái lập.

### Bước 6 — Tối ưu điều kiện chấp nhận

- **Mục đích:** cân bằng sai chấp nhận với coverage.
- **Dữ liệu đầu vào:** score Top-1/Top-2 trên validation.
- **Phương pháp:** khảo sát `total_score_min` và `unique_margin_min`; giữ fixed gates trong thí nghiệm chính.
- **Đầu ra:** risk–coverage curve và threshold–margin heatmap.
- **Kiểm tra tính hợp lệ:** cấu hình luôn abstain không được coi là tốt chỉ vì zero error.
- **Tiêu chí hoàn thành:** đạt ràng buộc Wrong Accepted Rate định trước và tối đa Correct Accepted Rate trong miền an toàn.

### Bước 7 — Khóa và đánh giá cuối

- **Mục đích:** đo khả năng khái quát hóa.
- **Dữ liệu đầu vào:** cấu hình đã khóa và final test chưa mở.
- **Phương pháp:** một lần chạy; không điều chỉnh lại sau khi xem kết quả.
- **Đầu ra:** metrics, CI và phân tích theo PDF/doanh nghiệp.
- **Kiểm tra tính hợp lệ:** hash code/config/data trước và sau; lưu toàn bộ quyết định.
- **Tiêu chí hoàn thành:** có thể tái lập và không có thay đổi hậu nghiệm.

## 3. Thiết kế annotation

Tập đại diện cần gồm ca dễ và khó: nhãn gần giống, giá trị trùng, OCR lỗi, header nhiều tầng, bảng lặp, bảng qua trang và ca không có dòng phù hợp. Rà soát 38 ca từng bị loại nhưng không dùng riêng chúng làm evaluation. Mức khả thi: annotate toàn bộ 812 record hiện có cho open development; review 100% ca `NO_MATCH/AMBIGUOUS/UNRESOLVED` và tối thiểu 20% `UNIQUE_MATCH`. Final test nên có tối thiểu 100–200 record từ doanh nghiệp/PDF mới.

## 4. Metrics

Với `U` là các record Gold `UNIQUE_MATCH`, `A` là tập được hệ thống chấp nhận:

- Candidate Recall@N = số record trong U có Gold nằm trong Top-N / |U|.
- Top-1 Localization Accuracy = số record trong U có Top-1 đúng / |U|.
- Correct Accepted Rate = số record accepted đúng / số record đủ điều kiện đánh giá.
- Wrong Accepted Rate = số record accepted sai / số record đủ điều kiện đánh giá.
- Accepted Precision = accepted đúng / |A|.
- Coverage = |A| / số record đủ điều kiện đánh giá.
- ABSTAIN Rate = số abstain / số record đủ điều kiện đánh giá.

`NO_MATCH`, `AMBIGUOUS`, `UNRESOLVED` được báo cáo riêng; không gộp tùy tiện vào mẫu số accuracy. Báo Wilson hoặc exact binomial 95% CI cho các tỷ lệ, đặc biệt khi quan sát zero wrong accepted. Báo thêm macro theo PDF và doanh nghiệp.

Biểu đồ dự kiến: optimization history, risk–coverage, threshold–margin heatmap, per-PDF performance và sensitivity theo từng weight. Không tạo biểu đồ trước khi có Gold và kết quả thật.

## 5. Chính sách chọn cấu hình

1. Loại cấu hình vượt Wrong Accepted Rate tối đa đã định trước.
2. Trong miền an toàn, chọn Correct Accepted Rate cao nhất.
3. Tie-break theo Accepted Precision, hiệu quả PDF tệ nhất, rồi khoảng cách nhỏ nhất tới baseline.
4. Nếu baseline tương đương hoặc tốt hơn, giữ baseline.

## 6. Kế hoạch triển khai sau khi protocol được duyệt

Các thành phần cần bổ sung, theo thứ tự:

1. Validator cho Gold schema và kiểm tra unique key.
2. Builder candidate pool độc lập với weights.
3. Fixed-candidate evaluator tái sử dụng feature B/L/V/T hiện hành.
4. Grouped split generator.
5. Coarse/fine grid runner.
6. Acceptance threshold evaluator.
7. Report/plot generator và manifest writer.
8. End-to-end E1 runner sau khi candidate generation được audit.

Không sửa E2, C7, C8, frozen BM25 pool hoặc Gold RQ1.

## 7. Risk register

| Rủi ro | Dấu hiệu | Xử lý |
|---|---|---|
| Circular Gold | Nhãn lấy từ B/L/V hoặc output E1 | Prediction-blind PDF annotation |
| Selection bias | Chỉ giữ ca consensus/dễ | Giữ đủ bốn Gold status; stratified audit |
| Candidate bias | Gold không nằm trong Top-5 | Candidate Recall và pool độc lập |
| Overfitting | Validation tốt nhưng biến động theo PDF | Grouped CV, fine search giới hạn |
| Test contamination | Test đã từng dùng để sửa config | Dùng PDF/doanh nghiệp mới |
| Zero-error overclaim | 0 lỗi trên mẫu nhỏ | Báo CI và mẫu số |
| Tie inconsistency | Hai dòng đồng điểm nhưng quyết định khác nhau | Stable tie rule và log đầy đủ |

## 8. Acceptance criteria

Một cấu hình chỉ được coi là có cơ sở khi: Gold độc lập đã review; candidate recall được báo cáo; split không rò rỉ PDF/doanh nghiệp; cấu hình được chọn mà không dùng test; Wrong Accepted Rate thỏa ràng buộc với CI; hiệu quả ổn định theo nhóm; và toàn bộ run tái lập từ manifest. Không tuyên bố “tối ưu tuyệt đối”, chỉ “tốt nhất trong không gian tìm kiếm đã định nghĩa”.

## 9. Khối lượng dự kiến

- Open development: tối đa 812 record hiện có.
- Review ưu tiên: toàn bộ ca không duy nhất/không khớp và mẫu ngẫu nhiên ca duy nhất.
- Final test mới: 100–200 record, tối thiểu từ doanh nghiệp/PDF chưa dùng.
- Coarse grid simplex bước 0,05: 1.771 bộ trọng số trước khi kết hợp threshold/margin.
- Fine search: chỉ quanh một số winner validation để kiểm soát multiple comparisons và chi phí.

