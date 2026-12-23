# Kế hoạch cải tiến chatbot tài chính tích hợp SG-STR

Cập nhật ngày 22/12/2026. Đây là kế hoạch triển khai và nghiệm thu. Các ô chưa đánh dấu là việc còn mở, kể cả khi hệ thống đã hỗ trợ một phần.

**Kết quả triển khai ngày 22/12/2026.** [Báo cáo và các lần chạy](../tests/chatbot/runs/README.md). Cả 12 ca FPT đạt qua quy tắc backend. Số câu đủ nhóm nguồn tăng từ 34 lên 37 trong 41 câu có thể chấm. Bốn câu thiếu nhóm còn lại là Q005, Q026, Q052 và Q068. Mốc trước sửa ở phần 2 vẫn được giữ nguyên.

**Việc tiếp theo** là kiểm tra các unit chưa có quy tắc xác minh, các ca còn thiếu nhóm, điều kiện nguồn Web, giao diện thật và PDF ngoài tập phát triển. Ô đã đánh dấu áp dụng cho phạm vi chỉ tiêu, mẫu biểu và dạng câu đã kiểm thử. Xem các giới hạn cụ thể trong báo cáo.

Lỗi A01 nằm ở cách hiểu bằng chứng đã lấy được. Lỗi A04 xảy ra trước khi sinh câu trả lời vì thiếu dòng cần thiết trong các nguồn được chọn.

## 1. Phạm vi và tài liệu liên quan

- Thay đổi ứng dụng trong [apps/chatbot](../apps/chatbot/README.md), bổ sung kiểm thử trong [tests/chatbot](../tests/chatbot/) và [tests/integration](../tests/integration/). Chỉ tham khảo `UI_fullstack`.
- Giữ nguyên SG-STR, pipeline RQ1/RQ2, Gold, corpus và kết quả thực nghiệm đã lưu. Ghi kết quả cải tiến chatbot vào thư mục riêng theo lần chạy.
- Chỉ dùng Gold để chấm sau khi truy xuất. Khi người dùng đặt câu hỏi, hệ thống phải tự xác định các yêu cầu bằng chứng từ câu hỏi, lịch sử và tài liệu được chọn.
- Tham khảo [kiến trúc](ARCHITECTURE.md), [cách demo](DEMO.md), [thực nghiệm](EXPERIMENTS.md), [kiểm thử chức năng](CHATBOT_TESTS.md) và [đánh giá câu hỏi](../tests/chatbot/README.md).

## 2. Mốc trước cải tiến

| Phạm vi | Kết quả đã ghi nhận | Cách diễn giải |
|---|---|---|
| Kiểm thử chức năng | 41 ca backend và 5 ca giao tiếp frontend đạt | Hai ca Chrome và bốn ca nghiệm thu dịch vụ thật chưa chạy trong đợt này |
| 12 câu FPT | 10/12 đúng nội dung, 8/12 đạt cả định dạng trích dẫn | 5 câu dùng Ollama `qwen3:4b-q4_K_M` ở temperature 0, 7 câu dùng quy tắc backend. Web tắt |
| 81 câu RQ2 trên 8 báo cáo | 34 câu đủ nhóm, 7 câu thiếu, 40 câu chưa đủ nhóm tham chiếu để chấm trọn câu | Chỉ đo nguồn chatbot đã chọn với Soft và SG-STR bật. Chưa sinh 81 câu trả lời |
| 155 unit | 65/82 unit có nhóm tham chiếu được bao phủ, 17 thiếu, 73 chưa chấm | Dùng `human_support_sets` trong `unit_support_draft.jsonl`. Chưa tính đề xuất Gold mở rộng và khôi phục kỳ bổ sung |
| Định vị trang | 16/16 vị trí doanh thu thuần và lợi nhuận sau thuế trên 8 PDF | Quy tắc được xây dựng trên chính tập này. Cần kiểm tra PDF mới |

Các ca A06–A12 đã có 7 kiểm thử tự động, nằm trong bộ 12 câu. Không cộng chúng thành 7 câu mới. Giữ kết quả chấm tay vì trường `check` tự động chưa phát hiện được mọi kết luận mâu thuẫn.

### Các lỗi cần tái hiện trước khi sửa

| Ca | Quan sát | Kết quả cần đạt |
|---|---|---|
| A01 | Qwen nêu đúng số tồn kho rồi phủ nhận vì nhầm dòng tổng với dòng chi tiết | FPT hợp nhất 31/03/2026, trang PDF 3, mã 140 bằng 1.094.571.460.159 VND. Không kết luận mâu thuẫn giữa 140 và 141 |
| A02 | Đúng số tiền và tương đương tiền, viết `[số 1]` | Giữ 7.993.577.611.642 VND và dẫn nguồn dạng `[n]` đúng dòng |
| A04 | Có mã 142 nhưng thiếu 141 trong năm nguồn cuối | Lấy đủ mã 141 bằng 1.163.844.658.543 VND và mã 142 bằng (69.273.198.384) VND trên trang PDF 3 |
| A05 | Đúng hai giá trị nhưng viết `[số 2]` | Giữ đúng 759.410.254 VND ngày 30/06/2026 và 546.094.254 VND ngày 31/12/2025, dẫn đúng nguồn trang PDF 4 |
| Q005, Q017, Q026, Q047, Q074, Q079, Q089 | Thiếu ít nhất một nhóm bằng chứng theo phép chấm hiện tại | Ghi rõ unit thiếu, chunk cần tìm, hạng và bước loại bỏ. Kiểm tra khả năng thiếu nhãn trước khi kết luận lỗi truy xuất |

## 3. Luồng xử lý mục tiêu

```mermaid
flowchart TD
    A[Câu hỏi và ngữ cảnh] --> B[Chuẩn hóa câu hỏi và tách unit]
    B --> C{Nguồn cần dùng cho từng unit}
    C --> D[Chọn PDF phù hợp]
    D --> E[BM25 Top 100 và xếp hạng với provenance SG-STR]
    E --> F[Kiểm tra Top 5 đến Top 30]
    F --> G{Đủ bằng chứng?}
    G -->|Có| H[Số liệu đã xác minh]
    G -->|Thiếu| I[Tìm riêng theo unit và mở rộng bảng]
    I --> J{Xác minh lại}
    J -->|Đủ| H
    J -->|Thiếu| K[Gợi ý trang hoặc nêu phần còn thiếu]
    C --> L[Web và kiểm tra nguồn ngoài]
    C --> M[Kiến thức chuyên môn]
    H --> N[Tính toán khi cần]
    N --> O[Soạn câu trả lời theo từng unit]
    K --> O
    L --> O
    M --> O
    O --> P[Kiểm tra số liệu, kết luận và trích dẫn]
    P --> Q[Hiển thị theo từng đoạn đã kiểm tra]
```

Backend chịu trách nhiệm kiểm tra kỳ, mã, giá trị, dấu, đơn vị, nguồn và phép tính. LLM hỗ trợ diễn giải câu hỏi, nhận diện yêu cầu ngữ nghĩa và viết câu trả lời. Khi không có model khả dụng, cần giữ đường xử lý theo quy tắc cho các trường hợp đã hỗ trợ.

## 4. Mười hai nhóm điều chỉnh

### 01. Hiểu câu hỏi · Rất cao

- [ ] Kết hợp bộ trích xuất provenance hiện tại với kết quả JSON do LLM đề xuất. Kiểm tra kiểu dữ liệu, trường hợp thiếu và xung đột trước khi truy xuất.
- [x] Nhận diện ý định, doanh nghiệp, phạm vi, loại báo cáo, kỳ báo cáo, kỳ cần lấy số, phép toán và nhu cầu Web. Giữ `null` khi chưa xác định được.
- [x] Chuẩn hóa từ đồng nghĩa và cách viết kỳ như “lãi sau thuế”, “LNST”, “quý III/2026”, “Q3-2026”. Hỏi lại khi cách hiểu làm thay đổi đáng kể kết quả.

**Nghiệm thu.** Các cách diễn đạt tương đương sinh cùng ràng buộc. Câu “FPT còn bao nhiêu tiền?” không được ngầm đồng nhất mã 111 với mã 110.

### 02. Tách yêu cầu bằng chứng thành unit · Rất cao

- [ ] Mở rộng ngoài ba chỉ tiêu hiện có. Hỗ trợ SINGLE_FACT, COMPARISON, DERIVED, ENUMERATION, SYNTHESIS và NARRATIVE.
- [x] Mỗi unit lưu chỉ tiêu, mã dòng nếu biết, công ty, phạm vi, loại báo cáo, kỳ, đơn vị, nguồn cần dùng và mức bắt buộc. Tách phép toán khỏi các dữ kiện đầu vào.
- [ ] Với câu tổng quan, chia nhóm kết quả kinh doanh, tài sản, cơ cấu vốn, dòng tiền và so sánh. Nêu rõ giới hạn khi chỉ đủ một số nhóm.

**Nghiệm thu.** Câu hỏi tăng trưởng doanh thu thuần và lợi nhuận sau thuế quý III/2026 so với cùng kỳ sinh bốn unit cho hai chỉ tiêu và hai quý. Khi thiếu một unit, vẫn trả lời phần có đủ toán hạng.

### 03. Chọn tài liệu · Rất cao

- [x] Dùng chung bộ chọn tài liệu cho câu trực tiếp, tổng quan, so sánh và câu hỏi tiếp nối. Hỗ trợ nhiều PDF nếu các unit cần nhiều báo cáo.
- [x] Tại bước nhập PDF, lưu nguồn của từng trường metadata. Ưu tiên thông tin được xác minh từ bìa, tiêu đề báo cáo và bảng. Tên tệp chỉ là gợi ý dự phòng, không đủ để xác nhận kỳ của một cột số liệu.
- [x] Phân biệt kỳ phát hành và kỳ bằng chứng. Cho phép dùng cột so sánh của báo cáo mới khi câu hỏi không bắt buộc một báo cáo cụ thể.
- [x] Khi có nhiều tài liệu có thể làm thay đổi đáp án, nêu lựa chọn cần làm rõ thay vì tự trộn số.

**Nghiệm thu.** Giữ đúng A09–A11. Thêm ca chọn đồng thời công ty mẹ và hợp nhất, đổi tên PDF, metadata trống và tìm số cùng kỳ trong báo cáo năm sau.

### 04. Truy xuất theo unit và cấu trúc bảng · Rất cao

- [x] Giữ danh sách BM25 Top 100 và thứ hạng ban đầu của câu hỏi gốc. Ghi lại vị trí nguồn trước khi chọn các đoạn cuối.
- [x] Với unit còn thiếu, tìm bổ sung theo tên chuẩn, từ đồng nghĩa, mã dòng và loại bảng. Gộp trùng theo tài liệu và chunk.
- [ ] Từ dòng đã tìm thấy, kiểm tra dòng cha, dòng con, tiêu đề cột, đơn vị, trang liền kề và dấu hiệu bảng tiếp trang. Xác nhận cùng bảng trước khi ghép.
- [x] Ghi rõ nguồn đến từ câu hỏi gốc, truy vấn bổ sung hay mở rộng bảng. Không gán hạng BM25 giả cho nguồn ngoài danh sách.

**Nghiệm thu.** A04 lấy đủ mã 141 và 142. Kiểm tra riêng hai báo cáo VNM quý II/2025 và quý II/2026 có dòng 10 và 60 ở hai trang khác nhau.

### 05. Điều kiện dừng Adaptive Top-K · Rất cao

- [x] Xét các mốc 5, 10, 15, 20, 25, 30 trên cùng bảng xếp hạng Soft. Giữ khả năng chạy Top-K cố định để đối chứng.
- [ ] Chỉ dừng sớm khi mọi unit bắt buộc có nhóm hỗ trợ hợp lệ. Kiểm tra xung đột trong cửa sổ còn lại. Độ phủ kỳ riêng lẻ không đủ để kết luận.
- [x] Sau Top 30, giới hạn số lượt bổ sung, ghi lý do dừng và chỉ dẫn trang nếu chưa đủ căn cứ.
- [ ] Chọn tập nguồn gọn theo ngân sách token. Không loại một phần của nhóm cần ghép chỉ để đạt giới hạn số chunk.

**Nghiệm thu.** Kiểm tra nguồn đủ ở Top 5, nguồn thứ hai hạng 8, xung đột hạng 30, danh sách dưới 5 đoạn và câu cần hơn 5 nguồn. So sánh độ phủ, thời gian và token với Top 5 và Top 30 cố định.

### 06. Quan hệ chỉ tiêu và tính toán · Rất cao

- [ ] Xây dựng từ điển chỉ tiêu theo loại báo cáo và mẫu biểu. Lưu tên, bí danh, mã dòng, vai trò tổng hoặc chi tiết, kỳ thời điểm hoặc khoảng thời gian, đơn vị và điều kiện áp dụng công thức.
- [x] Kiểm tra trước các quan hệ 110 = 111 + 112, 140 = 141 + 142, 10 = 01 − 02, 20 = 10 − 11, 50 = 30 + 40 và 60 = 50 − 51 − 52. Chỉ áp dụng khi khớp biểu mẫu, quy ước dấu và dòng thực tế.
- [x] Dùng Python `Decimal`, bảo toàn số âm trong ngoặc, quy đổi đơn vị trước khi tính, xử lý mẫu số bằng 0 và lưu các toán hạng kèm nguồn.
- [x] Tôn trọng điều kiện suy luận của Gold như `UD-SUM-01`. Không tự thêm chữ số OCR bị mất, ghép khác kỳ hoặc thay 142 bằng 149.

**Nghiệm thu.** A01 xác nhận mã 140 bằng 141 cộng khoản dự phòng có dấu âm. Kiểm thử cả trường hợp thiếu toán hạng, không khớp đơn vị, mã khác biểu mẫu và dòng tổng không khớp phép tính.

### 07. Xác minh và ghép bằng chứng · Rất cao

- [x] Đánh giá từng cặp unit–chunk với FULL, PARTIAL, NONE. Tách cờ xung đột và trạng thái chỉ định vị trang khỏi nhãn Gold. Áp dụng cho tập ứng viên của các unit có cấu trúc. Các nhãn trong `unit_support` là đánh giá lúc chạy, không ghi vào Gold.
- [x] Với PARTIAL, lưu `provided_information`, `missing_information`, `potential_joint_with`, `partial_reason`. Mỗi nhóm ghép phải lưu căn cứ liên kết.
- [ ] Xác minh công ty, phạm vi, loại báo cáo nếu bắt buộc, chỉ tiêu, mã dòng, kỳ giá trị, đơn vị, dấu, chất lượng OCR và mâu thuẫn.
- [x] Phân biệt tìm thấy đúng dòng nhưng thiếu kỳ với dự đoán vị trí theo các dòng lân cận. Cả hai đều không được tính như số liệu đã xác nhận.

**Nghiệm thu.** Ghép tiêu đề quý, dòng giá trị và đơn vị khi xác minh được cùng bảng, cột và phạm vi. Từ chối ghép khác bảng, khác kỳ hoặc dùng tổng doanh thu thay cho doanh thu dịch vụ chỉ vì trùng số.

### 08. Sinh câu trả lời · Rất cao

- [ ] Chuẩn hóa dữ liệu cho bộ dựng câu trả lời và LLM. Mỗi unit có trạng thái, giá trị đã xác minh, kỳ, đơn vị, nguồn, lý do thiếu và trang gợi ý nếu có.
- [x] Trả lời từng phần. Nêu đúng phần còn thiếu và không phủ nhận unit đã đủ. Phân biệt số công bố, số tính toán và nhận định.
- [x] Chuẩn hóa trích dẫn PDF thành `[n]`, Web thành `[Wn]`. Kiểm tra ID hợp lệ trước khi chuẩn hóa ký hiệu như `[số 2]`.
- [ ] Thử temperature thấp cho tác vụ số liệu khi model hỗ trợ. Ghi lại cấu hình và giữ cố định khi so sánh.

**Nghiệm thu.** A02 và A05 đúng cả số và định dạng. Trường hợp chỉ xác nhận được lợi nhuận vẫn trả lợi nhuận và hướng dẫn tra cứu doanh thu. Không hiển thị điểm xếp hạng nội bộ trong nội dung trả lời.

### 09. Kiểm chứng đầu ra và streaming · Rất cao

- [ ] Đối chiếu từng phát biểu với unit đã xác minh. Kiểm tra số, dấu, kỳ, hệ số, phép tính, nguồn, độ đầy đủ và kết luận phủ nhận dữ kiện trước đó.
- [x] Với số liệu trực tiếp, ưu tiên dựng câu từ dữ liệu đã xác minh. Với diễn giải của LLM, thử kiểm tra theo câu hoặc đoạn trước khi phát qua SSE.
- [x] Khi kiểm chứng thất bại, giới hạn số lần sinh lại và dùng câu trả lời an toàn theo unit. Không phát số chưa xác minh rồi mới sửa ở cuối.

**Nghiệm thu.** Chủ động đưa vào câu trả lời sai dấu, sai kỳ, trích dẫn không tồn tại, nhầm tỷ với triệu và câu tự mâu thuẫn. Đo độ trễ tới đoạn đầu, kiểm tra nút Dừng và tính nhất quán sau khi tải lại.

### 10. Hội thoại nhiều lượt · Cao

- [x] Lưu công ty, kỳ, phạm vi, chỉ tiêu, tài liệu đang chọn và các unit vừa xác minh theo từng hội thoại.
- [x] Viết lại câu tiếp nối thành truy vấn độc lập trước khi truy xuất. Làm mới ràng buộc khi người dùng đổi tài liệu, doanh nghiệp hoặc thời gian.
- [x] Giới hạn ngữ cảnh cần gửi. Không dùng câu trả lời cũ của LLM làm nguồn số liệu mới.

**Nghiệm thu.** Sau câu hỏi doanh thu FPT quý III/2026, “Còn quý trước?” chuyển sang quý II/2026. “Còn HPG?” đổi doanh nghiệp. “Số này ở trang nào?” trỏ đúng nguồn. Không kế thừa thông tin giữa hai phiên.

### 11. Phối hợp Web và PDF · Cao

- [ ] Giữ ba chế độ Tắt, Tự động và Bật. Cải thiện việc chọn nguồn theo từng unit thay vì chỉ dò từ khóa của toàn câu.
- [ ] Kiểm tra độ tin cậy, thời gian, ngành, định nghĩa, phạm vi và nội dung hỗ trợ của nguồn Web. Ưu tiên công bố gốc và cơ quan quản lý.
- [x] Giữ nguồn Web, PDF và kết quả tính toán tách biệt. Không đưa chunk hay lịch sử vào lượt tìm kiếm Web. Không dùng Web thay số còn thiếu khi người dùng yêu cầu căn cứ từ PDF.
- [x] Khi Web lỗi hoặc thiếu trích dẫn, giữ nguyên phần PDF đã xác minh. Không tự chuyển Ollama hoặc Demo sang dịch vụ đám mây.

**Nghiệm thu.** Với câu so sánh biên lợi nhuận FPT và trung bình ngành, lấy dữ liệu FPT từ PDF, tính bằng Python, kiểm tra nguồn ngành từ Web. Nếu không có số liệu ngành tương thích, không kết luận cao hơn hay thấp hơn.

### 12. Đánh giá và nhật ký · Trung bình

- [x] Ghi trong Log các ràng buộc đã xác định, unit, PDF được chọn, mốc K, nguồn bổ sung, kết quả xác minh, phép tính, model và thời gian. Không lưu API key hoặc suy luận nội bộ.
- [ ] Báo cáo riêng độ chính xác số liệu, kỳ, chỉ tiêu, đơn vị, trích dẫn, độ đầy đủ câu trả lời, mức bám nguồn, khả năng từ chối và vị trí trang.
- [ ] Đo độ phủ unit, số câu đủ nhóm, thời gian tới nội dung đầu tiên, tổng độ trễ, token và chi phí. Tách trường hợp chưa chấm khỏi mẫu số, ghi số lượng và lý do.
- [x] Mở rộng tập kiểm tra đến khoảng 165 câu sau khi loại trùng. Phân nhóm chính dự kiến gồm 25 tra cứu, 20 so sánh, 20 tính toán, 15 tổng hợp, 10 liệt kê, 10 giải thích, 15 thiếu căn cứ, 15 sai tài liệu hoặc kỳ, 15 tiếp nối, 10 kiến thức và 10 kết hợp Web.

**Nghiệm thu.** Mỗi lần chạy có cấu hình, phiên bản dữ liệu, kết quả từng câu, nguồn, lý do lỗi và bản tổng hợp. Phân biệt lỗi chọn nguồn, xác minh, tính toán và sinh câu.

## 5. Thứ tự triển khai và nghiệm thu

| Giai đoạn | Việc cần làm | Điều kiện hoàn tất |
|---|---|---|
| 1. Sửa lỗi đã xác nhận | Phần cần thiết của 04, 06, 07, 08, 09. Bắt đầu từ quan hệ 140–142 và mở rộng dòng trong bảng | A01, A02, A04, A05 đạt, không làm hỏng các ca đã đạt. Có phân tích cho 7 câu RQ2 thiếu nhóm |
| 2. Tổng quát hóa unit | Hoàn thiện 01–07, bổ sung truy xuất và xác minh theo từng dạng câu hỏi | Có ca đạt và ca thiếu bằng chứng cho cả sáu dạng. So sánh cùng tập nguồn và tiêu chí trước/sau |
| 3. Hội thoại và trải nghiệm | Hoàn thiện 08–11, hiển thị nhật ký của 12 | Kiểm tra nhiều lượt, lỗi Web, streaming, Dừng, tải lại và hai kích thước màn hình |
| 4. Đánh giá | Hoàn thiện 12 và các ca LIVE trong bộ kiểm thử chức năng | Báo cáo trước/sau, PDF ngoài tập phát triển, so sánh model, SG-STR bật/tắt và Top-K. Ghi rõ phần chưa chạy |

### Theo dõi tiến độ

- [x] Giai đoạn 1 hoàn tất. Xem [báo cáo đối chứng](../tests/chatbot/runs/README.md).
- [ ] Giai đoạn 2 hoàn tất.
- [ ] Giai đoạn 3 hoàn tất.
- [ ] Giai đoạn 4 hoàn tất.

## 6. Điểm bắt đầu trong mã nguồn

| Tệp | Trách nhiệm cần kiểm tra |
|---|---|
| [documents/search.py](../apps/chatbot/backend/app/documents/search.py) | `_requested_metrics`, `_report_info`, `_select_sources`, `_metric_sources`, `_income_pages`, `_complete_units`, `grounded_prompt` |
| [documents/chunking.py](../apps/chatbot/backend/app/documents/chunking.py) | Metadata, cấu trúc bảng và liên kết với đầu ra OCR |
| [chat_service.py](../apps/chatbot/backend/app/chat_service.py) | Chọn luồng, trả lời theo unit, phối hợp Web và phát sự kiện |
| [schemas.py](../apps/chatbot/backend/app/schemas.py), [chat_router.py](../apps/chatbot/backend/app/chat_router.py) | Hợp đồng API, lịch sử và lưu nguồn |
| [providers.py](../apps/chatbot/backend/app/providers.py), [web_search.py](../apps/chatbot/backend/app/web_search.py) | Cấu hình sinh nội dung, Web và xử lý lỗi |
| [App.jsx](../apps/chatbot/frontend/src/App.jsx), [Message.jsx](../apps/chatbot/frontend/src/components/Message.jsx) | Dòng sự kiện, nhật ký, nguồn và nội dung hiển thị |

## 7. Chạy lại và bảo toàn mốc kiểm thử

Chạy tại thư mục gốc bằng PowerShell. Xem [hướng dẫn tái lập](../tests/chatbot/runs/README.md) để chọn corpus và cấu hình đối chứng. Script hiện tạo thư mục đầu ra mới và từ chối ghi đè thư mục có sẵn.

```powershell
python -m pytest -q tests/integration/test_chatbot_backend.py tests/integration/test_chatbot_pdf.py tests/integration/test_chatbot_acceptance.py tests/chatbot
npm.cmd run build --prefix apps/chatbot/frontend
Push-Location apps/chatbot/frontend
node --test tests/chat.test.mjs
Pop-Location
```

## 8. Rủi ro còn mở ngoài chất lượng câu trả lời

- [x] Kiểm tra lại loại bỏ đầu trang và chân trang trên tài liệu dài có nhiều dòng lặp. Ca 151 trang có nội dung riêng ở thân trang tạo 151 đoạn. Ca chỉ có dòng lặp vẫn bị loại hết nội dung.
- [x] Đo thời gian xử lý PDF bất thường có vùng trắng dài trước EOF. Tách kết quả này khỏi ca PDF hợp lệ đúng giới hạn 50 MiB.
- [x] Kiểm tra cache OCR trên bản scan chưa có cache rồi chạy lại với cache. Phân biệt việc tái sử dụng OCR với bỏ qua tệp tải trùng.
- [ ] Chạy hai ca Chrome và kiểm tra Gemini, OpenAI thật khi môi trường và hạn mức cho phép. Ghi riêng kết quả API mô phỏng và API thật.
