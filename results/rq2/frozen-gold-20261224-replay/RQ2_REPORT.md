# RQ2 trên Gold đã khóa

Đã chấm 81 câu đủ điều kiện và loại 6 câu theo manifest. Toàn bộ 87 pool BM25 Top 100 khớp tập đã khóa.
BM25 dùng làm baseline. Hard và Soft dùng chung pool, mỗi phương pháp có hai nhánh SG-STR OFF và ON.

Coverage là tỷ lệ đơn vị bằng chứng được đáp ứng, lấy trung bình theo câu. Sufficiency là tỷ lệ câu đáp ứng tất cả đơn vị bắt buộc.
CSV lưu cả toàn bộ 81 câu và nhóm câu có đủ bằng chứng trong pool. Hình dùng toàn bộ 81 câu.
Chế độ representation dùng nhóm bằng chứng trong biểu diễn cố định. Chế độ usable_confirmed tính cả ánh xạ kỳ nguồn đủ điều kiện, khi ánh xạ hiệu lực và đoạn xuất hiện trong kết quả.

## Top 5 trên usable_confirmed

| Cấu hình | Coverage | Sufficiency | Số câu đủ |
|---|---:|---:|---:|
| BM25 | 30.64% | 28.40% | 23/81 |
| Hard · OFF | 28.42% | 25.93% | 21/81 |
| Hard · ON | 38.29% | 34.57% | 28/81 |
| Soft · OFF | 41.50% | 39.51% | 32/81 |
| Soft · ON | 51.38% | 48.15% | 39/81 |

## Tệp tái lập

- RQ2_METRICS.json chứa kết quả đầy đủ theo câu, các so sánh ghép cặp và chuyển trạng thái ánh xạ kỳ.
- RQ2_SUMMARY.csv chứa kết quả gộp. Các hình PNG và PDF nằm trong figures/.
- manifest.json chứa checksum của thứ hạng và Gold đã dùng.
- Thư mục suy luận SG-STR được dùng là E:\DATN\Gold provenance\chunk\benchmark\results\rq1_rq2_sgstr_ablation_20261216\sgstr_inference.

Tất cả kiểm tra dữ liệu đầu vào của lượt chấm đều đạt. Runner lưu trạng thái DIAGNOSTIC.
Gate chấm chính thức riêng yêu cầu các cờ manifest sau được xác nhận: query_requirements_final, exclusions_final, source_eligibility_final, usable_evaluation_ready.
