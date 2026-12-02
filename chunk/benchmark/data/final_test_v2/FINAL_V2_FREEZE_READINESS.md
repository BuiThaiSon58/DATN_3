# FINAL_V2_FREEZE_READINESS

**FINAL_V2_FREEZE_READY** · 2026-12-02T17:05:04+07:00

Gold v2 có **3.734 records** trên 44 PDF, gồm **3.686 HUMAN_APPROVED** trên 42 PDF và **48 EXCLUDED**. Đơn vị chấm là dòng bảng. PS-EM micro, VPM-EM micro và issuance coverage micro có mẫu số **3.686**. Issuance precision dùng số dòng được công bố. Tỷ lệ sửa đúng và sửa sai dùng số dòng Extracted sai và đúng tương ứng theo từng metric. Macro dùng các PDF có mẫu số xác định.

Tập ghép cặp có **3.601 dòng đủ điều kiện chấm trên 39 PDF**. Có 48 dòng chung EXCLUDED, 20 dòng chỉ có ở v1 và 85 dòng chỉ có ở v2. Trong 20 dòng chỉ có ở v1, 18 dòng CII trang vật lý 42 được ghi MISSING_DUE_TO_EXTRACTION và nằm ngoài tập ghép cặp. Các dòng này không có record EXCLUDED trong v2.

Phê duyệt giữ kỳ của **170 ánh xạ thuộc 85 dòng OCR**. Ghi **19 ca OCR LOG_ONLY**. Kết luận kiểm toán giới hạn ở nhóm 170 ánh xạ. Gold, OCR và eligibility giữ nguyên.

- SHA-256 Gold v2: 64eafc9c999d554d11eda06ae5cc8e7a4a989866684d747a3aab4f688fa9debc
- SHA-256 Gold v1: 777beae49ad724e7fd8de429544c7c1de02ab3a1287daa43286395cc1300981e
- SHA-256 manifest ghép cặp: 2b508c366a47128dd432356917ba30367f1758963e245c5e8dcdda70919cd7e8

Đã đối chiếu checksum của manifest v2, PDF nguồn qua hai phiên bản, Gold và cohort v1, chunks và các tệp khóa trong Method Freeze. Đã kiểm tra ID, giá trị, cột và cấu trúc kỳ giữa Gold và chunks. Final v2 chờ đóng băng, Final inference chưa chạy.

[Manifest ghép cặp](FINAL_V2_MATCHED_SUBSET_MANIFEST.json) · [Quyết định rà soát](gold_sync_audit/FINAL_V2_USER_ADJUDICATION.json)
