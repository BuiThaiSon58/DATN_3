# Rà soát lại 36 nhãn “Số đầu kỳ” của BID và GAS

Đã đối chiếu 36 record với ảnh render từ hai PDF nguồn, gồm vị trí dòng, số in ở cột trái và phải, tiêu đề cột, số thuyết minh và dẫn chiếu từ báo cáo chính. Số trang dưới đây là số trang vật lý của PDF, tính từ 1.

**33/36 dòng có căn cứ nguồn để đề xuất ngày 31/12/2025.** Cả BID và GAS đều ghi ở trang 16 rằng số so sánh trên báo cáo tình hình tài chính và các thuyết minh tương ứng lấy từ báo cáo năm kết thúc 31/12/2025. Báo cáo tình hình tài chính BID ở trang 8–9 dẫn đến các mục 7, 10, 11, 13, 14, 16 và 17. Báo cáo riêng GAS ở trang 8–9 dẫn đến các mục 12 và 20. Dẫn chiếu theo số mục, tên khoản mục và vị trí hai cột xác lập phạm vi của mệnh đề trang 16 cho 33 dòng này. Số dư khớp hoặc cộng khớp giúp kiểm tra thêm phạm vi. Ngày 01/01/2026 tại GAS trang 16 nói về áp dụng chế độ kế toán mới và thời điểm bắt đầu năm tài chính.

| PDF | Trang | Thuyết minh đích | Số dòng | Kết quả về ngày đầu kỳ |
|---|---:|---|---:|---|
| BID 6T/2026 hợp nhất | 36 | 7 · Dư nợ theo thời gian gốc của khoản vay | 3 | Đề xuất 31/12/2025 |
| BID 6T/2026 hợp nhất | 38 | 10 · Góp vốn, đầu tư dài hạn | 4 | Đề xuất 31/12/2025 |
| BID 6T/2026 hợp nhất | 39 | 11 · Tài sản Có khác | 4 | Đề xuất 31/12/2025 |
| BID 6T/2026 hợp nhất | 40 | 13 và 14 · Tiền gửi và vay các TCTD khác, tiền gửi của khách hàng | 8 | Đề xuất 31/12/2025 |
| BID 6T/2026 hợp nhất | 41 | 16 và 17 · Phát hành giấy tờ có giá, các khoản phải trả và công nợ khác | 5 | Đề xuất 31/12/2025 |
| BID 6T/2026 hợp nhất | 45 | 27 · Tiền và các khoản tương đương tiền | 3 | Chưa xác định duy nhất từ nguồn |
| GAS 6T/2026 báo cáo riêng | 36 | 12 · Chi phí chờ phân bổ | 4 | Đề xuất 31/12/2025 |
| GAS 6T/2026 báo cáo riêng | 41 | 20 · Phải trả khác | 5 | Đề xuất 31/12/2025 |

## Ba dòng BID trang 45

Báo cáo lưu chuyển tiền tệ trang 13 dẫn mục 27 tại dòng tiền và tương đương tiền cuối kỳ. Số đầu kỳ của kỳ hiện tại trên trang 13 là 530.277.690 triệu VND, khớp tổng cột phải tại mục 27. Hai khoản thành phần cũng khớp với báo cáo tình hình tài chính trang 8. Trang 8 không dẫn mục 27 tại hai khoản này. Tổng số dư và các thành phần khớp giúp xác định bảng và cột, nhưng trang 13 và 45 vẫn chỉ gọi cột là “đầu kỳ”. Trang 16 quy định phạm vi ngày so sánh riêng cho từng loại báo cáo. Với ba record này, tài liệu đã đối chiếu chưa xác lập duy nhất 31/12/2025 hay 01/01/2026.

## Sai khác số OCR

| Chunk | Cột | In trên PDF | Giá trị trong record |
|---|---|---:|---:|
| BID p0040_table_004 | Cuối kỳ | 5.608.760 | 5.608. |
| BID p0040_table_007 | Cuối kỳ | 10.371.467 | 10.371.497 |
| BID p0045_table_012 | Đầu kỳ | 393.572.791 | 398.572.791 |

Hai dòng trang 40 vẫn có cột đầu kỳ và quan hệ với khoản mục được xác minh. Sai khác ký tự số được ghi riêng để người duyệt quyết định theo chính sách eligibility hiện hành. Tệp JSONL chứa đầy đủ ID, số liệu hai cột, ánh xạ ngày đề xuất và trang chứng minh cho từng dòng.

Đây là đợt rà soát có mục tiêu sau Phase 3. Không thay Gold, chunks, predictions, kết quả hay quyết định Phase 3. Không truy cập Final.
