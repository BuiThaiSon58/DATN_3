# Báo cáo tích hợp và kiểm chứng tầng truy cập tài liệu nguồn của SG-STR

**Kết quả ngày 14/12/2026.** Tầng mới đã đọc được PDF scan thiếu cache trực tiếp từ `src`. Trên các trang được chọn, OCR có thể khôi phục bằng chứng cấp dòng, cấp cột và bằng chứng ở trang thuyết minh. Development và Adaptation test giữ nguyên kết quả lịch sử khi nguồn sẵn có đã đủ.

## 1. Thay đổi mã nguồn

[Module đọc nguồn](../../../src/sgstr/source_access.py) được dùng chung bởi [runner độc lập](../../../src/sgstr/pipeline.py) và [runner Development](../../../src/sgstr/temporal_pipeline.py). Hai runner chia sẻ dữ liệu đọc được theo tài liệu và trang cho cả định vị dòng và phân tích ngữ cảnh thời gian liên trang.

- Mặc định dùng lại hình học đã đăng ký, OCR cache hoặc lớp chữ PDF theo đường xử lý hiện có. `--source-ocr-fallback` bật kiểm tra chất lượng nguồn và OCR dự phòng. `--ignore-source-cache` vô hiệu hóa cả cache lẫn hình học đã đăng ký cho đối chứng.
- Nhánh OCR dùng lại `ocr_page` của chunker với Tesseract 5.4.0, 250 DPI, tiếng Việt và tiếng Anh, cùng tiền xử lý xoay. Dữ liệu OCR phục vụ cả E1 và ngữ cảnh liên trang trong cùng lượt chạy. Nhật ký `source_access.jsonl` ghi nguồn được chọn, số từ, lý do gọi OCR, kích thước và góc xoay khi OCR.
- Chất lượng native được kiểm tra ở cấp trang và kiểm tra thêm dấu hiệu số trong bbox của dòng mục tiêu khi có bbox. Đây là kiểm tra độ phủ hình học. SRL, TPR, HSV, TCC và quyết định công bố tiếp tục kiểm tra đúng dòng, đúng cột và đúng kỳ. Khi OCR thất bại và lớp chữ không đủ, tầng nguồn trả hình học rỗng để các kiểm tra hiện có có thể `ABSTAIN`.
- `src` lúc bắt đầu công việc thiếu nhánh `BEGIN_PERIOD` của snapshot v1.1. Đã khôi phục [module BEGIN_PERIOD](../../../src/sgstr/begin_period.py) đúng từng byte từ snapshot và nối lại đường gọi đã khóa. Đối chiếu AST xác nhận 39 hàm temporal bên ngoài các điểm đọc nguồn và điều phối giữ nguyên như snapshot, bao gồm resolver và cổng công bố. Fixture kiểm thử công bố nguyên tử được cập nhật để cung cấp bbox và căn cứ mà v1.1 yêu cầu.
- Gold, evaluator, dữ liệu và kết quả lịch sử giữ nguyên. SHA-256 của hai bản lưu trữ v1.1 trùng với Method Freeze. Các lượt sơ bộ trước khi đồng bộ `BEGIN_PERIOD` được lưu riêng trong `pre_alignment/` và được loại khỏi tổng hợp định lượng.

## 2. Bốn cấu hình thử nghiệm trên cùng đầu vào

| Cấu hình | Lớp chữ native | Dữ liệu hình học hoặc cache đã có | OCR dự phòng |
|---|---|---|---|
| Native-only | Có | Tắt | Tắt |
| Cache hiện tại | Có | Có | Tắt |
| OCR không cache | Có | Tắt | Có |
| Cache và OCR dự phòng | Có | Có | Có |

Năm trang vật lý được đưa vào pilot chính, gồm trang scan xoay, trang scan còn lớp chữ xác thực, đối chứng VTP đã từng công bố kỳ và đối chứng native AAA. Mỗi trang dùng một bản PDF trích xuất. ID, nội dung, thứ tự giá trị, bbox và kỳ ban đầu của chunks được giữ. Chỉ chỉ số trang được đổi về 1 trong PDF thử nghiệm. Đối chứng BID dùng hai trang nguồn gốc gồm trang bảng 8 và trang thuyết minh 16. Gold revision 124 được mở sau khi hoàn thành và xác minh SHA-256 của dự đoán cho hai đối chứng có Gold VTP và BID. [Manifest năm trang](v1_1/PILOT_MANIFEST.json) · [Manifest BID](v1_1/bid_control/PILOT_MANIFEST.json)

## 3. Kết quả OCR trên nguồn thực tế

| Nguồn | Số dòng | E1 native-only | E1 OCR không cache | Hành vi khi có OCR |
|---|---:|---:|---:|---|
| FPT Q2/2025, trang 8 | 19 | 0 | 19 | OCR xoay 90° và đọc 386 từ. 19 dòng giữ `ABSTAIN` do `HEADER_CONTEXT_INCOMPLETE`. |
| HPG Q2/2025, trang 5 | 7 | 0 | 0 | OCR xoay 90°, đọc 288 từ và nhận diện token số trong 7 bbox. E1 ghi `TABLE_REGION_NOT_LOCALIZED`. |
| GAS Q1/2026, trang 74 | 17 | 0 | 16 | Có 6 từ native thuộc dấu xác thực. OCR đọc 300 từ. 16 ca thiếu ngữ cảnh header và 1 ca chưa định vị duy nhất. |
| VTP Q2/2026, trang 4 | 29 | 0 | 29 | Cả 29 dòng chuyển từ `ABSTAIN` sang `KEEP_VERIFIED`. |
| AAA Q1/2026, trang 37 | 2 | 2 | 2 | Tiếp tục dùng native. Quyết định và dấu vết E1/E2 giống nhau. |
| BID 6T/2026, trang 8 và thuyết minh trang 16 | 30 | 0 | 30 | OCR cả trang bảng và trang thuyết minh. Cả 30 dòng chuyển từ `ABSTAIN` sang `RECONCILE`. |

Gộp hai nhóm pilot, E1 định vị được **2/104** dòng với native-only và **96/104** dòng với OCR không cache. Trên riêng các trang scan, số dòng định vị được tăng từ **0/102 lên 94/102**. Nhánh OCR không cache và nhánh cache hiện tại cho kết quả E1, E2, quyết định, lý do và tập kỳ cuối giống nhau trên cả 104 dòng. Nhánh cache có bật fallback cũng cho kết quả giống nhánh cache hiện tại. [Kết quả năm trang](v1_1/PILOT_RESULTS.json) · [Kết quả BID](v1_1/bid_control/PILOT_RESULTS.json)

- **VTP.** PS-EM và VPM-EM đều **29/29** ở cả bốn cấu hình. Các kỳ trích xuất vốn đã đúng. Điểm giống nhau phản ánh việc `ABSTAIN` giữ kỳ ban đầu. OCR giúp chuyển 29 dòng sang trạng thái đã kiểm chứng. [Điểm đối chứng VTP](v1_1/PILOT_POSITIVE_CONTROL_GOLD.json)
- **BID.** PS-EM và VPM-EM đều tăng từ **0/30** với native-only lên **30/30** với OCR không cache, bằng mức dùng cache. Đây là đối chứng dương đã chọn theo trace lịch sử, cùng bằng chứng thuyết minh đủ để phát hành kỳ hiệu chỉnh. [Điểm đối chứng BID](v1_1/bid_control/PILOT_GOLD_RESULTS.json)
- **Kiểm tra tách biệt ngữ cảnh.** Một fixture hai trang có thuyết minh scan ở trang 2. Khi OCR tắt, resolver không thu được mốc so sánh. Khi bật OCR, chính bộ đọc ngữ cảnh v1.1 trích được `2025-12-31` từ trang 2 và ghi nhận bằng chứng cho `BEGIN_PERIOD`. [Kết quả kiểm tra liên trang](v1_1/CONTEXT_OCR_CHECK.json)

## 4. Hồi quy trên các lượt có bằng chứng sẵn

| Tập | Dòng suy luận | Dòng đủ điều kiện chấm | Đối chiếu tắt/bật fallback và lượt đã khóa | PS-EM / VPM-EM được bảo toàn |
|---|---:|---:|---|---:|
| Development | 812 | 812 | Decisions, source evidence và page processing trùng SHA-256 | 90,02% / 90,02% |
| Adaptation test | 1.003 | 997 | Decisions, source evidence và page processing trùng SHA-256 | 84,25% / 84,25% |

Ở Development, nhánh OCR đánh giá thêm ba trang ngoài bảng nhưng không sử dụng kết quả vì chất lượng không đủ. Trên Adaptation test, 715 trang dùng dữ liệu đã có và 76 trang dùng native đủ chất lượng, nên không phát sinh OCR mới. Các điểm trong bảng là điểm lịch sử được bảo toàn qua đối chiếu từng byte trên đầu ra. Các số đo thời gian theo lượt được lưu trong JSON. Lịch chạy có tải đồng thời, nên các số này chưa đủ để kết luận chênh lệch hiệu năng. Kiểm thử liên quan hoàn tất với **107/107 ca đạt**. [Thống kê, đối chiếu và checksum](v1_1/EXPERIMENT_SUMMARY.json)

## 5. Phạm vi sử dụng

Tầng mới đã đủ để thử chạy từ PDF và chunks khi thiếu OCR cache. Bật `--source-ocr-fallback` trên runner trong `src` và chọn một thư mục output mới. Chế độ có cache ưu tiên bằng chứng đã có. Kết quả OCR tự sinh được tái sử dụng trong bộ nhớ của lượt chạy, nên PDF scan thiếu cache sẽ được nhận dạng lại ở lượt mới.

HPG cho thấy đọc được chữ và tọa độ vẫn có thể dẫn đến thất bại ở detector vùng bảng. FPT và GAS cho thấy định vị được dòng vẫn cần đủ bằng chứng tiêu đề để xác minh kỳ. Kiểm tra token số trong bbox đo độ phủ sơ bộ và có thể bỏ sót trường hợp lớp chữ có số nhưng thiếu tiêu đề cha. Kết quả pilot và đối chứng dương mô tả các trang đã chọn. Toàn bộ RQ1 và tác động downstream lên RQ1/RQ2 chưa được đo trong đợt này. Final v1/v2 giữ nguyên kết quả và không phát sinh lượt suy luận mới.
