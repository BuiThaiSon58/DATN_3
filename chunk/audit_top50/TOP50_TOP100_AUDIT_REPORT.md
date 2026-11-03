# Audit mở rộng BM25 Top-50/Top-100 cho RQ2

## 1. Phạm vi và nguyên tắc

Audit này chỉ khảo sát khả năng mở rộng candidate pool. Không candidate nào ngoài Top-30 được đưa vào metric RQ2 chính thức, không sửa Gold đã khóa, không sửa candidate pool và không chạy lại chunking.

BM25 được chạy lại ở độ sâu 100 trên 2.383 chunks cho toàn bộ 87 query, sau đó chỉ giữ 81 query hợp lệ của RQ2. Việc triển khai sử dụng đúng tokenizer chuẩn hóa tiếng Việt và biểu thức `[a-z0-9]+` tại `src/retrieval/indexer.py:13-17`, bốn trường tìm kiếm tại `src/retrieval/indexer.py:20-26`, và tham số `k1=1.5`, `b=0.75` tại `src/retrieval/indexer.py:32-35`. Script audit khởi tạo đúng cấu hình này tại `chunk/audit_top50/run_bm25_top100_audit.py:74-80`.

Tiền tố Top-30 của cả 87 query được so sánh cả `chunk_id` và `base_score` với frozen pool tại `chunk/audit_top50/run_bm25_top100_audit.py:82-98`. Kết quả: 87/87 khớp, không có mismatch.

Nguyên tắc xác minh:

- Chỉ ghi nhận một required unit khi một candidate hoặc một nhóm candidate trong pool chứa đủ nội dung cần thiết.
- Có thể ghép các chunk liên tiếp của cùng bảng/trang khi một chunk chứa header và chunk khác chứa dòng/giá trị.
- Không dùng PDF để điền chữ số hoặc nội dung bị thiếu vào candidate.
- Candidate chưa được chấp nhận trong một support set đã xác minh giữ trạng thái `UNREVIEWED`; audit không coi chúng là negative. Quy tắc này được ghi trực tiếp tại `chunk/audit_top50/finalize_verified_audit.py:265`.
- Các con số dưới đây vì vậy là mức tăng tối thiểu đã xác minh, không phải ước lượng rằng toàn bộ candidate còn lại đều không liên quan.

## 2. Kết quả chính

| Độ sâu pool | Query sufficient | Tỷ lệ trên 81 query | Tăng so với Top-30 | Required units có support |
|---|---:|---:|---:|---:|
| Top-30 đã khóa | 41 | 50,62% | — | 82/155 |
| Top-50, verified-only | 46 | 56,79% | +5 query; +6,17 điểm % | 95/155; +13 unit |
| Top-100, verified-only | 51 | 62,96% | +10 query; +12,35 điểm % | 101/155; +19 unit |

Trong riêng 40 query pool-insufficient ban đầu:

- Top-50 hoàn thành thêm 5/40 query (12,50%): `Q004`, `Q021`, `Q038`, `Q070`, `Q084`.
- Rank 51–100 hoàn thành thêm 5 query nữa: `Q002`, `Q006`, `Q036`, `Q067`, `Q082`.
- Tổng cộng Top-100 hoàn thành thêm 10/40 query (25,00%).

Các kết quả được tính từ support set audit tại `chunk/audit_top50/finalize_verified_audit.py:43-163` và kiểm tra sufficiency ở cấp toàn bộ required units tại `chunk/audit_top50/finalize_verified_audit.py:222-245`.

## 3. Những support set mới đã xác minh

### 3.1. Hoàn thành trong rank 31–50

| Query | Unit mới hoàn thành | Rank quyết định | Cơ sở |
|---|---|---:|---|
| Q004 | U1–U5 | 44 | Hai chunk liên tiếp giới thiệu chính sách ghi nhận doanh thu và liệt kê đủ năm điều kiện (a)–(e). |
| Q021 | U1 | 47 | Khôi phục heading chi phí bán hàng, cột H1/2026–H1/2025, VND và dòng chi phí vận chuyển. |
| Q030 | U2 | 32 | Có header dòng tiền so sánh và giá trị cuối kỳ 31/03/2025 nguyên vẹn; U1 không được ghi công do OCR làm mất chữ số. |
| Q038 | U1 | 46 | Hai chunk liên tiếp chứa header H1/2025, VND và lưu chuyển tiền thuần từ hoạt động tài chính mã 40. |
| Q067 | U2 | 50 | Chunk tự chứa header, ngày, VND và tổng nợ ngắn hạn của VNM riêng. |
| Q070 | U5–U6 | 49 | Có công thức giá trị thuần có thể thực hiện và phương pháp kê khai thường xuyên. |
| Q084 | U4–U5 | 49 | Có đủ cấu phần giá gốc theo công suất bình thường và công thức giá trị thuần có thể thực hiện. |

Q030 và Q067 có thêm unit tại Top-50 nhưng chưa sufficient ở cấp query tại độ sâu này. Do đó bảng kết quả chính chỉ tăng 5 query, không phải 7.

### 3.2. Hoàn thành trong rank 51–100

| Query | Unit mới hoàn thành | Rank quyết định | Cơ sở |
|---|---|---:|---|
| Q002 | U1 | 88 | Dòng bảng cung cấp giá trị; hai text chunk cung cấp header Q1/2026, cột Quý I/Lũy kế và VND. |
| Q006 | U1 | 70 | Header H1/2025 và VND ở rank 9; dòng lưu chuyển tiền thuần từ hoạt động kinh doanh mã 20 ở rank 70. |
| Q036 | U1 | 76 | Dòng bảng mã 25 ở rank 3; text cùng bảng ở rank 76 phục hồi parent header Quý II và thứ tự cột. |
| Q046 | U1 | 83 | Header báo cáo riêng H1/2026 ở rank 44; mã 20 và giá trị ở rank 83. U2 vẫn ngoài Top-100. |
| Q067 | U1 | 91 | Chunk tự chứa header, ngày, VND và tổng tài sản ngắn hạn; kết hợp U2 tại rank 50 làm query sufficient. |
| Q082 | U5 | 74 | Hai phần liên tiếp tạo thành đầy đủ kết luận soát xét và căn cứ chuẩn mực/pháp lý. |

Q046 chỉ hoàn thành U1; vì U2 vẫn thiếu, query này không được tính là sufficient ở Top-100.

Chi tiết từng support set, chunk ID và rank nằm trong `verified_support_set_ledger.jsonl`.

## 4. Các query còn thiếu sau Top-100

Còn 30/40 query chưa có support set đầy đủ đã xác minh. Phân loại dựa trên các source chunk đã được ghi trong requirement Gold và nội dung candidate đã truy hồi; đây không phải việc gán negative cho toàn bộ candidate chưa kiểm tra.

Nhóm nổi bật:

- 17 query có target/continuation hoặc các source chunk cần thiết nằm ngoài Top-100 (`Q003`, `Q007`, `Q008`, `Q028`, `Q029`, `Q035`, `Q043`, `Q044`, `Q048`, `Q054`, `Q066`, `Q072`, `Q076`, `Q078`, `Q081`, `Q086`, `Q087`).
- 7 query có dòng/nhãn liên quan nhưng thiếu parent header, column header hoặc context đủ để xác minh mapping (`Q010`, `Q011`, `Q012`, `Q027`, `Q037`, `Q045`, `Q075`).
- 2 query bị OCR/representation làm hỏng nội dung bắt buộc (`Q030`, `Q083`).
- 1 query chỉ có partial row mà không có completing context đã xác minh (`Q032`).
- 1 query còn thiếu required unit thứ hai (`Q046`).
- 1 query chỉ truy hồi nhãn/header hoặc số làm tròn, không có đủ cột giá trị chính xác (`Q065`).
- 1 query có parent header ngoài Top-100 đồng thời raw value có lỗi dấu phân nhóm (`Q077`).

Phân loại chi tiết cho từng query nằm trong `verified_pool_sufficiency_audit.jsonl`. Các failure class trong file này mô tả phần bằng chứng đã biết còn thiếu; candidate không được duyệt vẫn giữ `UNREVIEWED`.

## 5. Trường hợp thận trọng đáng chú ý

- **Q030:** rank 31–32 có dòng mã 70, nhưng số năm 2026 bị mất chữ số (`7.993.577, 611`). Audit chỉ công nhận U2 năm 2025, không lấy số đúng từ PDF để nâng U1.
- **Q036:** chỉ công nhận khi ghép dòng mã 25 ở Top-30 với text cùng bảng ở rank 76 có parent header Quý II; một mình row đã parse YEAR không đủ.
- **Q075:** rank 66 có hai giá trị hàng tồn kho nhưng header ngày của bảng nằm ngoài Top-100; không suy ngược thứ tự cột từ query.
- **Q077:** không coi việc sửa temporal mapping là đủ nếu raw numeric representation vẫn cần một thao tác normalization riêng.
- **Q065:** số lợi nhuận làm tròn trong phần giải trình không thay thế được hai số VND chính xác cần cho phép tính tỷ lệ.

## 6. Toàn vẹn dữ liệu

| Artifact được bảo vệ | SHA-256 trước | SHA-256 sau | Trạng thái |
|---|---|---|---|
| Frozen Top-30 pool | `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f` | cùng hash | Không đổi |
| Frozen lock | `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be` | cùng hash | Không đổi |

Ngoài hai hash bắt buộc, script retrieval còn kiểm tra trước/sau đối với queries, chunks, RQ2 manifest, requirements, unit support và raw diagnostics. Tất cả đều không đổi. Không file nào ngoài `chunk/audit_top50/` được tạo hoặc sửa bởi audit này.

## 7. Kết luận

Mở rộng lexical pool từ Top-30 lên Top-50 làm query sufficiency tăng tối thiểu từ 50,62% lên 56,79%. Mở rộng đến Top-100 tăng mức tối thiểu lên 62,96%. Phần lớn query còn thiếu không thất bại vì hoàn toàn không có bằng chứng trong corpus; nguyên nhân quan sát được chủ yếu là continuation/header cần thiết bị xếp ngoài Top-100 hoặc representation OCR không tự đủ để hình thành support set.

Kết quả này chỉ là audit về giới hạn candidate pool. Nó không thay thế metric RQ2 đã khóa và không cho phép đưa candidate ngoài Top-30 vào các so sánh BM25/Hard/Soft/SG-STR hiện tại.

