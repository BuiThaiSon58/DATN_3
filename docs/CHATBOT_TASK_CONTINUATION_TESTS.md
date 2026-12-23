# Báo cáo kiểm thử hội thoại nhiều lượt SG-STR

Ngày 23/12/2026 · [Báo cáo triển khai](CHATBOT_TASK_CONTINUATION_REPORT.md) · [Bộ ca mới](../tests/chatbot/test_continuation.py) · [Đối chứng](../tests/chatbot/bench_continuation.py) · [Chrome](../tests/integration/test_chatbot_browser.py)

## 1. Kết quả

| Phạm vi | Kết quả cuối | Đầu vào và giới hạn |
|---|---|---|
| 60 ca mới trong test_continuation.py | 60 đạt | Kiểm thử theo tham số, FastAPI TestClient, kho SQLite tạm và dữ liệu kiểm soát. Một số ca kiểm tra trực tiếp bộ phân tích hoặc bộ phân loại |
| 156 ca Python đã có | 156 đạt | Backend, PDF, nghiệm thu tính năng và các bộ câu hỏi chatbot. Tổng hai hàng là 216 ca, 14,83 giây ở lượt cuối |
| Chrome headless | 3 đạt | Web ở 390 và 1.366 px, thêm một ca FPT tại 390 px. Có hai cảnh báo deprecation từ thư viện WebSocket |
| Node | 7 đạt | Kiểm thử API, stream và kết xuất React hiện có |
| Vite | Build thành công | Build production trước khi thử Chrome |
| Đối chứng FPT | 20/20 phiên sau sửa đạt các điều kiện bên dưới | Mỗi phiên có 4 lượt, cùng một chỉ mục, thêm một phiên khởi động. Không tính 80 lượt này thành 80 testcase độc lập |

Các tỷ lệ trên mô tả mức đạt bộ ca cụ thể. Chưa có phép đo độ chính xác trên mẫu hội thoại ngẫu nhiên từ người dùng thật.

## 2. Cách thiết kế và các ca từng thất bại

Dùng tình huống trong kế hoạch và tin nhắn thực tế làm tiêu chí. Chạy đối chứng trước khi sửa. Trong bộ mới, thay bốn số đã xác minh bằng dữ liệu giả lập cho biên lợi nhuận 20% để phát hiện nếu kết quả vô tình phụ thuộc vào con số 19,84% của FPT. Các phép kiểm tra âm yêu cầu từ chối nâng nguồn, từ chối tạo phép tính khi thiếu thông tin và giữ dữ kiện hợp lệ qua các lượt. Thay đổi thứ tự cột, đơn vị, dấu, kỳ, công ty, bộ tài liệu, phiên và trạng thái SG-STR. Đếm số lần truy xuất để phát hiện việc truy hồi lại khi trình bày lại câu trả lời.

| Lần chạy | Phát hiện | Điều chỉnh và kết quả |
|---|---|---|
| Trước sửa trên chỉ mục FPT | Chặn toàn bộ bảng vì thiếu kỳ dòng tiền. Sau làm rõ, trả tiền đầu kỳ. Yêu cầu trình bày lại lấy đoạn chính sách kế toán | Tạo nhiệm vụ và xử lý theo từng dòng. Đã xác nhận lại qua 20 phiên |
| Vòng đầu bộ mới | 24/27 đạt. Trích dẫn giả [999] thành giá trị thứ hai, “dòng tiền” bị đọc nhầm thành đơn vị đồng, câu hỏi VNM bị gắn vào nhiệm vụ FPT | Bỏ ký hiệu trích dẫn khỏi phần đọc số, ràng buộc đơn vị và thu hẹp điều kiện làm rõ. Chạy lại 27/27 đạt |
| Mở rộng ngoài mẫu chuẩn | 57/58 đạt. Dòng “Vốn chủ sở hữu -” khiến hệ thống tạo yêu cầu mới | Xử lý dấu trống như dữ liệu chưa đủ và giữ mục cũ. Ca đã đạt trong lượt cuối |
| Chrome | Trong quá trình thử khôi phục, phát hiện thanh bên bỏ qua phiên chưa tải tin nhắn. Thiết lập cũ cho ca FPT cũng chưa bảo đảm tài liệu được chọn trước khi gửi | Cho hiển thị phiên từ server, cung cấp danh sách PDF cố định trong bài thử và đợi UI hiện đúng tài liệu. Đã mở lại phiên sau khi xóa bộ nhớ đệm hội thoại trên trình duyệt |

## 3. Ma trận nghiệm thu theo đề bài

Các tên dưới đây là phần sau tiền tố `test_` trong mã kiểm thử. Một ca có thể bao phủ nhiều điều kiện.

| ID | Tình huống và tiêu chí | Ca đối chiếu | Kết quả |
|---|---|---|---|
| 01 | Bổ sung đủ số đã thiếu, chỉ chuyển COMPLETED khi đủ các yêu cầu | all_and_partial, cash_previous_ytd_same_scope | Đạt |
| 02 | Bổ sung một phần, giữ đúng danh sách còn thiếu | all_and_partial | Đạt |
| 03 | Dán bốn dòng không có câu hỏi, giữ kết quả gốc và chỉ hỏi kỳ dòng tiền | fpt_paste_unclear_cash_then_ytd | Đạt |
| 04 | Sửa số người dùng, vô hiệu hóa kết quả cũ và tính lại | correction_recalculates, ambiguous_conflict_blocks_ratio_until_explicit_update | Đạt |
| 05 | Sửa ngày, mở lại yêu cầu cũ. Đổi phạm vi thì dừng ghép và yêu cầu xác minh lại | period_correction_keeps_original_requirement_open, boundary | Đạt theo phạm vi này |
| 06 | Tham chiếu ngắn và hỏi trang của một chỉ tiêu | short_reference, single_unit_followup_page | Đạt |
| 07 | Mã 280, trang sai rồi trang đúng, kiểm tra nguồn mới. Mã 20 riêng lẻ phải hỏi lại | page_code_match_and_wrong_page, ambiguous_or_invalid | Đạt |
| 08 | Số khác PDF, trích dẫn giả và OCR sai. Loại kết quả phụ thuộc | conflict_correction_and_fake_citations, verify_against_page_with_ocr_error | Đạt |
| 09 | Trộn thời điểm và khoảng lũy kế. Không trừ hai số lũy kế khác năm | mixed_period_tsv, months_not_deducted_across_years | Đạt |
| 10 | Đổi sang VNM, HPG, DGC. Chạy dữ liệu VNM với tỷ lệ 15% | boundary, other_company_same_inputs, unrelated_company_boundary | Đạt trên dữ liệu mô phỏng |
| 11 | Bắt đầu nhiệm vụ mới, quay lại nhiệm vụ cũ và hủy | two_tasks_return_and_cancel | Đạt |
| 12 | Hai phiên song song. Hai lượt ghi cùng revision trong một phiên chỉ có một lượt thành công | parallel_sessions_and_two_writers | Đạt |
| 13 | Mở lại phiên từ server, giữ dữ kiện sau nhiều lượt và sửa tỷ lệ | unchanged_after_long_interruption, fpt_continuation_after_reload | Đạt |
| 14 | Nhập chỉ tiêu nằm ngoài yêu cầu, giữ danh sách đang chờ | deliberately_unrelated_data | Đạt |
| 15 | Đổi bảng thành tóm tắt, giữ nguồn và không truy vấn lại | history_retry_and_revise, summary_reuses_sources_without_table | Đạt |
| 16 | Một kỳ mơ hồ hoặc ngày sai vẫn nhận dòng hợp lệ | fpt_paste_unclear_cash_then_ytd, conflicting_partial_period_and_valid_other_line | Đạt |

Ca bổ sung còn kiểm tra dòng âm có ngoặc, số thập phân Việt Nam, quy đổi triệu và tỷ, mẫu số bằng 0, hai cột đảo thứ tự độc lập, định dạng TSV/Markdown, dữ liệu bị thiếu, replay cùng mã yêu cầu, đổi PDF, dừng trước commit, đề xuất LLM chứa trường không hợp lệ và chặn bảng dữ kiện đi sang Web.

## 4. Đo trước và sau trên chỉ mục FPT

Sử dụng cùng luồng SSE theo phiên qua TestClient và cùng 4 tin nhắn trong script. Chế độ Demo, SG-STR bật, Web tắt, chỉ mục và cache OCR có sẵn, SQLite riêng. Mỗi giai đoạn gồm một phiên khởi động bỏ qua và 20 phiên đo. Thời gian tổng tính tại client thử nghiệm đến khi nhận xong phản hồi. Thời gian đầu tính tới sự kiện nội dung đầu tiên ở server. P95 là mẫu thứ 19 khi sắp xếp 20 quan sát. Đơn vị ms.

| Lượt | Tổng trước, median / p95 | Tổng sau, median / p95 | Nội dung đầu trước, median / p95 | Nội dung đầu sau, median / p95 | Số lần gọi BM25 trước → sau |
|---|---:|---:|---:|---:|---:|
| Đánh giá ban đầu | 346,00 / 406,10 | 240,07 / 255,78 | 336,65 / 394,40 | 231,75 / 247,00 | 9 → 9 |
| Bổ sung bảng | 190,51 / 222,43 | 137,25 / 150,70 | 179,80 / 208,70 | 128,50 / 142,70 | 0 → 0 |
| Làm rõ hai kỳ | 217,15 / 255,54 | 131,88 / 141,46 | 204,15 / 240,80 | 122,95 / 130,60 | 1 → 0 |
| Trình bày lại | 223,48 / 245,59 | 9,72 / 11,10 | 211,90 / 234,30 | 0,80 / 0,90 | 1 → 0 |

Trước sửa, lượt dán bảng có 0 lần gọi BM25 do yêu cầu bị chặn sớm. Sau sửa, hệ thống đọc chỉ mục theo trang, ghép 6 số dư và giữ riêng 2 số dòng tiền. Đọc chỉ mục và đối chiếu trang vẫn tốn thời gian. Chênh lệch ở lượt đầu có thể chịu ảnh hưởng bởi cache và tải máy. Phép đo chưa cô lập chi phí riêng của bước lưu nhiệm vụ. Không bao gồm thời gian upload, chạy lại OCR, phản hồi LLM hay độ trễ mạng Internet.

Trong mỗi phiên mới, script kiểm tra 4/8 unit gốc đã xác minh, 3 unit do người dùng bổ sung, còn 1 mục chưa giải quyết. Kiểm tra cả tỷ lệ 41,54%, 50,37%, 19,84%, mức thay đổi -84,21% chỉ sau khi xác nhận kỳ, kết quả ban đầu được giữ và không có truy hồi BM25 ở lượt tiếp nối. Các số 9 tháng không trả lời được yêu cầu riêng quý III.

## 5. Tái lập từ PowerShell tại gốc repo

```powershell
python -m pytest -q tests/chatbot/test_continuation.py
python -m pytest -q tests/integration/test_chatbot_backend.py tests/integration/test_chatbot_pdf.py tests/integration/test_chatbot_acceptance.py tests/chatbot
npm.cmd run build --prefix apps/chatbot/frontend
Push-Location apps/chatbot/frontend
node --test tests/chat.test.mjs
Pop-Location
python -m pytest -q tests/integration/test_chatbot_browser.py -rs
python -X utf8 tests/chatbot/bench_continuation.py
```

Chrome cần Playwright Python và Chrome đã cài. Lượt này dùng Playwright cài tạm, PowerShell đặt `$env:PYTHONPATH = "$env:TEMP\chatbot_qa_deps"` trước khi chạy Chrome. Ca FPT thực cần có chỉ mục tài liệu bắt đầu bằng `doc_e32a` trong `storage/chatbot/documents`. Chrome giả lập danh sách PDF của người dùng và phản hồi Web. API phiên, giao diện và xử lý dữ kiện FPT dùng backend thật. Script benchmark đọc chỉ mục hiện có, ghi lịch sử vào thư mục tạm. Bản script cuối kiểm tra điều kiện sau sửa. Số đo trước sửa được ghi nhận trước khi thay đổi mã, chưa có snapshot riêng của phiên bản cũ.

## 6. Phạm vi chưa đo

Chưa chạy MongoDB thật, API Gemini/OpenAI thật, đánh giá ngữ nghĩa LLM tự do, OCR lại từng PDF hoặc tải đồng thời ở quy mô lớn. Các ca đa công ty dùng dữ liệu kiểm soát. PDF nghiệp vụ được chạy từ đầu đến cuối ở đây là FPT hợp nhất quý III/2026. Kết quả kiểm thử không dùng làm kết quả thực nghiệm SG-STR hoặc RQ2.
