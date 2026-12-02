from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


OUT = Path(__file__).resolve().parent
TARGET = OUT / "Kich_ban_thuyet_trinh_SGSTR_17-11-2026.docx"


slides = [
    ("Slide 1 — Báo cáo tiến độ", [
        "Em xin trình bày tiến độ hoàn thiện phương pháp SG-STR, tập trung vào ba nội dung: định vị dòng nguồn, khôi phục kỳ thời gian và kiểm soát an toàn trước khi hiệu chỉnh provenance.",
        "Trong đợt này, em rà soát lại toàn bộ cơ chế từ phiên bản ABC đến Semantic V3, đồng thời đánh giá thực nghiệm lựa chọn trọng số cho bước E1.",
    ], "Trước hết, em xin tóm tắt phạm vi công việc đã thực hiện trong đợt."),
    ("Slide 2 — Phạm vi công việc trong đợt", [
        "Công việc thứ nhất là rà soát toàn bộ pipeline từ candidate và PDF nguồn đến quyết định cuối cùng.",
        "Công việc thứ hai là tách rõ các phiên bản ABC, Semantic V1, V2 và V3 để xác định mỗi phiên bản đã giải quyết điểm yếu nào của phiên bản trước.",
        "Công việc thứ ba là thử nghiệm các bộ trọng số E1. Kết quả cho thấy thay đổi trọng số chưa cải thiện khả năng xếp đúng dòng nguồn; tác động chủ yếu nằm ở quyết định chấp nhận hoặc từ chối.",
        "Cuối cùng, em triển khai ba lớp A, B và C sau Semantic V3, rồi chạy các phép so sánh trên cùng population.",
    ], "Các công việc này xuất phát từ một vấn đề thực tế trong lựa chọn bằng chứng tài chính."),
    ("Slide 3 — Vấn đề nghiên cứu mà SG-STR cần xử lý", [
        "Một candidate có thể chứa đúng chỉ tiêu và đúng giá trị, nhưng kỳ thời gian lại bị thiếu hoặc gắn sai trong quá trình trích xuất PDF.",
        "Lỗi thường xuất hiện ở bảng có nhiều tầng header, nhiều cột so sánh, hoặc khi OCR tách và gộp header không đúng.",
        "Khi provenance được dùng để lọc hoặc xếp hạng, lỗi kỳ có thể khiến bằng chứng đúng bị loại hoặc bị đẩy xuống thứ hạng thấp.",
        "Vì vậy, mục tiêu của SG-STR là giảm lỗi lựa chọn bằng chứng do temporal provenance sai. Phương pháp không cố sửa mọi trường hợp; khi nguồn không đủ rõ thì hệ thống từ chối hiệu chỉnh.",
    ], "Để thực hiện mục tiêu này, SG-STR được tổ chức theo luồng xử lý sau."),
    ("Slide 4 — Luồng hoạt động hiện tại", [
        "Đầu vào gồm candidate, PDF hoặc OCR nguồn và provenance đã được trích xuất.",
        "Nếu candidate không phải table_row, hệ thống trả SKIP. Nếu là table_row, E1 tìm đúng dòng nguồn và vùng bảng.",
        "E2 liên kết từng giá trị với cột và header để khôi phục kỳ chuẩn. Sau đó C8 kiểm tra phạm vi parent header, còn C7 kiểm tra xung đột ngữ nghĩa giữa parent và child.",
        "Nếu kỳ nguồn khớp kỳ cũ, quyết định là KEEP_VERIFIED. Nếu khác nhưng đủ căn cứ, hệ thống RECONCILE. Nếu thiếu hoặc mâu thuẫn bằng chứng, hệ thống ABSTAIN.",
        "Tại slide này có thể chèn sơ đồ 01_sgstr_current_pipeline.png.",
    ], "Bước đầu tiên của pipeline là E1 — định vị dòng nguồn."),
    ("Slide 5 — E1: Định vị dòng nguồn", [
        "E1 tạo các dòng nguồn ứng viên từ PDF hoặc OCR rồi so sánh chúng với candidate đã truy hồi.",
        "Mỗi dòng được chấm theo bốn tín hiệu B, L, V và T. Trước khi chấm, hệ thống chuẩn hóa Unicode, dấu phân nhóm số và dấu âm.",
        "E1 không chỉ chọn dòng có điểm cao nhất. Top-1 còn phải vượt ngưỡng, đạt các gate tối thiểu và có khoảng cách đủ rõ so với Top-2.",
        "Kết quả E1 lưu dòng nguồn, bbox, vùng bảng, điểm thành phần và reason code để có thể kiểm toán.",
        "Công thức hiện hành là 0,25B cộng 0,30L cộng 0,40V cộng 0,05T.",
    ], "Bốn tín hiệu này được chọn vì chúng đại diện cho bốn loại bằng chứng bổ sung cho nhau."),
    ("Slide 6 — Tại sao dùng B, L, V và T?", [
        "B là tín hiệu hình học. Nó cho biết dòng OCR có nằm đúng vùng và đúng vị trí dọc dự kiến hay không.",
        "L là độ khớp nhãn dòng. Tín hiệu này giúp phân biệt các chỉ tiêu kế toán có dãy số tương tự.",
        "V là độ khớp dãy giá trị theo đúng thứ tự. Đây là dấu hiệu nhận dạng mạnh khi cùng một nhãn xuất hiện nhiều lần.",
        "T là tiêu đề hoặc ngữ cảnh bảng. Tín hiệu này tách các dòng cùng tên nhưng nằm ở các bảng hoặc thuyết minh khác nhau.",
        "Bốn tín hiệu lần lượt mô tả vị trí vật lý, ý nghĩa dòng, định danh bằng số liệu và ngữ cảnh bảng. Không tín hiệu đơn lẻ nào đủ ổn định trong mọi PDF.",
        "Có thể chèn sơ đồ 03_e1_scoring_signals.png.",
    ], "Sau khi xác định các tín hiệu, em thực hiện một thực nghiệm để kiểm tra liệu bộ trọng số có cần thay đổi hay không."),
    ("Slide 7 — Thiết kế thực nghiệm trọng số E1", [
        "Population gồm 878 Gold records. Dòng Gold xuất hiện trong fixed Top-5 ở 862 record, tương ứng 98,18 phần trăm.",
        "Em chạy coarse grid với bước 0,05 trên 1.771 bộ trọng số, sau đó fine search bước 0,01 trên 491 bộ gần nghiệm tốt nhất.",
        "Sau bước trọng số, em thử 25 cặp threshold và margin, đồng thời giữ nguyên các gate E1 khác.",
        "Tiêu chí là safety-first: giảm tỷ lệ sai trong các quyết định được chấp nhận, nhưng vẫn duy trì số trường hợp đúng được phát hành.",
        "Giới hạn quan trọng là candidate pool đã cố định theo baseline và toàn bộ dữ liệu đều là development data.",
    ], "Kết quả cho thấy thực nghiệm này không tạo ra cải thiện về Top-1 accuracy."),
    ("Slide 8 — Kết quả thực nghiệm E1", [
        "Top-1 accuracy giữ nguyên 98,18 phần trăm. Nếu chỉ xét 862 record mà Gold có trong Top-5, cả hai cấu hình đều đạt 100 phần trăm Top-1.",
        "Bộ development được chọn là 0,29B, 0,65L, 0,01V và 0,05T, với threshold 0,80 và margin 0,10.",
        "Số chấp nhận sai giảm từ 16 xuống 8, nhưng số chấp nhận đúng cũng giảm từ 858 xuống 846. ABSTAIN tăng từ 4 lên 24.",
        "Selective risk giảm từ 1,83 xuống 0,94 phần trăm, trong khi acceptance rate giảm từ 99,54 xuống 97,27 phần trăm.",
        "Như vậy, cải thiện nằm ở gate ACCEPT/ABSTAIN chứ không nằm ở khả năng xếp đúng dòng nguồn.",
        "Có thể chèn biểu đồ 04_e1_optimization_outcome.png.",
    ], "Từ kết quả này, em không thay bộ trọng số hiện hành bằng nghiệm development."),
    ("Slide 9 — Quyết định sau thực nghiệm E1", [
        "Em giữ bộ trọng số gốc 0,25, 0,30, 0,40 và 0,05 làm cấu hình hiện hành.",
        "Không thể gọi bộ trọng số mới là tối ưu phổ quát vì fixed Top-5 đã tạo ra trần đánh giá. Mười sáu dòng Gold nằm ngoài pool không thể được cứu bằng thay đổi trọng số.",
        "Ngoài ra, ordered values giảm xuống 0,01 là dấu hiệu nghiệm có thể đang bám đặc thù population, nơi row label đã đủ phân biệt phần lớn dòng.",
        "Giá trị của thực nghiệm là chỉ ra threshold và chính sách chấp nhận có ảnh hưởng đến risk–coverage rõ hơn việc đổi weight trên tập này.",
    ], "Sau khi E1 khóa được nguồn, phần khó hơn nằm ở E2 — khôi phục đúng kỳ từ cấu trúc bảng."),
    ("Slide 10 — E2: Khôi phục kỳ theo cấu trúc nguồn", [
        "E2 nhận dòng và vùng bảng đã được E1 khóa, vì vậy E2 không thực hiện định vị lại.",
        "Trước tiên, mỗi value_index được gắn với một numeric column bằng bbox và thứ tự ngang.",
        "Sau đó E2 thu thập child header, parent hoặc multiline header, table title và các cue có phạm vi phù hợp.",
        "Hệ thống dựng đường dẫn Table, Parent, Child và Numeric column, rồi xác định kỳ là POINT_IN_TIME hay RANGE.",
        "Chính sách atomic yêu cầu mọi giá trị đều có mapping đầy đủ. Chỉ một giá trị chưa phân giải được cũng làm toàn record FAIL.",
    ], "E2 đã trải qua nhiều phiên bản vì parser nhận ra ngày chưa đồng nghĩa với việc hiểu đúng ngữ nghĩa thời gian."),
    ("Slide 11 — Các phiên bản E2 khác nhau ở đâu?", [
        "ABC là nhánh quy tắc trực tiếp: dùng snapshot cue, ghép start–end cùng cột và duration có scope.",
        "Semantic V1 thêm bước phân giải POINT hoặc RANGE trước khi phát hành kỳ.",
        "Semantic V2 siết phạm vi bảng, bổ sung cue cục bộ và xử lý header quý rõ ràng.",
        "Semantic V3 bổ sung quan hệ kỳ tương đối, sibling header paths và lịch tài chính.",
        "Ba giai đoạn A, B và C sau V3 tiếp tục siết gate phát hành, chuyển composition sang theo cột và kiểm tra membership của parent header.",
        "Có thể chèn sơ đồ 02_sgstr_version_evolution.png.",
    ], "Phần tiếp theo giải thích cụ thể hơn mốc ABC và từng bước Semantic."),
    ("Slide 12 — ABC: Mốc đối chứng trước Semantic", [
        "Quy tắc A dùng ngày tuyệt đối cùng snapshot cue ở dòng hoặc bảng để tạo POINT.",
        "Quy tắc B ghép start và end duy nhất trong cùng numeric column để tạo RANGE.",
        "Quy tắc C sử dụng duration cue có phạm vi và endpoint để suy ngày bắt đầu theo thời lượng đã xác minh.",
        "Ưu điểm của ABC là đơn giản, dễ truy vết và xử lý tốt các cấu trúc trực tiếp.",
        "Hạn chế là semantic và applicability chưa đủ chặt. Một cue có thể hợp lệ về hình thức nhưng không áp dụng cho đúng bảng hoặc đúng nhóm cột.",
    ], "Semantic V1 và V2 được xây dựng để khắc phục trực tiếp hạn chế này."),
    ("Slide 13 — Semantic V1 và V2", [
        "Semantic V1 yêu cầu xác định AS_OF hoặc DURATION trước. AS_OF mới được tạo POINT và DURATION mới được tạo RANGE.",
        "Việc có một ngày đã chuẩn hóa không còn đủ để phát hành POINT, vì ngày cũng có thể chỉ là endpoint của một khoảng.",
        "Semantic V2 yêu cầu reconstructed parent nằm trong table region, đồng thời thu thêm local cues ở đúng phạm vi.",
        "V2 cũng có xử lý riêng cho explicit quarter header để tạo khoảng quý có start và end chuẩn.",
        "Mục tiêu chung là giảm lỗi nhận ra đúng ngày nhưng suy sai loại kỳ.",
    ], "Semantic V3 mở rộng từ kỳ tuyệt đối sang các quan hệ kỳ tương đối."),
    ("Slide 14 — Semantic V3", [
        "V3 dựng scoped header paths và table-period context trước khi xử lý các nhãn như Năm nay và Năm trước.",
        "Hệ thống chỉ dịch kỳ khi current period, comparative relation và sibling columns đều được xác minh.",
        "Phép dịch tuân theo lịch tài chính, không trừ cứng 365 ngày. Niên độ không bắt đầu ngày 01/01 phải có bằng chứng riêng.",
        "V3 phục hồi đúng 18 record R100036 đến R100053 của một cấu trúc AAM lặp lại.",
        "Tuy nhiên, kết quả này chỉ chứng minh một pattern cụ thể, chưa chứng minh resolver tổng quát với mọi comparative header.",
    ], "Sau V3, ba giai đoạn A, B và C được bổ sung để làm chặt contract phát hành."),
    ("Slide 15 — Ba giai đoạn A/B/C sau V3", [
        "Giai đoạn A bổ sung applicability gate. Mọi kết quả E2 PASS phải có source proof hợp lệ trước khi publish atomically.",
        "Giai đoạn B chuyển header composition từ line-centric sang column-centric, tách token hoặc span theo bbox và liên kết với từng cột số.",
        "Giai đoạn C đưa parent-group membership vào C8 để so sánh nhóm cột dự kiến với membership đã xác minh.",
        "Bốn mươi bốn trên bốn mươi bốn tests của giai đoạn C đạt và không phát sinh regression mới trên adaptation/dev.",
        "Tuy vậy, A/B/C chưa tăng final accuracy hay E2 coverage. Đóng góp hiện tại là làm contract rõ và an toàn hơn.",
        "Có thể chèn biểu đồ 09_stage_abc_outcome.png.",
    ], "Để định lượng tác động, em chạy ABC và Semantic độc lập trên cùng 812 records."),
    ("Slide 16 — Kết quả ABC và Semantic V3", [
        "Correct period sets tăng từ 717 trên 812, tương ứng 88,30 phần trăm, lên 737 trên 812, tương ứng 90,76 phần trăm.",
        "Số mismatch được sửa đúng tăng từ 391 trên 486 lên 411 trên 486.",
        "Value-level accuracy tăng từ 89,18 lên 91,36 phần trăm; source-mapping precision tăng từ 98,48 lên 100 phần trăm.",
        "Wrong RECONCILE giảm từ 4 xuống 0 và incorrect KEEP giảm từ 8 xuống 0. False correction bằng 0 ở cả hai nhánh.",
        "Ở cấp record có 22 trường hợp chuyển từ sai sang đúng và 2 trường hợp từ đúng sang sai. Vì vậy cần xem transition, không chỉ xem delta tổng hợp.",
        "Có thể chèn hai biểu đồ 05_abc_vs_semantic_metrics.png và 06_abc_vs_semantic_safety.png.",
    ], "Khi chuyển sang adaptation/dev lớn hơn, kết quả cho thấy nút thắt hiện tại nằm rõ ở E2."),
    ("Slide 17 — Kết quả adaptation/dev", [
        "Population có 1.926 Gold-approved records, trong đó 806 record sai kỳ ban đầu.",
        "Sau xử lý, 1.313 record đúng, tương ứng 68,17 phần trăm. Hệ thống sửa đúng 193 trên 806 mismatch, tương ứng 23,95 phần trăm.",
        "Phân bố quyết định là 698 KEEP, 224 RECONCILE và 1.004 ABSTAIN.",
        "E1 PASS đạt 98,76 phần trăm nhưng E2 PASS chỉ đạt 47,68 phần trăm. Điều này cho thấy nút thắt chính không còn nằm ở định vị nguồn mà nằm ở khôi phục cấu trúc và ngữ nghĩa kỳ.",
        "Trong các quyết định đã phát hành vẫn có 3 wrong KEEP và 31 wrong RECONCILE. Vì vậy false correction bằng 0 không có nghĩa là không còn wrong publication.",
        "Có thể chèn 07_adaptation_dev_decisions.png và 08_e1_e2_bottleneck.png.",
    ], "Để hạn chế phát hành sai, C7 và C8 được giữ như hai điều kiện an toàn bắt buộc."),
    ("Slide 18 — C7 và C8", [
        "C7 ngăn một parent header yếu ghi đè child period có ngữ nghĩa rõ. Nếu xung đột không thể phân giải, hệ thống ABSTAIN.",
        "C8 yêu cầu parent chỉ chi phối các child columns được geometry hoặc cấu trúc hỗ trợ. Coverage thiếu cũng dẫn đến ABSTAIN.",
        "A/B/C đã truyền thêm membership metadata và bổ sung negative tests cho phạm vi parent.",
        "Tuy nhiên, trên adaptation/dev chưa có published parent assignment nào chứa đầy đủ expected và covered membership.",
        "Vì vậy, kết luận phù hợp là C8 đã được cài đặt và kiểm thử, nhưng empirical strong-C8 coverage chưa được chứng minh trên dữ liệu thật.",
    ], "Từ toàn bộ thực nghiệm, cần tách rõ những kết luận đã được chứng minh và những điều vẫn còn mở."),
    ("Slide 19 — Đã chứng minh và chưa chứng minh", [
        "Đã chứng minh rằng Semantic V3 tốt hơn ABC trên population 812 records và loại bỏ các lỗi phát hành quan sát được trong nhóm bắt buộc.",
        "Đã chứng minh rằng fixed Top-5 experiment chưa đủ căn cứ để thay đổi trọng số E1.",
        "Đã chứng minh A/B/C không gây regression trên adaptation/dev và các contract tests đạt.",
        "Chưa chứng minh Semantic tổng quát với mọi comparative header hoặc niên độ phi dương lịch.",
        "Chưa chứng minh C8 mạnh được kích hoạt đủ rộng trong dữ liệu thật. Đồng thời, adaptation/dev không còn là final held-out vì đã được dùng để phát triển và audit.",
    ], "Vì vậy, kế hoạch tiếp theo tập trung vào khóa cơ chế và kiểm tra trên dữ liệu mới."),
    ("Slide 20 — Kế hoạch tiếp theo", [
        "Trước tiên, lưu snapshot riêng cho ABC, Semantic V3 và Semantic V3 cộng A/B/C để phục vụ ablation và tái lập.",
        "Không tiếp tục tăng coverage tùy ý trên adaptation/dev; chỉ sửa lỗi contract khi có bằng chứng kỹ thuật rõ.",
        "Sau khi khóa cơ chế, chạy adaptation/test một lần và không dùng kết quả để điều chỉnh rule.",
        "Tiếp theo, xây dựng tập PDF độc lập mới chưa dùng trong thiết kế; Gold phải được annotation từ PDF mà không dựa vào output phương pháp.",
        "Cuối cùng, so sánh Extracted, ABC, Semantic và C2/Qwen trên cùng đầu vào và cùng Gold.",
    ], "Em xin tổng kết lại những kết quả chính của đợt này."),
    ("Slide 21 — Kết luận tiến độ", [
        "SG-STR đã chuyển từ các quy tắc khôi phục trực tiếp ABC sang resolver có kiểm tra semantic, scope và quan hệ kỳ.",
        "Semantic V3 cải thiện độ đúng trên bộ 812 records và loại bỏ các wrong publications đã quan sát trong nhóm bắt buộc.",
        "Trên adaptation/dev lớn hơn, E1 đã ổn định nhưng E2 vẫn là nút thắt và tỷ lệ ABSTAIN còn cao.",
        "A/B/C làm rõ điều kiện phát hành nhưng chưa tăng coverage; đây là giới hạn cần trình bày trung thực.",
        "Bước quyết định tiếp theo là khóa implementation và đánh giá trên tập độc lập mới.",
    ], "Slide cuối liệt kê các artifacts được dùng để đảm bảo mọi số liệu trong báo cáo có thể kiểm tra lại."),
    ("Slide 22 — Tài liệu và artifacts sử dụng", [
        "Thiết kế tổng thể được lấy từ SGSTR_DESIGN.md và E2_DESIGN.md.",
        "Số liệu so sánh 812 records lấy từ SGSTR_ABC_VS_SEMANTIC_FULL_REPORT.md.",
        "Các kết quả A/B/C và adaptation/dev lấy từ báo cáo từng giai đoạn đã lưu trong workspace.",
        "Thực nghiệm E1 lấy từ E1_SCORING_AUDIT_REPORT.md và E1_OPTIMIZATION_REPORT.md.",
        "Tất cả số liệu được lấy từ artifacts đã có; không thêm dự đoán hoặc diễn giải vượt quá bằng chứng thực nghiệm.",
    ], "Em xin kết thúc phần trình bày và sẵn sàng trao đổi thêm về E1, E2 hoặc thiết kế tập đánh giá độc lập."),
]


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)
section.left_margin = Cm(2.3)
section.right_margin = Cm(2.3)

styles = doc.styles
styles["Normal"].font.name = "Times New Roman"
styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
styles["Normal"].font.size = Pt(13)
for name in ["Title", "Heading 1", "Heading 2"]:
    styles[name].font.name = "Times New Roman"
    styles[name]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("KỊCH BẢN THUYẾT TRÌNH\nBÁO CÁO TIẾN ĐỘ SG-STR")
r.bold = True; r.font.name = "Times New Roman"; r.font.size = Pt(18)
sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Dùng kèm Bao_cao_tien_do_SGSTR_17-11-2026.pptx")
r.italic = True; r.font.name = "Times New Roman"; r.font.size = Pt(13)

doc.add_paragraph("Cách sử dụng: mỗi mục tương ứng một slide. Phần “Lời trình bày” có thể đọc theo ý, không cần đọc nguyên văn. “Câu chuyển” giúp nối nội dung giữa hai slide.")

for idx, (heading, speech, transition) in enumerate(slides, 1):
    doc.add_heading(heading, level=1)
    p = doc.add_paragraph()
    rr = p.add_run("Lời trình bày gợi ý:")
    rr.bold = True
    for text in speech:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Cm(0.65)
        p.paragraph_format.first_line_indent = Cm(-0.3)
        p.paragraph_format.space_after = Pt(4)
        p.add_run(text)
    p = doc.add_paragraph()
    r = p.add_run("Câu chuyển: ")
    r.bold = True
    p.add_run(transition)
    if idx != len(slides):
        line = doc.add_paragraph("—" * 70)
        line.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in line.runs:
            run.font.color.rgb = None

doc.add_heading("Các lưu ý khi trình bày", level=1)
for text in [
    "Không gọi bộ trọng số E1 development là bộ trọng số tối ưu cuối cùng.",
    "Không đồng nhất false correction bằng 0 với việc không có wrong publication.",
    "Khi nói về 18 record được V3 phục hồi, nhấn mạnh đây là một cấu trúc AAM lặp lại.",
    "Khi nói về C8, dùng cách diễn đạt: đã cài đặt và kiểm thử nhưng chưa có empirical strong-C8 coverage.",
    "Phân biệt rõ kết quả 812 records với adaptation/dev 1.926 records; hai population có mục đích khác nhau.",
    "Các biểu đồ và sơ đồ được lưu riêng trong thư mục assets để chèn thủ công khi cần.",
]:
    doc.add_paragraph(text, style="List Bullet")

doc.save(TARGET)
print(TARGET)
