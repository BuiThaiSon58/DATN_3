# Hồ sơ chatbot thực nghiệm ngày 24–25/12/2026

**SGSTR-chatbot-evidence-20261224-25** tập hợp bằng chứng lưu trữ. [Manifest](MANIFEST.json) định danh tệp bằng đường dẫn từ gốc kho và SHA-256. Trạng thái **PARTIALLY VERIFIED** áp dụng cho việc xác định phiên bản đã chạy.

| Nhóm | Mốc lưu trong Git | Đầu vào và kết quả có thể kiểm tra |
|---|---|---|
| Nghiệm thu ban đầu | `ff1defc` | [Manifest](../final_acceptance/acceptance_manifest.json), [82 câu](../final_acceptance/benchmark_questions.json), [báo cáo](../final_acceptance/CHATBOT_ACCEPTANCE.md), [đối chiếu bổ sung](../final_acceptance/FOLLOWUP_AUDIT.md). Giữ các tệp có hậu tố theo từng lượt. |
| Hội thoại, thống kê ghép cặp | `ff1defc` | [Kịch bản](../final_acceptance/multiturn_questions.json), [phân xử lại](../final_acceptance/multiturn_readjudication.json), [120 dòng thống kê](../final_acceptance/paired_statistics.csv) |
| Hồi quy hỏi đáp | `4345dfc` | [Demo OFF](../revision/final/demo-off.jsonl), [Demo ON](../revision/final/demo-on.jsonl), [Ollama OFF](../revision/final/ollama-off.jsonl), [Ollama ON](../revision/final/ollama-on.jsonl). Chương 5 dùng các lượt này. |
| Truy hồi | `4345dfc` | [OFF](../revision/off/), [Top 5 ON](../revision/top5/), [tắt quét bổ sung](../revision/no_facts/), [thích ứng ON](../revision/final/adaptive/), [giới hạn trên](../revision/oracle_sufficiency.json). Mỗi thư mục đối chứng có cấu hình và dấu vết từng câu. |
| Tài liệu và phần mềm | `4345dfc` | [Ba báo cáo](../revision/external.json), [sàng lọc](../revision/screen.json), [230 ca](../revision/final/tests.xml), [3 ca Chrome](../revision/final/browser.xml), [kiểm tra toàn vẹn](../revision/checksums.json), [tổng kết](../revision/TONG_KET.md) |

Mốc lưu xác nhận tệp trong lịch sử kho. Cả hai nhóm thiếu liên kết trực tiếp giữa lệnh thực thi và trạng thái mã nguồn lúc chạy. Các kiểm thử mới nằm ở `output/sgstr_thesis/v2_audit/` và có nhãn phiên bản phát triển riêng.

[Thông số](CONFIGURATION.md) · [Cách kiểm chứng](REPRODUCIBILITY.md) · [Giới hạn](LIMITATIONS.md) · [Ứng dụng hiện tại](../../../docs/DEMO.md)
