# Biên bản hoàn thiện báo cáo SG-STR ngày 25/12/2026

**READY WITH MINOR MANUAL CHECKS**. Các đối chứng định lượng đã khớp ở phạm vi công bố. Trước khi in, kiểm tra cỡ chữ trong ảnh giao diện trên giấy A4, thông tin hai trang bìa và bản nhận sau khi sao chép.

[Word](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v2.docx) · [PDF](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v2.pdf) · [Tái cấu trúc chatbot](CHATBOT_REPORT_RESTRUCTURE.md) · [Hồ sơ phiên bản](../../results/chatbot/experimental-release/ARTIFACT_INDEX.md)

## A. Phiên bản và phạm vi

- Kho cục bộ ở nhánh main, HEAD ban đầu `4345dfc5c652c375501bf1b50ccf8f275be00237`. Git đã báo thay đổi tại `apps/chatbot/backend/app/documents/report_info.py`, `tests/chatbot/test_finance.py`, chín SQLite ở ba thư mục kiểm thử trình duyệt hiển thị D trong điều kiện truy cập hạn chế và ba thư mục qa-upload chưa theo dõi. Giữ nguyên trạng thái này. Không tạo commit, tag, push, đổi nhánh hoặc sửa logic.
- Nguồn [Word v1](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v1.docx) SHA-256 `453d516450a2916afb7b2545c7b63c0e593cec7a87069ac6efe58514a1f47707` và [PDF v1](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v1.pdf) `38e3431dad44cc6c674f0155de5d30e80645a13216a25d379e66ac4aafc043fd` đều khớp bản kê hồi quy.
- Bản v2 tạo riêng bằng Python, python-docx, lxml và Matplotlib. Microsoft Word qua COM cập nhật field hai lượt, phân trang, lưu DOCX rồi xuất PDF. Kiểm tra bằng PyMuPDF, trình đọc ZIP/XML, NumPy, SciPy, pytest và Chrome.
- SHA-256 Word v2 `49b201b41c2adcad9b62b113d2aae6c288ed89383d982debef7b1ed295bd59c5`. PDF v2 `9af4889b9d44102a03de57f5742765d086a23b56852a98a26edbaf7515cd51c9`. Danh sách đầy đủ ở `SHA256SUMS_v2.txt` cùng thư mục.

## B. Chỉnh sửa theo vị trí và căn cứ

| Vị trí | Vấn đề hoặc nội dung cũ | Cách xử lý và căn cứ |
|---|---|---|
| Tóm tắt, Abstract, Chương 1 và 6 | Dễ suy rộng kết quả kiểm chứng kỳ sang độ đúng của chatbot | Đồng bộ phạm vi đề tài, đơn vị đo, điều kiện truy vấn và giới hạn hai PDF FPT. Đối chiếu bảng Word và [bản ghi tính lại](v2_audit/checks.json). |
| Chương 4, phần RQ | Chưa thể hiện rõ đầu vào phía câu hỏi | Nêu `gold_query_provenance`, `required_fields`, phần tự động và phần chú giải. Đối chiếu [rank_pair](../../experiments/rq1_rq2/run.py), [xử lý nguồn](../../src/utils/provenance_matching.py) và [chấm điểm](../../experiments/rq1_rq2/metrics.py). |
| Mục 4.5 | Ba mục trộn kiến trúc và tham số | Tám mục, Hình 4.7 và ba bước kiểm tra riêng. Đối chiếu [dịch vụ](../../apps/chatbot/backend/app/chat_service.py), [truy hồi](../../apps/chatbot/backend/app/documents/search.py), [dữ kiện](../../apps/chatbot/backend/app/documents/finance.py), [kiểm tra câu trả lời](../../apps/chatbot/backend/app/verification.py). |
| Mục 5.1–5.3 | Có kết quả chính thức, cần làm rõ mẫu số và bất định | Giữ số đúng, bổ sung cách đọc precision, sai sau sửa, điều kiện xếp hạng, bảy câu FPT và giới hạn thống kê. Đối chiếu [bản chính thức](../../results/rq1_rq2/final-official-20261224/ACCEPTANCE.md) và [thống kê ghép cặp](../../results/chatbot/final_acceptance/paired_statistics.csv). |
| Mục 5.4 và giới hạn | Hai ví dụ ứng dụng chưa phân tách các đợt thử | Tám mục theo giao thức, có 82/68/50/18, 81/155, giới hạn 50/81, lỗi Q052, B065, kịch bản nhiều lượt, PDF mới, tốc độ và kiểm thử. Giữ Bảng 5.13 và Hình 5.10–5.12. |
| Phụ lục A, B | Nguồn dự đoán cũ và quy trình chấm chưa dễ kiểm chứng | A.1, A.2, A.8 chỉ rõ gói kiểm chứng, nhãn sau phân xử, đầu vào, đầu ra. A.9 thêm bảy mục cấu hình và kiểm chứng. Bổ sung căn cứ kiểm tra khoảng bootstrap ở B. |
| Tham chiếu và bố cục | Hai lần trỏ đến mục 5.6 không tồn tại, bảng viết tắt tràn hai dòng sang trang kế | Chuyển đến B.2 và B.2.2 theo nội dung, cập nhật các danh mục, giảm khoảng cách riêng trong bảng viết tắt, giữ phần hướng dẫn cuối A.9 cùng lệnh chạy. |
| Tài liệu kho | Lẫn lệnh đối chiếu 20/12 và kết quả 24/12, cấu hình OCR rải rác | Cập nhật [README](../../README.md), [thực nghiệm](../../docs/EXPERIMENTS.md), [hiện trạng](../../docs/CURRENT_STATE.md), [cài đặt](../../docs/INSTALLATION.md), [demo](../../docs/DEMO.md). Giữ hồ sơ lịch sử nguyên bản. |

## C. Đối chiếu yêu cầu

| Phần | Tình trạng | Kết quả và giới hạn |
|---|---|---|
| I–III. Báo cáo nguồn, an toàn và Git | PASS | V1 khớp bản kê, 7.454 tệp có mã băm ban đầu khớp khi kiểm tra lại. Phạm vi liệt kê tại [protect.py](v2_audit/protect.py). |
| IV. Tách nghiên cứu, kiến trúc, thực nghiệm và phát triển | FIXED | Phân biệt cơ chế kiểm tra kỳ, tính đủ của dữ kiện và tính có căn cứ của phản hồi. |
| V. Xác định phiên bản lịch sử | PARTIALLY VERIFIED | Có tệp, cấu hình và mốc lưu. Commit thực thi, thay đổi cục bộ lúc chạy, môi trường và prompt từng lượt còn thiếu. |
| VI. Tính công bằng OFF/ON | PASS | Chỉ đánh giá tác động khi giữ yêu cầu truy vấn cố định. Hai nhánh cùng nhận thông tin đã chú giải. |
| VII. Hỏi đáp, truy hồi, hội thoại và tài liệu | PASS | Kiểm tra tệp kết quả, chấm nhóm, kiểm tra Demo trên bản phát triển và kiểm tra nguồn B065. Phạm vi chi tiết ở D. |
| VII. Chấm ngữ nghĩa toàn diện và tái tạo phiên Ollama | NOT VERIFIED | Chỉ có phân tích trường hợp và dấu vết, không có đánh giá viên độc lập cho toàn bộ câu sinh. |
| VIII–IX. Kiến trúc và đánh giá | FIXED | Mục 4.5 và 5.4 đều có tám mục con. |
| X. Chấm lại Final v1 từ dự đoán | PASS | Khớp các dòng, chỉ số và khoảng dựa trên PDF. |
| X. Tái tạo toàn bộ PDF → OCR → suy luận lịch sử | NOT VERIFIED | Gói kiểm chứng chứa phần dấu vết cần để chấm, không đại diện cho toàn bộ môi trường thực thi. |
| XI. Số liệu, McNemar, bootstrap và Gold | PASS | Kiểm tra các bảng chính và toàn bộ JSON chấm lại, không sửa nhãn hoặc công thức. |
| XII–XIV. Phụ lục, các chương, tham chiếu | FIXED | Bảy mục A.9, thống nhất mẫu số và tham chiếu. |
| XV–XVII. Tài liệu, văn phong và gói nộp | FIXED | Tách hướng dẫn tái lập và phát triển. Bổ sung xử lý lỗi OCR. Kiểm tra liên kết nội bộ. |
| XVIII. Định dạng số | PASS | Xem mục E. Bản in thật chưa được kiểm tra. |
| XIX. Kiểm thử chỉ định | PASS | 286 đạt, 0 lỗi, 0 trượt, 0 bỏ qua. |
| XX–XXIII. Phát triển tiếp và bàn giao | PASS | Hai biên bản, bộ hồ sơ phiên bản, chỉ dẫn bảo toàn, giới hạn và điều kiện phát triển. |

## D. Xác minh khoa học

### Final v1

Từ 3.669 dòng, loại 48, còn 3.621 dòng trên 41 PDF. Có 44 PDF trong thư mục nguồn và 41/41 tệp dùng để chấm khớp mã băm trong manifest. Gói kiểm chứng lấy nguyên byte từ commit `546600bc0fb52c91d42757ef747cb3c3c0b48942`, đường dẫn gốc `output/sgstr_thesis/SGSTR_REVIEWER_ARTIFACT.zip`. Bộ chấm lịch sử `chunk/benchmark/scripts/score_final_v1_batch.py` có Git blob `d0d14fbb2351a819c89290d711eae688b724cd49`. Bảng và manifest dự đoán lịch sử nằm ở `chunk/benchmark/results/final_v1_all_20261203_145243_6d75f203/` trong cây Git đó.

| Chỉ số | Kết quả đối chiếu |
|---|---|
| PS-EM | Extracted 28,86%, v1.0 đạt 44,46%, v1.1 đạt 42,28%. v1.0 cao hơn v1.1 trên Final v1. |
| VPM-EM v1.1 | 42,23%. Sửa đúng 484 ánh xạ dòng theo VPM-EM và 486 theo PS-EM. |
| Quyết định | 596 KEEP_VERIFIED + 532 RECONCILE + 2.493 ABSTAIN = 3.621. |
| Công bố | 1.128/3.621 = 31,15%. Trong số đó 1.050 đúng và 78 sai theo PS-EM, precision 93,09%. |
| Hiệu chỉnh | 486/532 = 91,35% đúng theo PS-EM. Không có dòng đúng chuyển thành sai, vẫn có 46 dòng sai trước và sau hiệu chỉnh. |

[Kiểm tra chấm lại](v2_audit/final_replay/REPLAY_VALIDATION.json) đạt LOCAL_SCORING_REPLAY_MATCH cho 18.105 đối tượng, mốc Extracted và khoảng lấy mẫu lại theo PDF.

### RQ1 và RQ2

[Báo cáo vòng đầu](../../data/gold/rq1/RQ1_TOP100_ANNOTATION_REPORT.md) ghi 117 liên quan, 8.579 không liên quan và bốn chờ. [Sau phân xử](../../data/gold/rq1/final_top100/manifest.json) có 119 và 8.581, đủ 87 × 100. Trong 87 câu, 75 có ít nhất một đoạn liên quan và 12 thiếu ngay trong tập ứng viên. [RQ2](../../data/gold/rq2/manifest.json) có 81 câu, 155 đơn vị, 6.482 cặp, 92 FULL, 165 PARTIAL, 6.225 NONE, 131 nhóm, 17 ánh xạ đủ điều kiện.

| Top 5 | Recall trên 87 | nDCG | MRR | Coverage trên 81 | Sufficiency trên 81 |
|---|---:|---:|---:|---:|---:|
| BM25 | 42,28% | 35,87% | 41,07% | 30,64% | 23/81 |
| Hard OFF | 37,91% | 37,05% | 45,96% | 28,42% | 21/81 |
| Hard ON | 45,13% | 43,65% | 52,28% | 38,29% | 28/81 |
| Soft OFF | 61,80% | 53,59% | 57,32% | 41,50% | 32/81 |
| Soft ON | 63,33% | 54,32% | 57,61% | 51,38% | 39/81 |

Hai JSON đọc từ [thư mục chấm lại](v2_audit/rq_replay/) khớp toàn bộ kết quả chính thức. Phía truy vấn dùng ràng buộc đã chú giải để cô lập thay đổi phía tài liệu. Văn bản BM25 và trường yêu cầu giữ nguyên giữa OFF/ON. Nhãn relevance và nhóm chỉ tham gia chấm. Hạn chế còn lại là kết quả chưa bao gồm lỗi tự phân tích câu hỏi.

Với Soft, FPT tăng từ 7 lên 14/36 tại Q002, Q009, Q010, Q011, Q012, Q027 và Q028. HPG giữ 15/18, VNM giữ 10/27. Tính lại 120 dòng đối chứng bằng 20.000 mẫu ghép cặp theo câu, seed 20261224. Recall@5 tăng 1,53 điểm phần trăm, khoảng 95% [0,00 đến 4,21]. Sufficiency@5 tăng 8,64 điểm, khoảng [2,47 đến 14,81], bảy tăng, 74 giữ, không giảm, McNemar chính xác hai phía p = 0,015625. Có nhiều phép so sánh và nhiều câu dùng chung PDF, do đó chỉ diễn giải thăm dò.

### Chatbot và kiểm thử

| Nhóm | Số liệu và cách hiểu |
|---|---|
| Demo | ON ban đầu 56/68. Hồi quy OFF 36/68, ON 68/68. Hai nhánh đều từ chối đúng 18/18. ON trả đúng 50/50, OFF 18/50. Tập tự động gồm 56 ca FPT hợp nhất quý I/2026, 12 ca FPT công ty mẹ quý II/2026. Mỗi nhánh chạy 82 ca, loại 14 khỏi mẫu số tự động, ghi 0 lần gọi mô hình. |
| Truy hồi ứng dụng | Top 5 OFF và ON đều đủ 38/81 và 79/155 đơn vị, giảm một đơn vị so với đợt đầu. Thích ứng ON đạt 40/81 và 84/155. Khi tắt bổ sung dòng ngoài cửa sổ, hai số này không đổi. Thêm Q009, Q047, Q089, mất Q052. |
| Giới hạn và lỗi | Hợp tối thiểu của các nhóm theo câu cần 1, 2, 3, 4 đoạn lần lượt ở 34, 14, 1, 1 câu. Có 31 câu thiếu nhóm cho ít nhất một đơn vị. Giới hạn theo nhóm là 50/81. Mục tiêu cũ 53/81 trong TONG_KET.md vượt giới hạn này ba câu. Ứng dụng còn bỏ sót 10 câu có thể đủ. Ở Q052, dòng đứng đầu bị loại khỏi nguồn dùng được. Trên bản phát triển có xung đột 821.809.167.327 so với 70.509.167.327 + 1.300.000.000 VND. |
| Ollama | 9 lượt mỗi nhánh gồm 5 lượt gọi thật. Hồi quy có 0/10 lượt gọi quá hạn, 2/5 OFF và 3/5 ON báo chưa xác minh. B065 ngoài 68 ca, nguồn ở trang 19 FPT hợp nhất quý II/2025 nêu quyền nhận lãi đầu tư. Câu trả lời dùng mốc ngày ở trang 39 và 33, thiếu căn cứ cho điều kiện ghi nhận cổ tức. |
| Độ trễ lưu trữ | Demo OFF p50/p95 là 72,07/118,56 ms, ON 65,27/84,01 ms trên 82 ca mỗi bên. Ollama OFF 2,88/3,74 giây, ON 2,75/3,83 giây trên năm lượt gọi mỗi bên. Không đo tải lạnh toàn bộ. |
| Nhiều lượt và PDF bổ sung | 10/10 kịch bản sau chấm lại có sửa tiêu chí và giá trị kỳ vọng. DBC, LBM và VTD đạt 3/3 cả hai nhánh sau sửa, đã dùng phát triển. Sàng lọc mười PDF khác chưa đo hỏi đáp. |
| Phần mềm lưu trữ | 230 bài đạt và 3 ca Chrome đạt trong XML ngày 25/12. |
| Kiểm tra trực tiếp lần này | [52 nghiên cứu](v2_audit/research.xml) gồm 3 RQ1, 40 RQ2 và 9 tích hợp, [231 ứng dụng](v2_audit/app.xml) và [3 Chrome](v2_audit/browser.xml) đạt. Không cộng với lượt lịch sử. Có cảnh báo thư viện trong quá trình kiểm thử, không có lỗi hay ca bỏ qua. |
| Chạy trực tiếp thành phần | [Đối chiếu theo định danh](v2_audit/handoff.json) trên mã phát triển khớp câu trả lời, strict, phân loại và số lần gọi ở 164/164 lượt Demo. 81/81 câu thích ứng khớp danh sách chọn, từng đơn vị và trạng thái. Không chạy Ollama mới. |

## E. Hình thức và trình bày

- Word và PDF v2 có 121 trang vật lý, gồm hai bìa, i–xiii và trang 1–106. Các chương mở ở 1, 5, 11, 16, 43 và 70. Trong PDF, Chương 5 ở trang vật lý 58 và Chương 6 ở 85. Giữ ba section và các phần đầu trang, footnote, endnote của tài liệu.
- 38 bảng Word gồm bảng viết tắt và 37 bảng có chú thích. 27 đối tượng hình gồm 26 ảnh gốc, thêm sơ đồ Hình 4.7. Danh mục có 25 mục hình. 10 công thức đánh số (3.1–3.5 và 4.1–4.5) cùng văn bản với v1. Hai bản đều không có đối tượng công thức OMML.
- Mục lục và danh mục dùng dòng tiêu đề kèm trường tham chiếu trang. Đã cập nhật trong Word, đối chiếu đủ 179 đích trong PDF với số trang đã ghi. 307 bookmark. Không phát hiện đích nội bộ thiếu, lỗi trường, tệp ZIP/XML hỏng, ảnh gốc mất, trang trắng hoặc dấu nhắc tạm theo bộ kiểm tra. Xem [kết quả cấu trúc](v2_audit/layout.json).
- Đã kết xuất hình thu nhỏ toàn bộ tài liệu, xem các trang bìa, tóm tắt, danh mục, công thức, 4.5, 5.4, Bảng 4.5 và 5.10–5.13, Hình 5.10–5.12, kết luận, tài liệu tham khảo và phụ lục. [Một số trang sau chỉnh sửa](v2_audit/selected.png). Bảng viết tắt gọn trong một trang. Mũi tên từ khâu chọn bằng chứng đi tới kiểm tra dữ kiện. Giữ trang kết ngắn ở cuối Chương 2 để Chương 3 mở trang mới.
- Kiểm tra bản in thử trên A4, nhất là các ảnh giao diện ở trang in 63–64. Dùng PDF nếu máy nhận thay phông chữ hoặc cập nhật field làm thay đổi phân trang. Chưa thử in trên thiết bị thực, chưa thử lại bằng LibreOffice.

## F. Giới hạn và điều kiện bàn giao

1. Hai mốc `ff1defc` và `4345dfc` xác nhận việc lưu kết quả. Không có bằng chứng đầy đủ về commit thực thi, mã chưa commit, môi trường, chỉ mục, prompt và trọng số của từng lượt. Chưa tái tạo toàn bộ bản lịch sử. [Chi tiết](../../results/chatbot/experimental-release/LIMITATIONS.md).
2. Các phép thử bản phát triển dùng dữ liệu dựng sẵn hoặc môi trường kiểm thử cục bộ. Không gọi API trả phí, tải mô hình hay thay đổi cấu hình. Không có phép kiểm tra ngữ nghĩa toàn diện hoặc đo độ chính xác trên doanh nghiệp mới. Không có bộ kiểm thử chỉ định nào bị chặn.
3. PDF v2 bị quy tắc ở dòng 11 của .gitignore bỏ qua. ZIP kiểm chứng Final v1 là tệp cục bộ chưa đưa vào Git. Kiểm tra bản sao thực tế và mã băm khi giao. Không giả định một bản clone sẽ chứa các tệp này. Hướng dẫn đi kèm cần dữ liệu và cấu trúc đường dẫn tương ứng.
4. Kiểm tra họ tên, mã số sinh viên, tên giảng viên trên bìa và chất lượng ảnh in. Nếu bảo vệ bằng phiên bản mới, giới thiệu điểm khác và kiểm tra lại kịch bản đó.

## G. Tệp và cách kiểm tra

### Danh sách bàn giao

- Đã sửa năm tệp hướng dẫn nêu ở B. Không thay đổi README lịch sử của Gold, nhãn, corpus, câu hỏi, SG-STR, cấu hình, xếp hạng, metric, mã ứng dụng hoặc bài kiểm thử của dự án.
- Tạo Word/PDF v2, hai biên bản Markdown và `SHA256SUMS_v2.txt` trong `output/sgstr_thesis/`. [Hồ sơ thực nghiệm](../../results/chatbot/experimental-release/MANIFEST.json) bao gồm bản kê và bốn tài liệu cấu hình, chỉ mục, tái lập, giới hạn. Bản kê định danh 36 tệp nghiệm thu và 29 tệp đợt sau.
- [Thư mục kiểm tra](v2_audit/) chứa script, XML, JSON, ảnh, kết quả chạy lại và [ZIP kiểm chứng](v2_audit/SGSTR_REVIEWER_ARTIFACT.zip) SHA-256 `3f40e83f1c58edac0e8c4091c865838d5a57d39ec7dede86774ed1bb9e079013`. Bản giải nén `kit/` và các bản tính lại phục vụ kiểm tra cục bộ. Có thể tái tạo chúng từ ZIP và lệnh dưới đây.
- Đề xuất loại khỏi bản nộp công khai các thư mục `.browser-rev02/`, `.browser-rev03/`, `.browser-followup-tmp/`, SQLite do trình duyệt thử nghiệm tạo, môi trường ảo, cache Python và pytest, node_modules, tệp khóa Word, log tạm, .env và dữ liệu người dùng. Ba thư mục `results/chatbot/final_acceptance/qa-upload-*/` có thể cần cho kiểm tra PDF cục bộ, cần giữ riêng và xác nhận quyền chia sẻ. Giữ fixture, XML, ảnh nguồn, cấu hình mẫu, Gold và log nghiên cứu. Không loại hàng loạt 115 tệp .log do Git quản lý.
- Gợi ý ignore hẹp cho lần sau gồm `/.browser-rev*/test_*/chatbot.sqlite3`, `/.browser-followup-tmp/test_*/chatbot.sqlite3` và `/output/sgstr_thesis/~$*.docx`. Chưa sửa .gitignore. Các tệp đã được theo dõi không bị gỡ bằng quy tắc ignore.

### Nhật ký lệnh và hiện vật

Đã chạy từ gốc dự án với thư mục đầu ra riêng. Nếu muốn lặp lại, dùng bản sao sạch, đặt tên đích mới và chỉ định vị trí XML tương ứng. Không dùng thư mục có dữ liệu cá nhân làm basetemp của pytest.

```powershell
python main.py check
python -B output/sgstr_thesis/v2_audit/kit/reproduce.py --out output/sgstr_thesis/v2_audit/final_replay --bootstrap
python main.py evaluate --run-dir results/rq2/frozen-gold-20261224 --official --output-dir output/sgstr_thesis/v2_audit/rq_replay
python -m pytest -q -p no:cacheprovider --basetemp .v2rq tests/rq1 tests/rq2 tests/integration/test_sgstr_rq_ablation.py --junitxml=output/sgstr_thesis/v2_audit/research.xml --tb=short
python -m pytest -q -p no:cacheprovider --basetemp .v2app tests/chatbot tests/integration/test_chatbot_backend.py tests/integration/test_chatbot_acceptance.py tests/integration/test_chatbot_pdf.py --junitxml=output/sgstr_thesis/v2_audit/app.xml --tb=short
python -m pytest -q -p no:cacheprovider --basetemp "$env:TEMP/sgstr_v2_browser_b57d922" tests/integration/test_chatbot_browser.py --junitxml=output/sgstr_thesis/v2_audit/browser.xml --tb=short
python -B -X utf8 output/sgstr_thesis/v2_audit/development.py output/sgstr_thesis/v2_audit/development
```

[Cách chuẩn bị ZIP và đầu vào](../../results/chatbot/experimental-release/REPRODUCIBILITY.md). Các lệnh sau dùng `python -X utf8 output/sgstr_thesis/v2_audit/<tên script>`. Chạy trong bản sao khi muốn tạo lại kết quả kiểm tra, tránh ghi đè bằng chứng lần bàn giao.

| Script | Đầu vào, đầu ra và vai trò |
|---|---|
| protect.py | Đọc các tệp bảo toàn, tạo protected.json lần đầu và so sánh các lần sau. Phụ thuộc Git và dữ liệu tại máy. |
| build_v2.py | Dùng Word v1 làm mẫu, sinh architecture.png và DOCX v2. Chỉ chạy với đích mới. Sau đó dùng Word cập nhật field, phân trang và xuất PDF. |
| layout.py | Kiểm tra ZIP, XML, cấu trúc Word, đọc PDF và sinh layout.json, pages0–4.png. |
| verify.py | Đọc tệp chấm lại, bảng Word v2, Gold, dấu vết, XML và bảng thống kê, xuất checks.json. |
| development.py | Nhận thêm đường dẫn đích mới. Dùng bộ kiểm thử sẵn có, lưu Demo OFF/ON và bằng chứng thích ứng dưới development/. |
| handoff.py | Đối chiếu Word, PDF, tệp băm, liên kết, thống kê và bản ghi thành phần, xuất handoff.json cùng SHA256SUMS_v2.txt khi có đủ tài liệu. |

Các kết quả kiểm tra này bổ sung bằng chứng cho báo cáo. Số liệu công bố vẫn lấy từ đúng hồ sơ lịch sử và lượt chính thức.
