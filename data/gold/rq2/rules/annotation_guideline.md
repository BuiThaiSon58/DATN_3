# Hướng dẫn gán nhãn bằng chứng RQ2



Người gán nhãn trả lời ba câu riêng cho từng yêu cầu bằng chứng (unit).

1. Đoạn trích (chunk) tự chứng minh được gì? Ghi nhãn cặp và loại đóng góp.
2. Tập đoạn nào đủ để xác lập unit? Ghi từng nhóm tối thiểu cùng cách kiểm chứng.
3. Nếu chỉ thiếu ánh xạ kỳ, nguồn có cho phép khôi phục duy nhất không? Ghi riêng quyết định ở lớp nguồn.


## Quy trình cho một unit

1. Đọc câu hỏi và mô tả unit đã khóa. Ghi chỉ tiêu, vai trò, nguồn bắt buộc, phạm vi, ngày hoặc khoảng, đơn vị, dấu và độ chính xác. Với văn bản, ghi chủ thể, hành động, điều kiện, ngoại lệ và phủ định.
2. Ẩn phương pháp, điểm, hạng và kết quả đánh giá. Đọc trọn từng đoạn cùng ngữ cảnh cố định. Ghi điều có sẵn và điều thiếu trước khi mở PDF.
3. Đối chiếu nguồn khi cần, kiểm tra kỳ, cấu trúc và OCR. Nếu chưa quyết định được vai trò, ghi `NEEDS_REVIEW` và câu hỏi cần giải quyết.
4. Nếu đoạn tự đủ trực tiếp, gán `FULL`. Nếu còn thiếu, kiểm từng P1–P7. Có đóng góp hợp lệ thì gán `PARTIAL`. Khi đã loại được mọi đóng góp, gán `NONE`.
5. Rà lại mọi phương án ghép hoặc suy ra, kể cả khi đã có đoạn đủ. Bỏ thử từng thành viên. Ghi lý do chấp nhận, loại hoặc để chờ.
6. So chéo các trường hợp tương đương trong C và X. Người duyệt phân xử, xác nhận từng thay đổi, kiểm tra phiên bản rồi mới khóa dữ liệu.


## AP01 — Phạm vi và khóa định danh

| Mã | Quy tắc |
|---|---|
| AP01.01 | Đơn vị annotation là từng cặp Query–Evidence Unit–Chunk. |
| AP01.02 | Một query có thể chứa nhiều Evidence Unit. |
| AP01.03 | Một chunk có thể có nhãn khác nhau đối với các Evidence Unit khác nhau. |
| AP01.04 | Chỉ sử dụng các chunk thuộc tập ứng viên đã khóa của đúng query và unit để xây dựng support set chính thức. |
| AP01.05 | Không tự động mở rộng phạm vi sang toàn bộ corpus. |
| AP01.06 | Không thay đổi câu hỏi, Evidence Unit hoặc nội dung chunk trong quá trình annotation. |
| AP01.07 | Phân biệt phạm vi annotation với phạm vi Top-k được sử dụng khi đánh giá retrieval. |
| AP01.08 | Chunk chưa được annotation không được mặc định là NONE. |

[Yêu cầu đã khóa](../query_requirements.jsonl) gồm 81 câu, 155 unit. [Sáu câu loại](../rq2_exclusions.jsonl) vẫn thuộc 87 câu RQ1. [Manifest phát hành](../manifest.json) ghi phạm vi phát hành đã khóa.

| Nguồn | Phạm vi kiểm tra |
|---|---|
| [C gốc](../pair_labels.jsonl) | 155 × 30 = 4.650 cặp. Kiểm tra ID với [tập Top 30](../../../output/rq1/shared/v2/query_candidates_v2.jsonl). |
| [X bổ sung](../pair_labels.jsonl) | 1.832 cặp, tương ứng 928 cặp câu–đoạn. Đây là phần bổ sung lấy từ hợp kết quả đã thu thập trên đầu vào BM25 Top 100. |
| C ∪ X | 6.482 khóa duy nhất theo `(query_id, unit_id, chunk_id)`. Dùng danh sách đúng unit. Không suy từ mã X của câu khác. |

Đối chiếu văn bản với [corpus](../../../chunks/chunks.jsonl). Lưu tập ID đầu vào trước khi gán. Phần còn lại của Top 100 nằm ngoài phạm vi lần này. Đoạn ngoài tập có thể được ghi nhận là thiếu trong tập, không được đưa vào nhóm.

## AP02 — Nhãn hỗ trợ trực tiếp

| Mã | Quy tắc |
|---|---|
| AP02.01 | FULL phải tự đáp ứng đầy đủ Evidence Unit. |
| AP02.02 | PARTIAL phải có đóng góp bằng chứng cụ thể. |
| AP02.03 | Cùng chủ đề không đồng nghĩa với PARTIAL. |
| AP02.04 | Cùng công ty, cùng PDF hoặc cùng kỳ không đủ để xác lập mức hỗ trợ. |
| AP02.05 | Không bắt buộc PARTIAL phải chứa giá trị được hỏi. |
| AP02.06 | Không bắt buộc PARTIAL phải thuộc một support set hoàn chỉnh. |
| AP02.07 | Không sử dụng số lượng chunk FULL hiện có để quyết định nhãn của chunk khác. |
| AP02.08 | Trường hợp chưa đủ căn cứ phân xử phải được đưa vào trạng thái NEEDS_REVIEW, không tự động gán NONE. |

| Trường hợp | Cách ghi |
|---|---|
| Một đoạn đã đủ bằng thông tin trực tiếp | `FULL / DIRECT_SUPPORT`. Tự đủ kể cả khi bỏ toàn bộ đoạn khác. |
| Có đóng góp xác định nhưng chưa đủ trực tiếp | `PARTIAL / PARTIAL_SUPPORT`. Ghi mã P và phần còn thiếu. |
| Đủ căn cứ kết luận không có đóng góp | `NONE / NONE`. Nêu sai ở vai trò nào hoặc vì sao thông tin không giúp xác lập unit. |
| Chưa gán hoặc đang phân xử | Nhãn quyết định để `null`. Tách `UNJUDGED` và `NEEDS_REVIEW`. Giữ nguyên đề xuất cũ nếu có. |

**Độ đủ trực tiếp.** FULL mô tả độ đủ trực tiếp của biểu diễn. Kết luận sau phép tính thuộc nhóm `DERIVED_SUPPORT`, kể cả nhóm chỉ có một đoạn. Cách tách này giữ được tiền lệ Q026/C27. Không hạ nhãn của một giá trị đúng vì một giá trị khác trong cùng đoạn bị lỗi nếu hai cột vẫn phân biệt được.

## AP03 — Bảy loại đóng góp PARTIAL

| Mã | Quy tắc |
|---|---|
| AP03.01 | Một cặp unit–chunk có thể thuộc nhiều loại P. |
| AP03.02 | P1–P7 là loại đóng góp, không phải bảy mức độ hỗ trợ. |
| AP03.03 | Có ít nhất một loại đóng góp hợp lệ và chưa tự đủ thì có thể gán PARTIAL. |
| AP03.04 | Không bắt buộc tìm được nhóm ghép hoàn chỉnh. |
| AP03.05 | Không tự động chuyển PARTIAL thành FULL khi có nhiều loại đóng góp. |
| AP03.06 | Mọi loại đóng góp phải có căn cứ được ghi trong annotation. |

| Mã lưu | Khi nào ghi | Giới hạn và ví dụ |
|---|---|---|
| P1 VALUE_SUPPORT | Giữ đúng chỉ tiêu, đủ chữ số và dấu của giá trị cần dùng, nhưng thiếu hoặc sai ngữ cảnh. | Q028/X08 còn hai nhóm năm lặp. Phải xác minh được ô đích. Mất số, sai số hay chỉ tình cờ bằng nhau không đạt P1. |
| P2 TEMPORAL_CONTEXT | Xác định kỳ, ngày, nhóm quý/lũy kế hoặc thứ tự cột cho một dòng hay thành phần có thể chỉ ra. | Q069/X13 định vị hai cột C17. Ngày phát hành đứng riêng không đạt. |
| P3 STRUCTURAL_CONTEXT | Giữ định danh đích, tiêu đề cha, đơn vị, phạm vi hoặc quan hệ cấu trúc cần thiết. | Ghi mã phụ `P3-ID`, `P3-HEADER`, `P3-UNIT`, `P3-SCOPE`, `P3-STATEMENT` hoặc `P3-RELATION`. Q083/X07 ghi 40 trong công thức 50, không có giá trị 40. |
| P4 INFERENCE_OPERAND | Có toán hạng chính xác, đúng vai trò và điều kiện riêng của toán hạng trong quy tắc đã duyệt, kể cả phạm vi ứng viên. | Ghi rule, phiên bản và biến. Có thể thiếu toán hạng khác. Đến khi đủ mọi điều kiện mới lập nhóm. Q001/C04 và C13 là ví dụ. |
| P5 COMPONENT_SUPPORT | Thành phần trực tiếp định danh được của chỉ tiêu tổng hợp. | Không truyền mặc định qua tổng con. Q026 mã 100, 200 trực tiếp thuộc 280. Mã 260 đi qua 200. Quan hệ nhiều cấp cần quy tắc riêng. |
| P6 TEXT_CONTINUATION | Một đoạn nối có thể xác định đúng vị trí và chủ thể của cùng mệnh đề. | Q084/U4 C13 nối X09. Kiểm tra phần văn bản giữa hai mảnh, kể cả ngoại lệ và phủ định. |
| P7 SEMANTIC_FRAGMENT | Một vế hữu ích, đúng chủ thể và phạm vi nhưng chưa đủ nghĩa. | Q082/U5 X02 nối căn cứ pháp lý. Q008/U3 X09 và C01 chỉ mô tả dịch vụ phần mềm, không đủ căn cứ cho điều kiện chung. |

**Kiểm tra biên.** P1 mô tả giá trị đích, P4 mô tả đầu vào hợp lệ của phép tính, P5 mô tả quan hệ thành phần. Chỉ ghi đồng thời P4 và P5 nếu chứng minh được cả hai. Với tổng 280, rà lại cùng cấp 220, 250, 260, 270 và 120, 140, 160 trên cả C và X. Khi không có quy tắc nhiều cấp, loại P5 gián tiếp rồi kiểm tiếp các mã khác. Không dùng nhãn P3 để giữ một con số vô danh.

## AP04 — Tính độc lập của bằng chứng

| Mã | Quy tắc |
|---|---|
| AP04.01 | Mỗi cặp Query–Unit–Chunk được đánh giá độc lập về đóng góp bằng chứng. |
| AP04.02 | Sự tồn tại của chunk FULL không làm mất mức hỗ trợ của chunk khác. |
| AP04.03 | Sự tồn tại của support set hoàn chỉnh không loại bỏ support set thay thế. |
| AP04.04 | Cho phép nhiều chunk FULL đối với cùng Evidence Unit. |
| AP04.05 | Cho phép nhiều nhóm PARTIAL khác nhau cùng đáp ứng một Evidence Unit. |
| AP04.06 | Tiêu đề thay thế được công nhận nếu có khả năng đóng góp hợp lệ. |
| AP04.07 | Không loại PARTIAL chỉ vì chưa có đủ chunk bổ sung. |
| AP04.08 | Không loại bằng chứng vì có thứ hạng thấp hơn bằng chứng khác. |
| AP04.09 | Tính dư thừa được xét trong từng support set, không dùng để tự động hạ nhãn của chunk. |

**Phép thử độc lập.** Che mọi đoạn FULL và nhóm đã chọn. Chỉ ra nội dung thực có của đoạn đang xét và một vai trò cụ thể đối với unit. Với tiêu đề, chỉ rõ dòng hoặc phần dòng mà tiêu đề có thể giải nghĩa. Đánh giá từng liên kết riêng. Sau đó mới xét việc bỏ thành viên trong từng nhóm.

- Nếu một dòng giá trị đã tự đủ, tiêu đề lặp lại không tạo nhóm tối thiểu với dòng đó. Vẫn phải tìm dòng khác cần tiêu đề hoặc đóng góp khác trong chính đoạn.
- Nếu thiếu đoạn bổ sung, một thành phần rõ như tên dòng và số bị cụt vẫn có thể là P3. Không tự tạo một dòng giả để công nhận tiêu đề chung.
- Ví dụ Q056/X05 chỉ giữ tiền mặt, tiền gửi và tiêu đề mục V.1. Xét yêu cầu tương đương tiền, các dòng này là khoản mục khác. Cần kiểm tra còn mảnh đích nào thiếu tiêu đề không. Sự tồn tại của C02 FULL tự nó không quyết định nhãn X05.

## AP05 — Kỳ số liệu và ánh xạ từng ô

| Mã | Quy tắc |
|---|---|
| AP05.01 | Phân biệt reporting period và evidence period. |
| AP05.02 | Phân biệt số dư tại một thời điểm và số liệu trong một khoảng thời gian. |
| AP05.03 | Phân biệt riêng quý và lũy kế. |
| AP05.04 | Phân biệt năm hiện tại và năm so sánh. |
| AP05.05 | Ngày phát hành báo cáo không được dùng thay kỳ số liệu. |
| AP05.06 | Kỳ báo cáo không tự động là kỳ của mọi giá trị trong báo cáo. |
| AP05.07 | Giá trị bằng nhau không chứng minh hai kỳ giống nhau. |
| AP05.08 | Phải xác minh ánh xạ giữa từng giá trị và kỳ tương ứng. |
| AP05.09 | Không công nhận FULL khi ánh xạ kỳ cần thiết còn mơ hồ. |
| AP05.10 | Không sử dụng kỳ do SG-STR dự đoán để tạo Gold. |
| AP05.11 | Không suy ra số liệu riêng quý từ lũy kế nếu thiếu toán hạng hoặc inference rule hợp lệ. |

Ghi theo từng ô gồm vị trí trong dãy, chuỗi gốc, tiêu đề con và cha, khoảng bắt đầu–kết thúc hoặc ngày chốt, kỳ hiện tại/so sánh và vai trò. Tránh gán một kỳ chung cho toàn dòng. Với số dư cuối kỳ trên bảng lưu chuyển tiền tệ, dùng ngày kết thúc của cột. Với dòng thu chi, dùng cả khoảng.

**Q029/U2.** X05 có bốn giá trị với nhãn năm lặp. Hai cặp quý I và lũy kế trùng nhau. C19 là bảng giải trình riêng theo triệu đồng. Đổi hai nhóm cột vẫn khớp sau làm tròn. Loại nhóm X05+C19 khi chưa có liên kết độc lập. X05 giữ P1. Ghi đề xuất xác minh cột đầu, `value_index=0`, quý I/2026, riêng theo AP10. So với Q009/C13+C16, hai cặp số quý và lũy kế khác nhau, có thể phân biệt sau khi kiểm tra cùng chỉ tiêu, thứ tự, phạm vi và hệ số.

## AP06 — Liên kết cấu trúc và tiêu đề xuyên trang

| Mã | Quy tắc |
|---|---|
| AP06.01 | Cho phép liên kết các chunk cùng trang. |
| AP06.02 | Cho phép liên kết các chunk khác trang. |
| AP06.03 | Tiêu đề có thể nằm trước hoặc sau dòng số liệu. |
| AP06.04 | Không áp dụng giới hạn khoảng cách trang một cách máy móc. |
| AP06.05 | Phải xác minh quan hệ cùng bảng hoặc bảng tiếp nối. |
| AP06.06 | Phải xác định được thứ tự cột tương ứng. |
| AP06.07 | Không được có xung đột về đơn vị hoặc phạm vi báo cáo. |
| AP06.08 | Không bắt buộc có giá trị trùng nhau nếu quan hệ cấu trúc đã đủ căn cứ. |
| AP06.09 | Không sử dụng giá trị trùng nhau làm căn cứ duy nhất khi ánh xạ không duy nhất. |
| AP06.10 | Cho phép nhiều tiêu đề thay thế cùng hỗ trợ một dòng số liệu. |
| AP06.11 | Không ghép các bảng chỉ vì cùng nằm trong một PDF. |
| AP06.12 | Quan hệ cần thiết để tạo support set phải xác lập được từ biểu diễn và metadata được phép sử dụng. |

**Ngữ cảnh được phép.** Dùng nguyên văn và các trường đã khóa của đoạn như `source_file`, `page`, `document_metadata`, `context.table_title`, `row_label`, `column_headers`, `values`, `unit`, `evidence_periods`. Ghi tên trường và giá trị thực đã dựa vào. Kiểm tra xung đột với văn bản trước khi dùng. Không chuyển tự động metadata của một dòng sang dòng khác. Khi chỉ có metadata rời, thiếu dấu nối bảng hay căn cứ cột, đưa vào phân xử.

**Phiếu liên kết.** Ghi ID hai mảnh, trang vật lý, tên/mẫu bảng, dấu tiếp nối, chủ thể, chuỗi cột trái sang phải, tiền tệ, hệ số và thông tin mà mỗi mảnh bù cho mảnh kia. Với số cột khác nhau, trình bày ánh xạ theo từng vị trí. Nếu còn hai ánh xạ cho kết luận khác nhau, dừng ở trạng thái chờ.

| Ca đối chiếu | Kết luận |
|---|---|
| Q016/X04 và Q019/X02 | C02 của Q016 đã tự đủ. Q019/C07 và C11 là hai singleton, C11 giữ thời lượng sáu tháng trong `table_title`. Nếu không còn dòng thiếu hay vai trò khác, hai tiêu đề là NONE. |
| Q002/X10 và Q030/X06, X10 | Q002 ghép riêng X10 với C28 hoặc X03. Q030 hai tiêu đề xác định hai năm cho X08. U1 thiếu chữ số nên không đủ nhóm. U2 dùng X06 hoặc X10. |
| Q006/C22, Q038/C24 | C22 ghép X15, C24 ghép X04 là hai đề xuất tr.10–11. Rà lại vai trò C khi có X. Xác nhận năm OCR nhiễu bằng năm còn trong tiêu đề kỳ và cột so sánh. |
| Q036/X09 + C06 | X09 giữ hai cột quý, C06 giữ bốn giá trị. Cần duyệt ánh xạ hai cột đầu, không mặc định lấy số đầu. |
| Q046/X02 và X03 | Hai trang 8–9 cùng mẫu B03-DN, lũy kế 2026 rồi 2025, VND. Có thể ghép từng tiêu đề với X04 cho U1. U2 chỉ có các khoản 21–23, chưa đủ 30. |
| Q069/X13 | Trang 11 xác lập 31/03/2025 và 31/03/2024 cho mã 70 ở C17 trang 12. Xét cho cả hai unit, song song với C17+C03 và C17+C11. |
| Q079/X01 và X04 | Trang 12 và 14 đều có thể định vị C04 trang 13, sáu tháng 2025 rồi 2024. Giữ phương án C28+C04. |
| Q083/X09 và X07 | Đoạn chứa mã 40 ở tr.14 nằm ngoài tập. X09 chỉ có tiêu đề đối với đích. X07 còn công thức nhắc trực tiếp mã 40 nên xét P3-RELATION. C26 là mã 20. Không nhóm nào đủ. |

## AP07 — Toàn vẹn số liệu và lỗi OCR

| Mã | Quy tắc |
|---|---|
| AP07.01 | Cho phép chuẩn hóa dấu phân cách hàng nghìn và phần thập phân nếu không làm thay đổi giá trị. |
| AP07.02 | Cho phép chuẩn hóa dấu âm theo quy ước kế toán. |
| AP07.03 | Cho phép quy đổi đơn vị nếu hệ số quy đổi được xác định. |
| AP07.04 | Không tự bổ sung chữ số bị mất. |
| AP07.05 | Không tự thay chữ số OCR sai bằng chữ số từ PDF. |
| AP07.06 | Không xem giá trị thiếu chữ số là toán hạng chính xác. |
| AP07.07 | Giá trị bị lỗi vẫn có thể đóng góp thông tin cấu trúc theo P3. |
| AP07.08 | Không suy ra định danh chỉ tiêu chỉ từ việc giá trị trùng nhau. |
| AP07.09 | Phải kiểm tra dấu của các khoản dự phòng, điều chỉnh và giảm trừ. |
| AP07.10 | Chỉ chấp nhận số làm tròn khi Evidence Unit và quy tắc dung sai cho phép. |
| AP07.11 | Xung đột số liệu chưa được giải quyết không được công nhận là bằng chứng đầy đủ. |

| Dạng lỗi | Cách xử lý |
|---|---|
| Dấu phân cách hoặc ngoặc | Giữ chuỗi gốc, ghi riêng cách đọc và căn cứ. Q038/X04 đủ chữ số dù sai dấu nhóm. Q046/X04 có ngoặc mở, ký tự đóng méo, PDF xác nhận số âm. |
| Sai tên hoặc mã | Q079/C04 còn tên, vị trí và dấu, có thể xác định duy nhất dù đọc 40 thành 49. Q003/X02 mất định danh khoản chi, không gán vai trò chỉ từ số trùng. |
| Mất kỳ hoặc tiêu đề cha | Nếu giữ đúng giá trị đích, xét P1. Không tự lấy tiêu đề từ PDF. |
| Mất chữ số | Q030/X08 cột 2026 thiếu đuôi 642, chỉ xét P3-ID cho U1. Cột 2025 còn nguyên, có thể là P1 cho U2. Q052/C19 mất đầu số nên không dùng làm toán hạng. |
| Thay đổi giá trị | Không sửa trực tiếp. Q017/C21 chỉ xét ngoại lệ tổng OCR sai theo AP08, không coi tổng sai là giá trị hợp lệ. |

Không xem dấu gạch ngang là số 0 nếu chưa xác định quy ước. Tính bằng số nguyên hoặc Decimal. Ghi biến đổi đơn vị, hệ số và chuỗi trước/sau chuẩn hóa. Với văn bản, kiểm tra từ phủ định, chủ thể và phạm vi dù lỗi dấu tiếng Việt có vẻ nhỏ.

## AP08 — Suy luận tài chính

| Mã | Quy tắc |
|---|---|
| AP08.01 | Chỉ sử dụng inference rule đã được phê duyệt. |
| AP08.02 | Các toán hạng phải đúng doanh nghiệp và phạm vi báo cáo. |
| AP08.03 | Kỳ của các toán hạng phải phù hợp với công thức. |
| AP08.04 | Đơn vị phải tương thích hoặc quy đổi hợp lệ. |
| AP08.05 | Các thành phần bắt buộc phải đầy đủ. |
| AP08.06 | Không bỏ qua các khoản điều chỉnh hoặc giảm trừ. |
| AP08.07 | Không sử dụng giá trị OCR thiếu hoặc sai chữ số. |
| AP08.08 | Không tự động cho phép suy luận nhiều cấp. |
| AP08.09 | Không tự động cho phép biến đổi đại số ngược từ một công thức. |
| AP08.10 | Mọi công thức mới phải được phiên bản hóa và phê duyệt riêng. |
| AP08.11 | Tính hợp lệ của công thức không phụ thuộc thứ hạng retrieval. |
| AP08.12 | Chỉ tạo support set khi toàn bộ toán hạng cần thiết thuộc tập ứng viên được phép. |

### Danh mục có hiệu lực

| Phạm vi | Rule và phiên bản | Cách dùng |
|---|---|---|
| ANSWER_COMPOSITION | `DIFFERENCE`, `PERCENT_CHANGE`, `RATIO`, `SUM` đều 1.0 | Chỉ ghép unit đã xác lập. Giữ chiều phép trừ, dấu và hệ số. Mẫu số 0 cần ghi không xác định, không xóa bằng chứng của toán hạng. |
| UNIT_DERIVATION | `INVENTORY_NET_FROM_GROSS_AND_ALLOWANCE` 1.0 | 140 = 141 + 142 có dấu, đúng mẫu và cùng ngày. Không trừ lần hai. Q001/C04+C13. |
| UNIT_DERIVATION | `SUM_COMPONENTS_TO_UNIT_TOTAL` 1.1 | Ít nhất hai cấu phần. Thực hiện toàn bộ UD-SUM-01 đến 12 và xác nhận ngữ nghĩa của người duyệt. Không dùng 1.0. |
| UNIT_DERIVATION | `BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES` 1.0 | Xác nhận riêng 280 = 440 cùng báo cáo và ngày. Q026/C27 vẫn là PARTIAL, nhóm một đoạn có thể đủ theo DERIVED_SUPPORT. |

Ghi rule ID, phiên bản, từng biến, ID đoạn, vị trí ô, số gốc, dấu, hệ số, kỳ, biểu thức, kết quả và người duyệt ứng dụng. Với SUM, chứng minh danh mục đóng, không thiếu điều chỉnh và không cộng tổng phụ với chi tiết. Nếu tổng trực tiếp xung đột, dừng phân xử. `ALLOW_VERIFIED_TOTAL_OCR_ONLY` chỉ dành cho tổng bị OCR sai đã xác minh, toàn bộ toán hạng hợp lệ độc lập và ứng dụng được duyệt.

### Phạm vi UD-SUM-01 và đề nghị tách phiên bản

- **Đang có hiệu lực.** SUM 1.1 yêu cầu mọi toán hạng trong Top 30 gốc. C ∪ X cho phép xét tái dựng trực tiếp, không mặc nhiên cho phép dùng X làm toán hạng SUM. Q026/U1 và U2 có bốn tổ hợp bị chặn, mỗi ngày dùng C02 hoặc X09 với X16. X09 và X16 là P5 theo phạm vi hiện tại.
- **Dự thảo SUM 1.2, chưa kích hoạt.** Thay điều kiện 01 bằng “Từng toán hạng phải có số gốc và cách đọc rõ trong thành viên đã khóa và gán nhãn của C ∪ X cho đúng query và unit”. Giữ nguyên 02–12, yêu cầu duyệt từng nhóm. Chỉ có hiệu lực khi danh mục máy đọc được và bộ kiểm tra tương ứng được ban hành. Lưu song song 1.1.
- **Cần quyết định riêng.** Q075/X06 dùng mẫu có dự phòng 149 thay vì 142. Chưa áp dụng nhánh 140 = 141 + 149. Ngay cả khi duyệt vẫn cần ngày và VND. Q034/C30 và Q052/X03+C28 cần xét tương đương giữa thuyết minh và mã 110, Q052 còn vướng 01. Q030 không dùng mã 110 thay 70. Không đảo 50 để tìm 30 hoặc 40 ở Q003, Q046, Q083. Không biến doanh thu thuần Q002/X06 thành phép trừ được phép.
- **Đối chiếu tổng.** Q020/X05 thuộc dòng chi tiết trước bù trừ, trùng số tổng không thay tổng. Q025/X05 là mã 132 trong 130, chưa có đầy đủ thành phần như 134. Q034/X08 và X09 phản ánh cùng khoản tương đương tiền, không cộng hai lần.

## AP09 — Xây dựng nhóm bằng chứng

| Mã | Quy tắc |
|---|---|
| AP09.01 | Support set phải đáp ứng đầy đủ Evidence Unit. |
| AP09.02 | Mọi thành viên phải có đóng góp cần thiết trong nhóm. |
| AP09.03 | Support set phải tối thiểu. |
| AP09.04 | Không thêm chunk dư thừa vào một nhóm đã đầy đủ. |
| AP09.05 | Cho phép nhiều support set thay thế. |
| AP09.06 | Cho phép nhiều support set cùng sử dụng một chunk. |
| AP09.07 | Không giới hạn số nhóm chỉ vì đã có nhóm DIRECT_SUPPORT. |
| AP09.08 | Không xem tập hợp nhiều PARTIAL là đủ nếu chưa xác minh được quan hệ ghép. |
| AP09.09 | Không công nhận support set có thành phần bắt buộc bị thiếu. |
| AP09.10 | Không công nhận nhóm có ánh xạ kỳ mơ hồ hoặc xung đột chưa giải quyết. |
| AP09.11 | Mọi thành viên phải thuộc phạm vi ứng viên được phép. |
| AP09.12 | Không sử dụng thông tin chỉ có trong PDF để hoàn thiện support set của biểu diễn chunk cố định. |
| AP09.13 | Ghi nhận mọi nhóm tối thiểu hợp lệ được xác định trong phạm vi audit. |

| Loại nhóm | Điều kiện đủ |
|---|---|
| `DIRECT_SUPPORT` | Một đoạn FULL tự đáp ứng unit. Mỗi FULL phát sinh một nhóm một đoạn. |
| `RECONSTRUCTED_SUPPORT` | Các đoạn PARTIAL liên kết được, cùng cung cấp đủ mọi trường hoặc vế mà không tạo thêm dữ kiện. |
| `DERIVED_SUPPORT` | Đủ toán hạng, đúng rule, phiên bản và quyết định duyệt ứng dụng. Có thể chỉ có một đoạn PARTIAL. |

Trong nhóm dùng VÀ, giữa các nhóm dùng HOẶC. Chỉ lưu ID thật, chuẩn hóa thứ tự khi so trùng. Với mỗi nhóm S, chứng minh S đủ và ghi điều mất đi khi bỏ từng phần tử. Loại nhóm trùng, nhóm chứa tập con đã đủ, nhóm có NONE hoặc chưa phân xử. Duyệt riêng từng ứng dụng suy luận. Không cộng các mảnh thành điểm.

**Ví dụ Q069.** Cho mỗi unit, C17+C03 và C17+C11 là hai nhóm cũ. X13+C17 là nhóm thay thế có căn cứ cấu trúc. C03 hoặc C11 neo hai cột bằng các dòng chung. X13 neo bằng tiêu đề nguyên bảng. Không cần hợp ba phương án. Q082/U5 C25+X02 và Q084/U4 C13+X09 cần kiểm tra mạch văn. Riêng Q084/U5, X09 chứa trọn định nghĩa nên xét độc lập.

Ghi `support_sets` cho nháp, `human_support_sets` cho lựa chọn đã duyệt. `null` là chưa kết luận. `[]` chỉ dùng sau khi kiểm tra hết phạm vi và kết luận không có nhóm đủ. Không chuyển tự động `additional_support_sets` sang lựa chọn người duyệt.

## AP10 — Xác minh nguồn và khả năng khôi phục

| Mã | Quy tắc |
|---|---|
| AP10.01 | PDF nguồn là căn cứ xác minh nội dung gốc. |
| AP10.02 | Phải phân biệt thông tin có trong chunk với thông tin chỉ tồn tại trên PDF. |
| AP10.03 | Không đưa thông tin bị mất trên chunk vào Gold representation như thể thông tin đó đã tồn tại. |
| AP10.04 | Cho phép PDF xác minh quan hệ cấu trúc giữa các chunk. |
| AP10.05 | Việc PDF xác nhận giá trị đúng không tự động làm chunk trở thành FULL. |
| AP10.06 | Ghi nhận riêng khả năng khôi phục kỳ từ nguồn. |
| AP10.07 | Không đồng nhất source recoverability với representation sufficiency. |
| AP10.08 | Không dùng đầu ra SG-STR để xác minh hoặc quyết định Gold. |
| AP10.09 | Lỗi OCR và lỗi ánh xạ kỳ phải được ghi nhận riêng. |
| AP10.10 | Không sửa corpus trong quá trình annotation. |

Lưu tên tệp, SHA-256 hoặc tham chiếu manifest, trang vật lý tính từ 1, bảng, dòng, cột, phần đã có và phần chỉ thấy ở nguồn. PDF có thể xác minh quan hệ giữa các mảnh đã lưu. Nếu một bằng chứng thiết yếu chỉ có trên PDF, không dùng nó để làm đầy biểu diễn.

Rà **mọi** cặp PARTIAL trong phiên bản mới, gồm cả C đổi nhãn. Ghi kết quả ở hồ sơ riêng theo [giao thức nguồn](../source_eligibility/SOURCE_ELIGIBILITY_FINAL.md). Chỉ đề nghị `ELIGIBLE` cho khôi phục kỳ khi định danh và số đích đã đúng, chỉ còn lỗi kỳ, ánh xạ nguồn duy nhất. Ghi index từ 0, chuỗi gốc và kỳ nguồn. Thiếu số, sai vai trò hay mất đơn vị thiết yếu không được cứu bằng sửa kỳ. Không chuyển đề xuất nguồn thành nhóm biểu diễn.

Ví dụ cần rà theo đúng unit gồm Q028/U1–U2 X08, Q029/U2 X05 và Q078/U1–U2 X12. Việc SG-STR có khôi phục thành công chỉ xét ở bước đánh giá về sau.

## AP11 — Tính khách quan khi đánh giá

| Mã | Quy tắc |
|---|---|
| AP11.01 | Không sử dụng thứ hạng BM25 để quyết định mức hỗ trợ. |
| AP11.02 | Không sử dụng thứ hạng Hard hoặc Soft để quyết định relevance. |
| AP11.03 | Không sử dụng kết quả SG-STR để quyết định nhãn Gold. |
| AP11.04 | Không sử dụng Top 5 membership để ưu tiên chấp nhận bằng chứng. |
| AP11.05 | Không sử dụng thay đổi metric để lựa chọn annotation policy. |
| AP11.06 | Không loại support set vì một phương pháp không truy hồi được nhóm đó. |
| AP11.07 | Áp dụng cùng policy cho mọi phương pháp được so sánh. |
| AP11.08 | Sử dụng cùng phiên bản Gold tham chiếu cho các phương pháp trong cùng phép so sánh. |
| AP11.09 | Không tự động quy đổi PARTIAL thành 0,5 điểm. |
| AP11.10 | Không cộng nhiều PARTIAL để mặc định tạo FULL. |
| AP11.11 | Không thay đổi công thức metric nếu chưa thiết kế và phê duyệt giao thức mới. |
| AP11.12 | Phải freeze Gold trước khi chạy đánh giá chính thức trên phiên bản đó. |
| AP11.13 | Phải công bố phạm vi pooling và giới hạn annotation của tập Gold mở rộng. |

Tạo phiếu không chứa điểm, thứ hạng, tên phương pháp, thông tin lọt Top 5, nhãn RQ1 hay đáp án kỳ vọng. Lưu ánh xạ ID riêng. Nếu người duyệt từng xem kết quả, công bố giới hạn này và chuyển ca tranh chấp sang rà độc lập. Khóa xác minh nguồn trước khi mở đầu ra phương pháp.

Công bố cách lập tập và tỷ lệ đã gán nhãn. X chỉ bao gồm phần bổ sung từ hợp ứng viên đã trả về của các nhánh được khảo sát. Kết luận chỉ áp dụng trong phạm vi đã chấm. Báo cáo riêng phần chưa phán xét. Không dùng thay đổi Coverage hoặc Sufficiency để chọn quy tắc.

## AP12 — Quản trị và phát hành Gold

| Mã | Quy tắc |
|---|---|
| AP12.01 | Giữ nguyên Gold Top 30 gốc. |
| AP12.02 | Tạo phiên bản Gold mở rộng riêng. |
| AP12.03 | Áp dụng cùng annotation policy cho cả C và X trong phiên bản mới. |
| AP12.04 | Audit tính nhất quán giữa các trường hợp tương đương. |
| AP12.05 | Mọi thay đổi nhãn phải có lý do. |
| AP12.06 | Mọi support set mới hoặc bị loại phải có căn cứ. |
| AP12.07 | Ghi quyết định phê duyệt theo đúng phạm vi được xác nhận. |
| AP12.08 | Chỉ ghi APPROVE khi có quyết định phê duyệt truy vết được. |
| AP12.09 | Các trường hợp chưa rõ phải được phân xử trước khi freeze. |
| AP12.10 | Lưu phiên bản annotation guideline và inference rules. |
| AP12.11 | Lưu manifest và checksum của các artifact được khóa. |
| AP12.12 | Không ghi đè Gold đã freeze. |
| AP12.13 | Mọi thay đổi sau freeze phải tạo phiên bản mới. |
| AP12.14 | Phải ghi nhận những hạn chế của quá trình annotation và mức độ bao phủ. |

### Ghi hồ sơ và chuyển phiên bản

1. Giữ nguyên khóa câu hỏi, unit, chunk và tập C ∪ X trong bản đã phát hành.
2. Duyệt lại cả hai tập với cùng quy tắc. Đặc biệt, Q006/C22 và Q038/C24 có thể có vai trò mới khi xét cùng X. Mọi nhóm mới phải tương thích nhãn trong cùng bộ Gold. Không gắn một đoạn NONE vào nhóm chỉ vì đoạn đó thuộc C.
3. Lưu căn cứ, người duyệt, ngày, quyết định và ID hồ sơ phê duyệt.
4. Gắn phiên bản Gold, manifest đầu vào, tệp quy tắc, checksum, phạm vi chưa chấm, thay đổi và quyền phê duyệt. Tách trạng thái đã khóa yêu cầu khỏi `support_mapping_final`, `evaluation_ready`, `whole_RQ2_gold_final`. Không bật cờ khi chỉ có báo cáo audit.

Quyết định trong dữ liệu phát hành được ghi bằng `APPROVE` và tham chiếu hồ sơ tương ứng.
