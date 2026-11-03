# Bộ dữ liệu minh họa cho SG-STR và Qwen3-4B

Bộ dữ liệu này được tạo từ chunk `FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0007_table_005` để minh họa một giao diện đầu vào–đầu ra chung cho SG-STR và baseline Qwen3-4B.

> **Trạng thái:** `ILLUSTRATIVE_ONLY`. Đây không phải tập Gold độc lập, không được dùng để báo cáo kết quả tổng quát hóa hoặc tính metric chính thức. Chunk này đã xuất hiện trong dữ liệu và artifacts RQ1c hiện có.

## Các file

- `benchmark_record.example.json`: registry nội bộ, giữ liên kết tới chunk/PDF/OCR nguồn. Không truyền file này cho mô hình.
- `temporal_recovery_input.example.jsonl`: đầu vào mù dùng chung cho SG-STR và Qwen3-4B. File không chứa query, kỳ trích xuất cũ, Gold/reference period, tên PDF hoặc kết quả SG-STR.
- `sealed_reference.example.jsonl`: đáp án tham chiếu chỉ dành cho evaluator; phải được giữ kín khi inference.
- `sgstr_output.tmp.example.jsonl`: output minh họa dựa trên kết quả SG-STR đã tồn tại trong workspace.
- `qwen3_4b_output.tmp.example.jsonl`: output minh họa schema cho Qwen3-4B; **không phải kết quả chạy mô hình**.

## Nguyên tắc chống rò rỉ dữ liệu

1. Hai phương pháp chỉ nhận `temporal_recovery_input.example.jsonl`.
2. `record_id` mù thay cho `chunk_id`, tên doanh nghiệp, tên tài liệu và kỳ báo cáo.
3. Input chỉ chứa anchor của dòng, hình học nguồn và OCR thô; không chứa cấu trúc parent/child đã giải sẵn.
4. `sealed_reference.example.jsonl` chỉ được mở sau khi cả hai output đã được ghi và khóa hash.
5. Khi xây tập độc lập thật, annotator cần tạo reference trực tiếp từ PDF mới, trước khi xem prediction của SG-STR hoặc Qwen3-4B.

## Ý nghĩa ví dụ

Bảng có hai nhóm tiêu đề cha: `QUÝ I` và `Lũy kế từ đầu năm đến cuối quý này`. Bốn giá trị của dòng mục tiêu lần lượt thuộc Q1/2026, Q1/2025, lũy kế Q1/2026 và lũy kế Q1/2025. Hai nhóm có cùng endpoint nhưng khác ngữ nghĩa cột, vì vậy output phải lưu ánh xạ ở cấp từng giá trị thay vì chỉ so sánh tập period.
