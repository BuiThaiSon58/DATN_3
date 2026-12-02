# Gold Final v1 đã đóng băng

**FINAL_GOLD_V1_FROZEN** · 2026-12-02T16:27:57+07:00 (Asia/Saigon)

- Gold có 3.669 records. Mẫu chấm khóa ở 3.621 chunk thuộc 41 PDF. Danh sách khóa ghi đủ 48 record bị loại và lý do.
- SHA-256 Gold là `777beae49ad724e7fd8de429544c7c1de02ab3a1287daa43286395cc1300981e`. SHA-256 manifest là `40fc1146610c1fdc4bb76853402a7e8ccffad840b45db39e2da2b6a6e3368185`.
- Đã đối chiếu checksum của PDF nguồn, clean/raw chunks, 1742 tệp OCR cache với manifest sinh dữ liệu, evaluator, hai snapshot và ma trận sáu cấu hình với Method Freeze.
- Đơn vị chấm là chunk. PS-EM, VPM-EM và issuance coverage micro có mẫu số 3.621. Mẫu số precision và các tỷ lệ theo tập con phụ thuộc kết quả. Định nghĩa đầy đủ và quy tắc macro theo PDF nằm trong manifest và giao thức đã khóa.
- Gold gốc, các revision, 174 hiệu chỉnh, 27 xác minh nhãn hiện tại và 90 quyết định OCR chỉ ghi nhận được bảo toàn. Có 9 ánh xạ chưa rõ kỳ trong 8 record đã loại. Còn 853 ánh xạ P3 ngoài mẫu chưa rà soát.
- Dọn ba thư mục tạm tạo khi review ảnh. Các phiếu, ảnh bằng chứng và nhật ký trong repository được giữ để truy vết.
- Final inference chưa chạy và chờ phê duyệt riêng.

[Manifest](FINAL_GOLD_V1_FREEZE_MANIFEST.json) · [Danh sách chấm và các record loại](FINAL_GOLD_V1_SCORING_COHORT.json)

Hồ sơ đóng băng được chuyển vào thư mục freeze của Final v1. Đường dẫn Gold dùng để chấm là `../gold/value_period_gold.jsonl`. Thư mục audit giữ nguyên các tệp lịch sử và checksum của chúng.
