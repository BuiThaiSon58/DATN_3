# Giao thức đánh giá độc lập SG-STR v1.0

## Phạm vi

Đánh giá chính đo khả năng xác minh và hiệu chỉnh temporal provenance của SG-STR trên các candidate dòng bảng đủ điều kiện đã được tạo từ PDF nguồn. Đơn vị đánh giá là một `chunk_id` có nhãn `HUMAN_APPROVED`. Mỗi mapping đúng cấp dòng phải gán đúng kỳ cho từng `value_index`.

Chunker quyết định những dòng nào đi vào tập candidate. Bảng bị bỏ sót, dòng bị loại khi lọc và giá trị tài chính bị OCR sai thuộc giới hạn của đầu vào. Thí nghiệm này chưa xác định extraction recall trên toàn bộ dòng tài chính của PDF.

## Dữ liệu và phiên bản đã khóa

- Dữ liệu chính nằm trong `../data/final_test/`, gồm **44 PDF thuộc 22 doanh nghiệp**. Trong đó 41 PDF tạo được ít nhất một `table_row`.
- Raw chunks có **3.675 table row**. Sáu dòng bị lọc với reason `DUPLICATE`, còn **3.669 clean table row**. Tập `chunk_id` trong clean table rows khớp đúng tập ID trong Gold.
- Gold có **3.635 HUMAN_APPROVED** và **34 EXCLUDED**. Tỷ lệ đủ điều kiện **99,07%** tính trên 3.669 candidate đã tạo. Ba PDF không sinh dòng bảng vẫn thuộc danh mục 44 tài liệu.
- Đối chiếu dữ liệu với `../releases/pre_refactor/freeze_manifest.json` và manifest chunking. Release kỹ thuật SG-STR v1.0 nằm trong `../releases/v1.0/`. Chạy `python chunk/benchmark/scripts/verify_data_layout.py` từ gốc repository để kiểm tra lại dữ liệu.
- Kết quả chính ghi vào `../results/final_test/`. Mỗi phương pháp dùng một thư mục riêng.

## Cấu hình đối chiếu

Dùng các phương pháp ghi trong `../configs/experiments/final_comparison.json`. Extracted lấy kỳ ban đầu từ chính các record được chấm ở các lượt đã hoàn tất. Bốn cấu hình inference là RB (`rule_based`), Semantic V3 (`semantic_v3`), SG-STR Pre-HSV (`pre_hsv`) và SG-STR (`sgstr`).

## Trình tự chạy

1. Chạy inference cho cả bốn cấu hình bằng `run_inference.py` với `--dataset final_test` và `--method` tương ứng. Runner dùng PDF, chunks, OCR cache và cấu hình phương pháp. Lưu manifest, quyết định, bằng chứng nguồn và metadata xử lý trang của từng lượt.
2. Kiểm tra tất cả manifest xác nhận inference hoàn tất, Gold/query chưa được runner truy cập và hash đầu vào/đầu ra khớp. Sau đó mới chạy `run_evaluation.py` với từng cấu hình tương ứng.
3. Xác nhận các lượt chấm dùng cùng 3.635 ID đủ điều kiện và cùng provenance ban đầu. Dùng `compare_methods.py --dataset final_test` để lấy bảng thống kê. Ghi lại mọi lỗi hoặc sai khác trước khi công bố kết quả.
4. Giữ nguyên phương pháp, cấu hình, tiêu chí chấm và Gold sau khi xem kết quả. Các phân tích lỗi sau đánh giá phục vụ diễn giải kết quả hoặc nghiên cứu trên phiên bản sau.

## Chỉ số và mẫu số

| Chỉ số | Định nghĩa |
| --- | --- |
| Period-set accuracy | Số record khớp tập kỳ Gold chia 3.635. Với `ABSTAIN`, kỳ cuối là kỳ ban đầu theo evaluator hiện hành. |
| Ordered value-period mapping accuracy | Số record khớp **toàn bộ** mapping ở từng `value_index` chia 3.635. |
| Corrected mismatches | Số record có tập kỳ sai ban đầu chuyển thành đúng sau xử lý. |
| False corrections | Số record có tập kỳ đúng ban đầu chuyển thành sai sau xử lý. |
| Wrong publications | Số record phát hành `KEEP_VERIFIED` hoặc `RECONCILE` có tập kỳ cuối sai. |
| Issuance precision | Số record phát hành đúng chia số record phát hành đủ điều kiện chấm. Nếu không phát hành record nào, chỉ số không xác định. |
| Issuance coverage | Số record phát hành đủ điều kiện chấm chia 3.635. |
| Extraction recall | Số dòng tài chính trong PDF được trích xuất đúng chia số dòng tài chính thực tế đã xác minh. Mẫu số này chưa được đo trong final v1. |

## Phân tích OCR bổ sung

Nếu thực hiện, dùng thư mục độc lập như `../data/ocr_supplement/` và `../results/ocr_supplement/`. Bộ ba PDF được chọn từ thống kê đầu vào của final v1, gồm CII Q1/2026 hợp nhất, DPM Q1/2026 công ty mẹ và DPM Q3/2026 hợp nhất. Phân tích bổ sung tập trung vào dòng khôi phục được, độ chính xác giá trị và vị trí cột. Nếu chấm SG-STR, xác minh Gold riêng từ PDF trước khi xem dự đoán, đối chiếu dòng nguồn giữa native và OCR nếu có thể, và báo cáo riêng mẫu số. Final v1 giữ nguyên vai trò thực nghiệm chính.
