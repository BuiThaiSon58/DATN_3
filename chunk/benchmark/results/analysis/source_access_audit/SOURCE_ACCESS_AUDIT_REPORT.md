# Audit khả năng truy cập PDF nguồn của SG-STR v1.1

**Ngày kiểm toán 14/12/2026.** Audit hiện trạng trước khi triển khai Source Access Layer. Số liệu lấy từ PDF nguồn, chunks, cache và trace của các lượt đã hoàn thành. Bước này giữ nguyên mã phương pháp, Method Freeze, Gold, mẫu số và kết quả thực nghiệm.

## Kết luận

- **7.356/7.356 dòng đủ điều kiện** trong các lượt Development, Adaptation và Final v1 đã có hình học nguồn ở mức tối thiểu. Có **0/7.356 dòng** thiếu hình học nguồn theo định nghĩa audit. Các lượt đã chấm có sẵn OCR cache hoặc dữ liệu hình học đã đăng ký ở những trang cần OCR. Chất lượng của bằng chứng đã trích xuất vẫn có thể ảnh hưởng đến kết quả.
- **Ở RQ1, cả 122/122 trang có dòng bảng đều không có từ native và không có OCR cache ở đầu vào đã kiểm tra.** Khi chỉ cấp PDF và chunks cho `src` hiện tại, nhánh đọc native sẽ thiếu chữ và tọa độ cho **1.114/1.114 dòng**. Đây là kiểm tra khả năng cung cấp đầu vào. Chưa có quyết định SG-STR hay điểm RQ1 mới từ audit.
- **Điều kiện “số từ bằng 0” bỏ sót trang cần OCR.** Có **4 trang chứa 59 dòng đủ điều kiện** trong Adaptation test và Final v1 có từ native nhưng không đạt kiểm tra chất lượng. Cả bốn trang đã dùng OCR cache trong các lượt lịch sử. Hai ảnh trang được kiểm tra trực tiếp cho thấy lớp chữ chỉ chứa dấu xác thực hoặc chữ ký, còn bảng số liệu nằm trong ảnh.

## 1. Phạm vi và cách đo

- **Population lịch sử.** Development có 812 dòng đủ điều kiện. Adaptation dùng Gold revision 124 với 1.926 dòng dev và 997 dòng test. Final v1 dùng 3.621 dòng theo cohort đã khóa. Có 7.420 dòng inference lịch sử, trong đó 64 dòng đã `EXCLUDED` theo các Gold tương ứng.
- **Cấp trang.** Bảng chính dùng các trang vật lý có ít nhất một dòng đủ điều kiện. Chỉ báo scan yêu cầu **không có từ native và ảnh lớn nhất phủ ít nhất 50% trang**. Chỉ báo này có thể bỏ sót trang scan đính chữ hoặc các trang ghép từ nhiều ảnh. “Native đạt kiểm tra” dựa trên `is_text_usable` của chunker ở cấp trang. Kiểm tra này chưa xác nhận lớp chữ có phủ đúng bảng.
- **Cấp dòng.** Nguồn đọc được khi hình học được chọn có kích thước hợp lệ và ít nhất một từ có tọa độ trong trang. Cột bbox còn yêu cầu bbox của chunk nằm trong khung hình học đó. Định vị dòng lấy từ `E1 PASS` và `row_localized=true` trong trace. “ABSTAIN tại đọc nguồn hoặc E1” gồm lỗi truy cập nguồn trực tiếp và E1 thất bại sau khi đã đọc được hình học. ABSTAIN sau E1 PASS được ghi riêng.
- **Cấp giá trị.** Các lượt lịch sử đếm ánh xạ Gold. RQ1 đếm giá trị trích xuất. Trạng thái tiếp cận và định vị được lấy từ dòng chứa giá trị. Chỉ số ở cấp này chưa đo độ đúng của từng ánh xạ hay VPM-EM.
- **Tính toàn vẹn.** Đối chiếu checksum snapshot, Gold đúng revision, chunks, PDF nguồn, trace trang, quyết định và source evidence. Final v1 dùng manifest, page processing và decisions từ commit `546600b`. Source evidence cục bộ khớp SHA-256 của lượt đó. Các cache dùng ở Final v1 khớp freeze manifest. Liên kết theo `chunk_id`, tài liệu và trang khớp population của các lượt.

## 2. Kết quả theo trang

| Tập | Trang có dấu hiệu scan | Native đạt kiểm tra cấp trang | Trang scan có OCR cache |
|---|---:|---:|---:|
| Development | 48/107 (44,86%) | 54/107 (50,47%) | 48/48 |
| Adaptation dev | 220/220 (100%) | 0/220 (0%) | 220/220 |
| Adaptation test | 96/125 (76,80%) | 1/125 (0,80%) | 96/96 |
| Final v1 | 372/426 (87,32%) | 15/426 (3,52%) | 372/372 |
| RQ1, chẩn đoán đầu vào | 122/122 (100%) | 0/122 (0%) | 0/122 |

Cột cache đếm tệp có sẵn. Development thực tế dùng hình học đã đăng ký trên 59 trang, đọc trực tiếp OCR cache trên 28 trang và lấy native text trên 20 trang. Trong 48 trang có dấu hiệu scan, 24 trang dùng OCR qua hình học đã đăng ký và 24 trang dùng nhánh OCR cache.

Tính cả các trang thuyết minh và trang văn bản trong các PDF trên, số trang có dấu hiệu scan lần lượt là **303/716** ở Development, **737/751** ở Adaptation dev, **506/791** ở Adaptation test, **1.581/1.934** ở Final v1 và **361/369** ở RQ1. Tám trang còn lại của RQ1 có từ native nhưng lớp chữ không đạt kiểm tra chất lượng. Cách kiểm tra cả tài liệu này có ý nghĩa với các căn cứ về kỳ nằm ngoài trang chứa bảng.

## 3. Kết quả theo dòng và theo ánh xạ

| Tập | Đọc được hình học nguồn | Thiếu hình học nguồn | Có hình học và bbox cùng khung | Định vị dòng thành công | ABSTAIN tại đọc nguồn hoặc E1 |
|---|---:|---:|---:|---:|---:|
| Development | 812/812 | 0/812 | 808/812 | 808/812 (99,51%) | 4/812 |
| Adaptation dev | 1.926/1.926 | 0/1.926 | 1.926/1.926 | 1.905/1.926 (98,91%) | 21/1.926 |
| Adaptation test | 997/997 | 0/997 | 997/997 | 992/997 (99,50%) | 5/997 |
| Final v1 | 3.621/3.621 | 0/3.621 | 3.621/3.621 | 3.579/3.621 (98,84%) | 42/3.621 |
| RQ1, chẩn đoán đầu vào | 0/1.114 | 1.114/1.114 | 0/1.114 | — | — |

Final v1 có 437 trang trong inference đầy đủ và 426 trang có ít nhất một dòng đủ điều kiện. Adaptation test tương ứng có 127 và 125 trang. Bốn dòng Development có bbox ngoài khung hình học vẫn nằm trong population.

| Tập | Tổng ABSTAIN | Do thiếu dữ liệu nguồn | E1 thất bại dù có hình học | ABSTAIN sau E1 PASS |
|---|---:|---:|---:|---:|
| Development | 170 | 0 | 4 | 166 |
| Adaptation dev | 1.029 | 0 | 21 | 1.008 |
| Adaptation test | 571 | 0 | 5 | 566 |
| Final v1 | 2.493 | 0 | 42 | 2.451 |
| **Tổng** | **4.263** | **0** | **72** | **4.191** |

Cả 72 ca E1 thất bại ghi `NO_UNIQUE_ROW_MATCH`. Các lý do phổ biến sau E1 PASS ở Final v1 gồm `HEADER_CONTEXT_INCOMPLETE` (1.000), `RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED` (508), `DURATION_CUE_SCOPE_UNVERIFIED` (363), `COMPARATIVE_AS_OF_DATE_MISSING` (181) và `OCR_DATE_TOKEN_INVALID` (84). Reason code cho biết bước kiểm chứng nào chưa đạt. Việc quy nguyên nhân cho OCR, phạm vi bảng hoặc cách resolver sử dụng bằng chứng cần đối chiếu từng ca.

| Tập | Ánh xạ Gold hoặc giá trị trích xuất | Thuộc dòng có hình học nguồn | Thuộc dòng định vị được |
|---|---:|---:|---:|
| Development | 1.655 | 1.655 | 1.647 |
| Adaptation dev | 3.967 | 3.967 | 3.924 |
| Adaptation test | 2.126 | 2.126 | 2.114 |
| Final v1 | 7.770 | 7.770 | 7.682 |
| RQ1, giá trị trích xuất | 2.428 | 0 | — |

## 4. Đối chiếu trực tiếp PDF và hệ tọa độ

| Ví dụ | Quan sát từ ảnh PDF và dữ liệu trích xuất |
|---|---|
| [GAS Q1/2026, trang vật lý 74](../../../data/adaptation/pdf/GAS_Baocaotaichinh_Q1_2026_Hopnhat.pdf#page=74) | Có bảng số dư và tiêu đề ngày trong ảnh. Lớp chữ chỉ có 6 từ thuộc dấu xác thực. Cache của lượt lịch sử có 300 từ. Trang có 17 dòng đủ điều kiện. |
| [VHC Q1/2026, trang vật lý 1](../../../data/final_test/pdf/VHC_Baocaotaichinh_Q1_2026_Hopnhat.pdf#page=1) | Có bảng cân đối kế toán trong ảnh. 60 từ native thuộc khối chữ ký điện tử. Cache của lượt lịch sử có 294 từ. Trang có 24 dòng đủ điều kiện. |
| [FPT Q2/2025, trang vật lý 8](../../../../../data/pdf/FPT_Baocaotaichinh_Q2_2025_Hopnhat.pdf#page=8) | Bảng kết quả hoạt động kinh doanh nằm trong ảnh xoay. PyMuPDF trả 0 từ native. Trang có 19 dòng bảng và bbox của các dòng thuộc khung ngang. |

Ở RQ1, **26 bbox** trên FPT Q2/2025 trang 8 và HPG Q2/2025 trang 5 vượt khung render trực tiếp. Kiểm tra OCR đã lưu từ bước trước xác nhận cả 26 bbox nằm trong khung sau khi xoay 90°. Hình học đã lưu trên **11 trang Final v1** và **3 trang Adaptation** có kích thước ngang/dọc hoán đổi so với render trực tiếp. Tầng chuẩn hóa cần giữ DPI, góc xoay và phép biến đổi của khung tọa độ để bbox của chunks vẫn khớp với dữ liệu nguồn.

## 5. Đối chiếu đề xuất Source Access Layer với mã hiện tại

| Thành phần | Hiện trạng và phạm vi cần bổ sung |
|---|---|
| Cache Loader | Runner độc lập đọc OCR cache theo tài liệu và trang. Runner Development còn đọc hình học đã đăng ký trước. Nhiều cache cùng khớp một trang đang gây lỗi. Audit không gặp cache trùng trên các trang ứng viên. |
| PDF Text Extractor | Đã lấy từ native và chuyển bbox sang pixel ở 250 DPI, có áp dụng ma trận xoay trang. Có thể tái sử dụng bước này. |
| Source Quality Detector | Chunker có `is_text_usable` và nhánh chọn OCR. Đường đọc nguồn của SG-STR chưa dùng kiểm tra này trước khi lấy native. Dấu xác thực và chữ ký cho thấy cần kiểm tra độ phủ vùng bảng sau kiểm tra chất lượng cấp trang. |
| OCR Fallback | Chunker có `ocr_page` dùng Tesseract và ghi tọa độ, DPI qua cấu hình, cùng metadata xoay. Tái sử dụng luồng render, tiền xử lý và OCR hiện có là hướng ít thay đổi nhất. `get_textpage_ocr()` của PyMuPDF cũng dùng Tesseract và trả `TextPage`. Cần xác minh riêng cách chọn DPI, xử lý hướng trang và đưa tọa độ về cùng hệ quy chiếu trước khi dùng làm nguồn thay thế. |
| Geometry Normalizer | Native và OCR đã có các bước quy đổi hoặc ghi metadata riêng. Cần thống nhất kích thước, frame, bbox và nguồn tạo hình học cho trang bảng và trang ngữ cảnh liên quan. |
| Cache Manager | Tên cache gồm tài liệu, trang, DPI, ngôn ngữ và cấu hình tiền xử lý. Cần gắn cache với checksum PDF và phiên bản OCR khi tái sử dụng cho tài liệu mới. |
| Source Validation | E1 đã kiểm tra định vị và các bước sau đã có điều kiện để ABSTAIN. Tầng đọc nguồn cung cấp chữ, tọa độ và trạng thái chất lượng. `load_document_temporal_context` hiện lấy nội dung từ OCR cache và đọc native cho trang còn lại, nên OCR dự phòng cần tính cả trang thuyết minh liên quan. |

Mã đối chiếu [runner độc lập](../../../src/sgstr/pipeline.py#L65), [hình học đã đăng ký](../../../src/sgstr/temporal_pipeline.py#L958), [ngữ cảnh liên trang](../../../src/sgstr/temporal_pipeline.py#L1001), [bộ đọc PDF của chunking](../../../../pipeline_v2/src/parsing/pdf_parser.py#L143), [kiểm tra chất lượng native](../../../../pipeline_v2/src/parsing/text_quality.py#L44) và [khóa OCR cache](../../../../pipeline_v2/src/parsing/ocr.py#L46). Tham khảo [tài liệu PyMuPDF về OCR TextPage](https://pymupdf.readthedocs.io/en/latest/classes/page/text.html#Page.get_textpage_ocr).

## 6. Điều kiện cho bước thực nghiệm sau audit

Thiết kế tầng đọc nguồn theo thứ tự **hình học có sẵn → native đủ chất lượng → OCR dự phòng**. Khi kiểm tra hồi quy, đối chiếu hình học và quyết định của các trang đã đọc được, rồi kiểm tra riêng PDF scan, trang xoay và trang có lớp chữ chỉ thuộc chữ ký.

Bốn cấu hình so sánh trong đề xuất chưa được chạy. Khi hiện thực, `Native-only` và `Cache-free + OCR fallback` cần vô hiệu hóa cả OCR cache lẫn hình học OCR đã đăng ký để kiểm tra đúng biến can thiệp. Các cấu hình giữ cùng Gold và cùng tập dòng, kể cả dòng không đọc được nguồn. Đánh giá tốc độ và độ chính xác thuộc bước thực nghiệm tiếp theo. Final v1 giữ nguyên vai trò kết quả đã khóa và chỉ dùng hậu kiểm cho tầng đọc mới.

[Thống kê, checksum và reason codes dạng JSON](SOURCE_ACCESS_AUDIT_METRICS.json)
