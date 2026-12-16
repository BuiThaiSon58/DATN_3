# Chú giải relevance RQ1 trên BM25 Top-100

BM25 Top-100 là pool đang sử dụng, gồm 8.700 cặp câu hỏi–chunk của 87 câu hỏi. Cả 2.610 nhãn lịch sử khớp đúng khóa và được chuyển nguyên giá trị. Trong 6.090 cặp bổ sung, đợt rà soát xác nhận 20 cặp liên quan, 6.066 cặp không liên quan và để lại 4 cặp chờ phân xử. Toàn pool hiện có 117 cặp liên quan, 8.579 cặp không liên quan và 4 cặp `relevance: null`.

## Căn cứ theo PDF và trang vật lý

Các cặp mới được nhóm theo PDF, trang vật lý và chunk. Bìa của tám báo cáo xác nhận doanh nghiệp, kỳ và phạm vi. Đối với ứng viên cùng báo cáo đích, việc đối chiếu dùng phần báo cáo, bảng, dòng, cột hoặc đoạn văn nguồn. Nội dung PDF được đọc từ ảnh trang qua OCR, với các trang xoay được đọc lại theo hướng đúng. Các quyết định theo vị trí dùng đoạn OCR căn chỉnh với chunk. Các ca dễ nhầm và các bằng chứng liên quan mới được kiểm tra trực tiếp theo PDF và đoạn ứng viên. Các lần chạy SG-STR và kết quả xếp hạng không tham gia quyết định relevance.

| PDF | Trang có cặp mới | Cặp mới | Liên quan | Không liên quan | Chờ phân xử |
|---|---:|---:|---:|---:|---:|
| FPT hợp nhất Q1/2026 | 45 | 1.107 | 5 | 1.101 | 1 |
| FPT hợp nhất Q2/2025 | 42 | 869 | 3 | 864 | 2 |
| FPT công ty mẹ Q2/2026 | 25 | 707 | 3 | 703 | 1 |
| HPG công ty mẹ Q2/2025 | 21 | 262 | 1 | 261 | 0 |
| HPG hợp nhất Q2/2026 | 33 | 414 | 0 | 414 | 0 |
| VNM riêng Q1/2025 | 47 | 837 | 3 | 834 | 0 |
| VNM hợp nhất Q2/2025 | 58 | 854 | 1 | 853 | 0 |
| VNM hợp nhất Q2/2026 | 68 | 1.040 | 4 | 1.036 | 0 |
| **Tổng** | **339** | **6.090** | **20** | **6.066** | **4** |

Trong các quyết định mới, 4.597 cặp khác tài liệu yêu cầu sau khi xác minh bìa, 693 cặp khác phần báo cáo, 629 cặp được đối chiếu theo dòng hoặc đoạn OCR đã căn chỉnh và 171 cặp được xem riêng theo PDF và chunk. Tiêu chí relevance công nhận đoạn cung cấp một toán hạng hoặc một phần bằng chứng trực tiếp cho câu hỏi nhiều ý. Nhãn chỉ tiêu thiếu giá trị, mục cha hoặc ngày có thể khiến đoạn chưa đủ căn cứ. Corpus giữ nguyên dữ liệu trích xuất.

## Bốn cặp cần phân xử

| Câu hỏi | PDF và trang vật lý | Nội dung cần quyết định | Có cấu hình trả về trong Top-30 |
|---|---|---|---|
| Q007 | FPT hợp nhất Q2/2025, trang 22 | Chunk có tiêu đề và nhóm cột báo cáo bộ phận. Dòng tài sản bộ phận nằm ngoài đoạn này. | Không |
| Q008 | FPT hợp nhất Q2/2025, trang 19 | Đoạn nêu một nhóm dịch vụ chuyên biệt và dừng giữa câu về mức độ hoàn thành. Cần xác định đoạn này hỗ trợ đến đâu cho câu hỏi về điều kiện ghi nhận dịch vụ nói chung. | Có |
| Q030 | FPT hợp nhất Q1/2026, trang 10 | Xác định được dòng tiền và tương đương tiền cuối kỳ mã 70. OCR làm mất chữ số ở giá trị kỳ hiện hành trong chunk. | Có |
| Q051 | FPT công ty mẹ Q2/2026, trang 15 | Chunk chỉ có dòng cho vay ngắn hạn. Câu hỏi dùng “các khoản cho vay”, trong khi thuyết minh có cả ngắn hạn và dài hạn. | Có |

Các cặp này chỉ có một nhãn chung cho ON/OFF sau khi phân xử. Chương trình cho phép đối chiếu chẩn đoán theo những nhãn đã có và chờ đủ nhãn Top-100 mới chấm chính thức. Trong lượt xác minh, toàn bộ 87 câu hỏi khớp chính xác pool Top-100 đã khóa. Nhãn provenance theo chunk và nhãn support của RQ2 tiếp tục được quản lý tại bộ dữ liệu tương ứng.

[Pool Top-100](query_candidates_top100.jsonl) · [Nhãn relevance](candidate_annotations.jsonl) · [Bốn cặp cần phân xử](human_review_top100.jsonl) · [Manifest và thống kê theo trang](RQ1_TOP100_ANNOTATION_MANIFEST.json)
