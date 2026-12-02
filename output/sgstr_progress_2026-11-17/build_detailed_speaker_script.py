from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


OUT = Path(__file__).resolve().parent
TARGET = OUT / "Kich_ban_bao_cao_chi_tiet_SGSTR_17-11-2026.docx"


slides = [
    {
        "title": "Slide 1 — Hoàn thiện SG-STR: định vị nguồn, khôi phục kỳ và kiểm soát an toàn",
        "time": "40–50 giây",
        "goal": "Mở đầu và xác định đúng phạm vi của báo cáo.",
        "speech": [
            "Em xin trình bày tiến độ hoàn thiện phương pháp SG-STR. Phương pháp này được xây dựng để xác minh và hiệu chỉnh có chọn lọc kỳ thời gian của các dòng bảng tài chính bằng cách quay lại đối chiếu với PDF nguồn.",
            "Nội dung hôm nay tập trung vào ba phần. Phần thứ nhất là E1, tức định vị đúng dòng nguồn và vùng bảng. Phần thứ hai là E2, tức liên kết giá trị với cột và tiêu đề để khôi phục kỳ. Phần thứ ba là các điều kiện an toàn, đặc biệt C7 và C8, trước khi hệ thống được phép giữ nguyên hay hiệu chỉnh provenance.",
            "Em cũng trình bày thực nghiệm lựa chọn trọng số E1, quá trình phát triển E2 từ ABC đến Semantic V3, và các kết quả hiện có trên hai population phát triển khác nhau.",
        ],
        "emphasis": "Đây là báo cáo tiến độ phát triển và kiểm thử; chưa phải kết quả tổng quát hóa cuối cùng trên tập độc lập mới.",
        "transition": "Trước hết, em xin tóm tắt các công việc đã hoàn thành trong đợt này.",
    },
    {
        "title": "Slide 2 — Phạm vi công việc trong đợt",
        "time": "50–60 giây",
        "goal": "Cho người nghe thấy toàn bộ khối lượng công việc và mối liên hệ giữa các phần.",
        "speech": [
            "Trong đợt này, em rà soát lại toàn bộ pipeline từ candidate và PDF nguồn đến quyết định cuối cùng. Việc rà soát không chỉ xem kết quả đúng hay sai mà còn kiểm tra bằng chứng nguồn, reason code và vị trí thất bại trong pipeline.",
            "Đối với E1, em thiết kế thực nghiệm để kiểm tra liệu bộ trọng số B, L, V và T hiện tại có cần thay đổi hay không. Kết quả cho thấy phần xếp hạng Top-1 đã gần chạm trần trên fixed Top-5; thay đổi chủ yếu xuất hiện ở gate ACCEPT hoặc ABSTAIN.",
            "Đối với E2, em tách rõ các phiên bản ABC, Semantic V1, V2 và V3. Mỗi phiên bản giải quyết một nhóm hạn chế khác nhau: từ tạo kỳ trực tiếp, phân biệt POINT và RANGE, xác minh phạm vi cue, đến xử lý quan hệ kỳ hiện tại và kỳ so sánh.",
            "Sau Semantic V3, em tiếp tục triển khai ba giai đoạn A, B và C nhằm làm chặt điều kiện phát hành, chuyển header composition theo cột và đưa parent membership vào kiểm tra C8.",
        ],
        "emphasis": "Trọng tâm không phải tăng coverage bằng mọi giá, mà là tăng số trường hợp có thể giải thích và hạn chế phát hành sai.",
        "transition": "Những công việc này xuất phát từ một vấn đề cụ thể trong hệ thống hỏi–đáp báo cáo tài chính.",
    },
    {
        "title": "Slide 3 — Vấn đề nghiên cứu mà SG-STR cần xử lý",
        "time": "60–75 giây",
        "goal": "Giải thích vấn đề ở cấp bài toán, không sa vào chi tiết chunk.",
        "speech": [
            "Trong hệ thống hỏi–đáp báo cáo tài chính, truy hồi đúng nội dung chưa đảm bảo bằng chứng có thể được sử dụng đúng. Một dòng có thể chứa đúng chỉ tiêu và đúng giá trị, nhưng kỳ thời gian lại bị thiếu hoặc gắn sai trong quá trình trích xuất PDF.",
            "Lỗi này thường xuất hiện ở các bảng có nhiều cột so sánh, tiêu đề nhiều tầng hoặc OCR tách và gộp header không đúng. Ví dụ, hai số liệu cùng kết thúc ngày 30 tháng 6 nhưng một số liệu là riêng quý II, còn số liệu kia là lũy kế sáu tháng. Nếu chỉ nhìn endpoint thì rất dễ coi hai kỳ là giống nhau.",
            "Khi provenance được dùng để lọc cứng hoặc xếp hạng mềm, kỳ sai có thể khiến bằng chứng liên quan bị loại hoặc bị hạ thứ hạng dù nội dung đã được truy hồi thành công.",
            "Vì vậy, mục đích của SG-STR là giảm lỗi lựa chọn bằng chứng do temporal provenance sai. Hệ thống chỉ hiệu chỉnh khi có quan hệ nguồn đủ rõ; nếu không đủ căn cứ thì từ chối thay vì suy đoán.",
        ],
        "emphasis": "SG-STR không phải OCR mới và cũng không phải mô hình truy hồi mới; nó là lớp xác minh và đối soát provenance dựa trên nguồn.",
        "transition": "Để giải quyết bài toán đó, SG-STR được tổ chức theo luồng xử lý sau.",
    },
    {
        "title": "Slide 4 — Luồng hoạt động hiện tại",
        "time": "75–90 giây",
        "goal": "Giúp người nghe nắm pipeline trước khi đi vào từng thành phần.",
        "speech": [
            "Đầu vào gồm candidate, PDF hoặc OCR nguồn và provenance đã trích xuất. Trước tiên hệ thống kiểm tra candidate có phải table_row hay không. Candidate văn bản thông thường được SKIP vì SG-STR hiện chỉ xử lý cấu trúc dòng bảng.",
            "Nếu là table_row, E1 định vị dòng nguồn và vùng bảng trong PDF. E1 phải xác định được một nguồn đủ tin cậy; nếu không, hệ thống ABSTAIN và không cho E2 tiếp tục phát hành kỳ.",
            "Sau đó E2 thực hiện chuỗi liên kết value, numeric column, child hoặc parent header và canonical period. Mọi giá trị trong record phải có mapping đầy đủ theo chính sách atomic.",
            "Trước khi phát hành, C8 kiểm tra parent header có thực sự bao phủ đúng nhóm cột hay không; C7 kiểm tra parent mới có xung đột với kỳ rõ ràng ở child hay không.",
            "Nếu kỳ nguồn khớp provenance cũ, quyết định là KEEP_VERIFIED. Nếu khác nhưng có đủ bằng chứng, quyết định là RECONCILE. Nếu bằng chứng thiếu, mơ hồ hoặc xung đột, quyết định là ABSTAIN.",
        ],
        "visual": "Chỉ lần lượt theo mũi tên trên sơ đồ 01_sgstr_current_pipeline.png. Dừng ngắn tại bốn đầu ra SKIP, ABSTAIN, KEEP_VERIFIED và RECONCILE.",
        "emphasis": "ABSTAIN không phải lỗi chạy; đây là quyết định có chủ đích nhằm không phát hành provenance chưa đủ căn cứ.",
        "transition": "Bước đầu tiên quyết định toàn bộ phần còn lại là E1 — định vị đúng dòng nguồn.",
    },
    {
        "title": "Slide 5 — E1: Định vị dòng nguồn",
        "time": "60–75 giây",
        "goal": "Giải thích E1 làm gì và tại sao không chỉ chọn dòng có điểm cao nhất.",
        "speech": [
            "E1 tạo các dòng nguồn ứng viên từ PDF hoặc OCR rồi so sánh với candidate đã truy hồi. Trước khi chấm điểm, hệ thống chuẩn hóa Unicode, dấu phân nhóm số, dấu âm và cách biểu diễn giá trị.",
            "Mỗi dòng được chấm theo bốn tín hiệu B, L, V và T. Công thức hiện hành là S bằng 0,25B cộng 0,30L cộng 0,40V cộng 0,05T.",
            "E1 không chỉ lấy dòng có điểm cao nhất. Top-1 còn phải vượt threshold, đáp ứng các gate thành phần và có margin đủ rõ so với Top-2. Vì vậy E1 vừa là bộ xếp hạng vừa là bộ quyết định có chọn lọc.",
            "Đầu ra lưu dòng nguồn, bbox, vùng bảng, điểm từng thành phần và reason code. Những thông tin này được truyền sang E2 và dùng để audit khi kết quả sai hoặc bị từ chối.",
        ],
        "emphasis": "Điểm tổng hợp dùng để xếp hạng; threshold, margin và các gate mới quyết định có chấp nhận định vị hay không.",
        "transition": "Bốn tín hiệu B, L, V và T được chọn vì chúng phản ánh bốn loại bằng chứng bổ sung cho nhau.",
    },
    {
        "title": "Slide 6 — Tại sao E1 dùng B, L, V và T?",
        "time": "75–90 giây",
        "goal": "Giải thích trực quan ý nghĩa của từng thành phần điểm.",
        "speech": [
            "B là tín hiệu hình học hoặc bounding-box. Nó đo mức phù hợp về vị trí của dòng nguồn trong vùng bảng, đặc biệt vị trí dọc và mức giao nhau của các vùng. B giúp tránh chọn một dòng có nội dung giống nhưng nằm ở phần khác của trang.",
            "L là mức khớp nhãn dòng. Nó so sánh nội dung chỉ tiêu như Doanh thu, Giá vốn hay Tiền và tương đương tiền. L quan trọng vì nhiều bảng có dãy số gần giống nhau nhưng nhãn dòng khác nhau.",
            "V là mức khớp ordered values. Hệ thống không chỉ kiểm tra có cùng các số hay không, mà còn kiểm tra thứ tự của chúng theo cột. Đây là tín hiệu nhận dạng mạnh khi một nhãn xuất hiện nhiều lần.",
            "T là ngữ cảnh bảng hoặc tiêu đề. Nó giúp phân biệt cùng một nhãn xuất hiện ở báo cáo chính và thuyết minh, hoặc ở hai bảng khác nhau trên cùng trang.",
            "Bốn tín hiệu tương ứng với vị trí vật lý, ý nghĩa dòng, dấu vân tay số liệu và bối cảnh bảng. Không tín hiệu đơn lẻ nào đủ ổn định trên mọi PDF.",
        ],
        "visual": "Với sơ đồ 03_e1_scoring_signals.png, giới thiệu từng nhánh B, L, V, T rồi mới chỉ vào công thức tổng hợp.",
        "emphasis": "Các trọng số ban đầu là lựa chọn thiết kế; thực nghiệm sau đó kiểm tra tính nhạy chứ không chứng minh đây là nghiệm tối ưu phổ quát.",
        "transition": "Từ bốn tín hiệu này, em xây dựng thực nghiệm để kiểm tra liệu thay đổi trọng số có cải thiện E1 hay không.",
    },
    {
        "title": "Slide 7 — Thiết kế thực nghiệm trọng số E1",
        "time": "75–90 giây",
        "goal": "Trình bày thiết kế và giới hạn của thí nghiệm trước khi nói kết quả.",
        "speech": [
            "Population gồm 878 Gold records. Trong fixed Top-5 được tạo trước, dòng Gold xuất hiện ở 862 record, tương ứng 98,18 phần trăm; 16 record còn lại nằm ngoài candidate pool nên không thể được cứu bằng thay đổi trọng số.",
            "Em chạy coarse grid với bước 0,05 trên 1.771 bộ trọng số có tổng bằng một. Sau đó em chạy fine search với bước 0,01 trên 491 cấu hình quanh vùng tốt nhất.",
            "Sau khi chọn trọng số, em thử 25 cặp threshold và margin, trong khi giữ nguyên các gate E1 khác. Mục tiêu là tối đa hóa số chấp nhận đúng dưới ràng buộc selective risk thấp.",
            "Giới hạn quan trọng là fixed Top-5 đã được tạo bởi pipeline hiện hành và toàn bộ dữ liệu đều là development data. Vì vậy kết quả chỉ phản ánh độ nhạy trong pool hiện có, không phải tối ưu cuối cùng cho dữ liệu mới.",
        ],
        "emphasis": "Cần phân biệt candidate recall của Top-5 với khả năng xếp hạng của công thức E1.",
        "transition": "Kết quả cho thấy phần xếp hạng Top-1 đã chạm trần trên candidate pool này.",
    },
    {
        "title": "Slide 8 — Kết quả thực nghiệm E1",
        "time": "90–105 giây",
        "goal": "Diễn giải đúng ý nghĩa của các con số và biểu đồ.",
        "speech": [
            "Top-1 accuracy trên toàn bộ 878 record giữ nguyên 98,18 phần trăm ở cả baseline và cấu hình development. Nếu chỉ xét 862 record có Gold trong Top-5, cả hai cấu hình đều xếp Gold ở Top-1, tức 100 phần trăm có điều kiện.",
            "Cấu hình development là 0,29B, 0,65L, 0,01V và 0,05T, với threshold 0,80 và margin 0,10. Việc V giảm xuống 0,01 là thay đổi rất lớn và có khả năng phản ánh đặc thù của population, nơi row label đã đủ phân biệt phần lớn dòng.",
            "Baseline chấp nhận 874 record: 858 đúng và 16 sai; chỉ 4 record ABSTAIN. Cấu hình development chấp nhận 854 record: 846 đúng và 8 sai; 24 record ABSTAIN.",
            "Như vậy cấu hình mới loại thêm 20 quyết định, trong đó loại được 8 quyết định sai nhưng đồng thời làm mất 12 quyết định đúng.",
            "Selective risk, tức tỷ lệ sai trong số quyết định được chấp nhận, giảm từ 16 trên 874, bằng 1,83 phần trăm, xuống 8 trên 854, bằng 0,94 phần trăm. Đây là cải thiện safety của gate, không phải cải thiện localization ranking.",
        ],
        "visual": "Ở biểu đồ 04_e1_optimization_outcome.png, chỉ rõ Top-1 không đổi; sau đó so sánh Wrong accepted giảm và Abstain tăng. Không nói cấu hình mới định vị chính xác hơn.",
        "emphasis": "Wrong acceptance frequency và selective risk có mẫu số khác nhau; trong slide này dùng selective risk làm chỉ số safety chính.",
        "transition": "Do đó, quyết định hợp lý là chưa thay bộ trọng số hiện hành bằng nghiệm development.",
    },
    {
        "title": "Slide 9 — Quyết định sau thực nghiệm E1",
        "time": "55–70 giây",
        "goal": "Giải thích vì sao không áp dụng nghiệm có selective risk thấp hơn.",
        "speech": [
            "Em giữ bộ trọng số hiện hành 0,25; 0,30; 0,40 và 0,05. Lý do thứ nhất là nghiệm mới không thay đổi Top-1 accuracy mà chỉ làm gate bảo thủ hơn.",
            "Lý do thứ hai là fixed Top-5 tạo ra trần đánh giá. Mười sáu record thiếu Gold trong pool không thể được cải thiện bởi bất kỳ tổ hợp trọng số nào.",
            "Lý do thứ ba là V gần như bị loại khỏi công thức development. Chưa có ablation và tập held-out đủ mạnh để kết luận ordered values thực sự không cần thiết.",
            "Giá trị chính của thực nghiệm là cho thấy cần nghiên cứu threshold, margin và risk–coverage trên candidate pool đa dạng hơn, thay vì tuyên bố đã tối ưu trọng số.",
        ],
        "emphasis": "Kết luận là ‘chưa đủ căn cứ để thay’, không phải ‘bộ trọng số gốc đã được chứng minh tối ưu’.",
        "transition": "Sau khi E1 khóa được dòng nguồn, nút thắt lớn hơn nằm ở E2 — khôi phục đúng ngữ nghĩa kỳ.",
    },
    {
        "title": "Slide 10 — E2: Khôi phục kỳ theo cấu trúc nguồn",
        "time": "75–90 giây",
        "goal": "Mô tả pipeline E2 thực tế và chính sách atomic.",
        "speech": [
            "E2 nhận dòng và vùng bảng đã được E1 khóa. Trước tiên, từng value_index được gắn với numeric column bằng bbox, thứ tự ngang và bằng chứng alignment.",
            "Tiếp theo, E2 thu thập child header, parent hoặc multiline header, table title và các temporal cue có phạm vi phù hợp. Mục tiêu là dựng đường dẫn Table đến Parent, Child và Numeric column.",
            "Từ đường dẫn đó, semantic resolver xác định cue là AS_OF hay DURATION, rồi chuẩn hóa thành POINT_IN_TIME hoặc RANGE. Một ngày đã đọc được chưa đủ để kết luận POINT vì ngày đó có thể là endpoint của một khoảng.",
            "Chính sách atomic yêu cầu toàn bộ giá trị trong record đều có mapping đầy đủ và duy nhất. Nếu chỉ một value chưa phân giải, E2 không công bố các period còn lại trong trường downstream mà lưu chúng ở phần audit.",
            "Sau atomic finalization, kết quả tiếp tục qua C8 và C7 trước khi tạo quyết định cuối cùng.",
        ],
        "emphasis": "E2 không chỉ nhận dạng chuỗi ngày; nhiệm vụ khó là xác minh temporal semantics và scope của chuỗi ngày đó.",
        "transition": "Chính vì vậy, E2 đã trải qua nhiều phiên bản với mức kiểm tra ngày càng chặt hơn.",
    },
    {
        "title": "Slide 11 — Các phiên bản E2 khác nhau ở đâu?",
        "time": "60–75 giây",
        "goal": "Đưa ra bản đồ tiến hóa trước khi giải thích từng phiên bản.",
        "speech": [
            "ABC là mốc quy tắc trực tiếp, gồm snapshot tuyệt đối, ghép start–end trong cùng cột và duration cue có scope.",
            "Semantic V1 thêm bước phân giải AS_OF hoặc DURATION, để không tự động coi mọi ngày hợp lệ là POINT.",
            "Semantic V2 siết phạm vi table, thu thêm cue cục bộ và xử lý explicit quarter header.",
            "Semantic V3 bổ sung quan hệ kỳ hiện tại–kỳ trước, sibling header paths và lịch tài chính.",
            "Sau V3, ba giai đoạn A/B/C không tạo một resolver hoàn toàn mới mà làm chặt contract: applicability proof, composition theo cột và parent membership cho C8.",
        ],
        "visual": "Trình bày sơ đồ 02_sgstr_version_evolution.png từ trái sang phải. Với mỗi phiên bản chỉ nói một hạn chế chính mà nó giải quyết.",
        "emphasis": "Tên ABC ở đây là ba nhóm rule A/B/C của mốc đối chứng; không nhầm với ba giai đoạn A/B/C được bổ sung sau Semantic V3.",
        "transition": "Trước hết là mốc ABC, nơi việc khôi phục còn tương đối trực tiếp.",
    },
    {
        "title": "Slide 12 — ABC: Mốc đối chứng trước Semantic",
        "time": "65–80 giây",
        "goal": "Giải thích rõ ba rule và giới hạn của ABC.",
        "speech": [
            "Rule A sử dụng ngày tuyệt đối cùng snapshot cue ở dòng hoặc bảng để tạo POINT. Ví dụ các cột ‘tại ngày’ hoặc ngày cụ thể có scope rõ.",
            "Rule B ghép ngày bắt đầu và kết thúc duy nhất trong cùng numeric column để tạo RANGE. Điều kiện quan trọng là không được ghép chéo giữa hai cột.",
            "Rule C dùng duration cue có scope cùng endpoint để suy ngày bắt đầu theo thời lượng đã xác minh, chẳng hạn sáu tháng kết thúc ngày 30 tháng 6.",
            "ABC có ưu điểm là đơn giản, truy vết được và xử lý tốt các cấu trúc trực tiếp. Tuy nhiên, nó chưa xác minh đầy đủ cue có thật sự áp dụng cho đúng bảng và đúng vai trò temporal của cột hay không.",
            "Do đó, một cue hợp lệ về hình thức vẫn có thể làm hệ thống phát hành kỳ sai, ví dụ nhầm riêng quý II với lũy kế sáu tháng có cùng endpoint.",
        ],
        "emphasis": "ABC là baseline nội bộ có thể giải thích, không phải Gold hay một phương pháp hoàn hảo.",
        "transition": "Semantic V1 và V2 được xây dựng để giải quyết lỗi ngữ nghĩa và phạm vi này.",
    },
    {
        "title": "Slide 13 — Semantic V1 và V2: Siết ngữ nghĩa và phạm vi",
        "time": "70–85 giây",
        "goal": "Nêu đúng cải tiến và trade-off tăng ABSTAIN.",
        "speech": [
            "Semantic V1 yêu cầu temporal cue được phân loại thành AS_OF hoặc DURATION trước khi phát hành. Chỉ AS_OF mới tạo POINT và chỉ DURATION đủ start/end mới tạo RANGE.",
            "Điều chỉnh này khắc phục lỗi parser nhận ra một ngày rồi mặc định coi đó là thời điểm. Trong báo cáo kết quả kinh doanh hoặc lưu chuyển tiền tệ, ngày kết thúc thường chỉ là endpoint của một kỳ.",
            "Semantic V2 tiếp tục yêu cầu reconstructed parent hoặc duration cue phải nằm trong table scope phù hợp. V2 thu thêm local cue và xử lý explicit quarter header để dựng start/end chuẩn.",
            "Mặt trái của việc siết điều kiện là nhiều trường hợp chuyển sang ABSTAIN khi collector chưa thu được bằng chứng hoặc chưa chứng minh được scope, dù PDF có thể chứa thông tin. Vì vậy cần phân biệt nguồn thật sự mơ hồ với bằng chứng có nhưng pipeline chưa thu thập được.",
        ],
        "emphasis": "Tăng ABSTAIN không tự động là regression; phải kiểm tra nó ngăn phát hành sai hay chỉ làm mất một sửa chữa đúng.",
        "transition": "Semantic V3 giải quyết thêm nhóm header tương đối như Năm nay và Năm trước.",
    },
    {
        "title": "Slide 14 — Semantic V3: Quan hệ kỳ tương đối",
        "time": "70–85 giây",
        "goal": "Giải thích cơ chế comparative period và giới hạn tổng quát hóa.",
        "speech": [
            "Semantic V3 trước tiên dựng scoped header path và xác minh table-period context. Sau đó mới diễn giải các nhãn như Năm nay và Năm trước theo quan hệ giữa sibling columns.",
            "Current period, comparative relation và loại duration phải cùng được xác minh. Ví dụ, Quý II năm nay phải ánh xạ với Quý II năm trước; lũy kế sáu tháng phải ánh xạ với khoảng lũy kế tương ứng.",
            "Phép dịch dùng lịch tài chính chứ không đơn giản trừ 365 ngày. Nếu doanh nghiệp có niên độ khác năm dương lịch, resolver cần bằng chứng riêng.",
            "V3 phục hồi đúng 18 record R100036 đến R100053 trong một PDF AAM. Đây là kết quả có ý nghĩa với pattern lặp lại đó, nhưng chưa chứng minh resolver hoạt động với mọi comparative header.",
        ],
        "emphasis": "Không dùng statement_type tự động làm căn cứ duy nhất; header và table scope mới là bằng chứng chính.",
        "transition": "Sau V3, ba giai đoạn A/B/C được bổ sung để làm rõ điều kiện được phép phát hành.",
    },
    {
        "title": "Slide 15 — Ba giai đoạn A/B/C sau Semantic V3",
        "time": "75–90 giây",
        "goal": "Nêu đóng góp kỹ thuật và thừa nhận chưa tăng metric.",
        "speech": [
            "Giai đoạn A bổ sung Table Temporal Applicability Verification. Mỗi period được phát hành phải chứng minh cue thuộc đúng bảng, biểu diễn đúng temporal role và liên kết tới đúng header path của value.",
            "Giai đoạn B chuyển header composition từ line-centric sang column-centric. Nếu OCR gộp hai năm trên cùng một dòng, hệ thống cố tách token hoặc span theo bbox và gắn từng span với đúng numeric column.",
            "Giai đoạn C truyền expected child membership và observed membership vào C8. C8 phải so sánh hai tập độc lập; không được để composer tự tìm thấy hai child rồi tự tuyên bố parent chỉ có hai child.",
            "Toàn bộ 44 tests của giai đoạn C đạt và không phát sinh regression mới trên adaptation/dev. Tuy nhiên, final accuracy và E2 coverage không tăng. Đóng góp hiện tại của A/B/C là làm contract rõ hơn và tạo negative tests, không phải tăng coverage.",
        ],
        "visual": "Ở biểu đồ 09_stage_abc_outcome.png, nhấn mạnh các cột metric không thay đổi; giải thích đây là kết quả trung tính về accuracy nhưng hữu ích về tính kiểm chứng của implementation.",
        "emphasis": "Không tuyên bố C8 đã được chứng minh rộng trên dữ liệu thật chỉ dựa vào unit tests.",
        "transition": "Tiếp theo là so sánh định lượng giữa ABC và Semantic trên cùng 812 records.",
    },
    {
        "title": "Slide 16 — Kết quả ABC và Semantic V3 trên 812 records",
        "time": "100–120 giây",
        "goal": "Trình bày cả cải thiện tổng và transition cấp record.",
        "speech": [
            "Correct period sets tăng từ 717 trên 812, tương ứng 88,30 phần trăm, lên 737 trên 812, tương ứng 90,76 phần trăm.",
            "Trong 486 initial mismatches, số được sửa đúng tăng từ 391, bằng 80,45 phần trăm, lên 411, bằng 84,57 phần trăm.",
            "Value-level accuracy tăng từ 89,18 lên 91,36 phần trăm. Source-mapping precision tăng từ 98,48 lên 100 phần trăm trên population này.",
            "Về safety, wrong RECONCILE giảm từ 4 xuống 0 và incorrect KEEP giảm từ 8 xuống 0. False correction bằng 0 ở cả hai nhánh theo định nghĩa hiện dùng.",
            "Tuy nhiên, transition cấp record cho thấy 22 trường hợp chuyển từ sai sang đúng nhưng có 2 trường hợp chuyển từ đúng sang sai do Semantic thay một RECONCILE đúng của ABC bằng ABSTAIN. Vì ABSTAIN giữ nguyên provenance ban đầu, final period set của hai record này trở lại sai.",
            "Do đó, Semantic tốt hơn về tổng thể nhưng không phải cải thiện đơn điệu ở mọi record. Đây là lý do phải báo cáo transition, không chỉ delta tổng hợp.",
        ],
        "visual": "Biểu đồ 05: đọc lần lượt correct sets, corrected mismatches, value accuracy. Biểu đồ 06: chỉ rõ wrong publications về 0 nhưng vẫn nêu hai correct-to-wrong transitions.",
        "emphasis": "Đây là development/regression population, không phải held-out cuối cùng.",
        "transition": "Khi chuyển sang adaptation/dev lớn hơn, tỷ lệ phục hồi giảm mạnh và nút thắt E2 hiện rõ hơn.",
    },
    {
        "title": "Slide 17 — Kết quả hiện tại trên adaptation/dev",
        "time": "100–120 giây",
        "goal": "Trình bày trung thực hiệu quả và failure modes trên population lớn.",
        "speech": [
            "Population có 1.926 Gold-approved records. Provenance ban đầu đúng ở 1.120 record, tương ứng 58,15 phần trăm; còn 806 initial mismatches.",
            "Sau SG-STR, 1.313 record đúng, tương ứng 68,17 phần trăm. Hệ thống sửa đúng 193 trên 806 mismatch, bằng 23,95 phần trăm.",
            "Phân bố quyết định gồm 698 KEEP, 224 RECONCILE và 1.004 ABSTAIN. Tỷ lệ ABSTAIN cao phản ánh nhiều cấu trúc chưa đủ bằng chứng để phát hành theo contract hiện tại.",
            "E1 PASS đạt 1.912 trên 1.936 record đầu vào, bằng 98,76 phần trăm. E2 PASS chỉ đạt 923 trên 1.936, bằng 47,68 phần trăm. Vì vậy nút thắt chính nằm ở header composition, scope và temporal semantics, không còn chủ yếu ở localization.",
            "Trong quyết định đã phát hành, KEEP đúng 695 và sai 3; RECONCILE đúng 193 và sai 31. ABSTAIN giữ nguyên 425 trường hợp vốn đúng và 579 trường hợp còn sai.",
            "Điểm cần lưu ý là false correction bằng 0 không đồng nghĩa không có wrong publication. Wrong KEEP và wrong RECONCILE vẫn phải được báo cáo riêng.",
        ],
        "visual": "Ở 07_adaptation_dev_decisions.png, giải thích quy mô ABSTAIN. Ở 08_e1_e2_bottleneck.png, so sánh E1 PASS gần 99% với E2 PASS dưới 48%.",
        "emphasis": "Không so trực tiếp tỷ lệ 84,57% của bộ 812 với 23,95% của adaptation/dev như cùng một benchmark; hai population có độ khó và vai trò khác nhau.",
        "transition": "Để hạn chế phát hành sai trong các trường hợp phức tạp, C7 và C8 được giữ là hai điều kiện an toàn bắt buộc.",
    },
    {
        "title": "Slide 18 — C7 và C8: An toàn trước khi phát hành",
        "time": "75–90 giây",
        "goal": "Giải thích cụ thể hai ràng buộc và mức bằng chứng hiện có.",
        "speech": [
            "C7 xử lý xung đột ngữ nghĩa. Nếu child đã có kỳ RANGE rõ nhưng một parent mới được phát hiện dẫn đến kỳ khác, hệ thống không được tự động ưu tiên parent. Phải kiểm tra bằng chứng parent, scope và khả năng child bị parse sai; nếu chưa phân giải được thì ABSTAIN.",
            "C8 xử lý phạm vi parent group. Parent chỉ được chi phối các child columns được geometry hoặc cấu trúc hỗ trợ. Nếu chỉ tìm được parent cho hai trong bốn cột, không được broadcast sang hai cột còn lại.",
            "Giai đoạn C đã bổ sung metadata và negative tests cho membership. Tuy nhiên, trên adaptation/dev chưa có published parent assignment nào mang đầy đủ expected và covered membership để C8 mạnh được kích hoạt trên dữ liệu thật.",
            "Vì vậy kết luận đúng là C7/C8 đã được thiết kế, cài đặt và kiểm thử bằng contract tests; empirical coverage của strong C8 vẫn chưa được chứng minh rộng.",
        ],
        "emphasis": "Không dùng câu ‘C8 đã bảo đảm không có lỗi phạm vi’ khi dữ liệu thực chưa kích hoạt đầy đủ nhánh kiểm tra mạnh.",
        "transition": "Từ các kết quả trên, em tách rõ những điều đã chứng minh và những điều chưa thể khẳng định.",
    },
    {
        "title": "Slide 19 — Những gì đã chứng minh và chưa chứng minh",
        "time": "75–90 giây",
        "goal": "Định vị mức độ đóng góp một cách thận trọng.",
        "speech": [
            "Thứ nhất, Semantic V3 tốt hơn ABC trên population 812 records theo correct period sets, mismatch recovery, value accuracy và wrong publication quan sát được.",
            "Thứ hai, thực nghiệm E1 cho thấy thay trọng số chưa cải thiện localization ranking trên fixed Top-5; nó chủ yếu thay đổi risk–coverage của gate.",
            "Thứ ba, các giai đoạn A/B/C không gây regression trên adaptation/dev và contract tests đều đạt, nhưng chưa làm tăng coverage hay final accuracy.",
            "Những điều chưa chứng minh gồm khả năng tổng quát hóa của comparative resolver với mọi cấu trúc, lịch tài chính phi dương lịch và empirical coverage của strong C8.",
            "Ngoài ra, adaptation/dev đã được dùng cho phát triển và audit nên không thể coi là final held-out. Kết luận cuối cùng cần một tập PDF độc lập mới.",
        ],
        "emphasis": "Phân biệt rõ bằng chứng về implementation correctness, development performance và generalization.",
        "transition": "Từ đó, kế hoạch tiếp theo ưu tiên khóa cơ chế và đánh giá trên dữ liệu chưa dùng để thiết kế.",
    },
    {
        "title": "Slide 20 — Kế hoạch tiếp theo",
        "time": "60–75 giây",
        "goal": "Nêu kế hoạch có thứ tự và chống leakage.",
        "speech": [
            "Trước tiên, lưu snapshot riêng cho ABC, Semantic V3 và Semantic V3 cộng A/B/C. Việc tách snapshot giúp chạy ablation và tránh dùng một tên phiên bản cho các cấu hình thực sự khác nhau.",
            "Tiếp theo, không tiếp tục tối ưu coverage tùy ý trên adaptation/dev. Chỉ sửa lỗi contract hoặc implementation khi có bằng chứng kỹ thuật rõ.",
            "Sau khi khóa cơ chế, adaptation/test được chạy một lần và không dùng kết quả để chỉnh rule trong vòng này.",
            "Bước quan trọng nhất là xây dựng tập PDF độc lập mới. Gold phải được xác minh từ PDF mà không dựa vào output SG-STR hoặc C2.",
            "Cuối cùng, chạy Extracted, ABC, Semantic và C2/Qwen trên cùng đầu vào, cùng E1 nếu chọn conditional comparison, và cùng Gold để so sánh công bằng.",
        ],
        "emphasis": "Tập độc lập mới là bằng chứng tổng quát hóa mạnh nhất; adaptation/test chỉ là đánh giá sau phát triển trong quy trình hiện tại.",
        "transition": "Em xin tổng kết các kết quả chính của đợt này.",
    },
    {
        "title": "Slide 21 — Kết luận tiến độ",
        "time": "50–65 giây",
        "goal": "Kết luận ngắn, cân bằng giữa kết quả và giới hạn.",
        "speech": [
            "SG-STR đã chuyển từ nhóm rule trực tiếp ABC sang resolver có kiểm tra semantic, scope, quan hệ kỳ và source proof.",
            "Trên population 812 records, Semantic V3 cải thiện correct period sets và loại các wrong publications quan sát được trong báo cáo so sánh.",
            "Trên adaptation/dev lớn hơn, E1 đã tương đối ổn định nhưng E2 vẫn là nút thắt, với E2 PASS khoảng 47,68 phần trăm và số ABSTAIN cao.",
            "A/B/C làm rõ và kiểm thử contract phát hành nhưng chưa tăng coverage. Đây là giới hạn cần được trình bày trung thực, không nên nới gate chỉ để tăng số RECONCILE.",
            "Bước tiếp theo là khóa implementation, giữ các snapshot phục vụ ablation và đánh giá trên tập độc lập mới.",
        ],
        "emphasis": "Thông điệp cuối: đã cải thiện tính đúng và khả năng kiểm toán, nhưng khả năng bao phủ cấu trúc phức tạp vẫn là giới hạn chính.",
        "transition": "Slide cuối cùng liệt kê các tài liệu và artifacts để kiểm tra lại toàn bộ số liệu.",
    },
    {
        "title": "Slide 22 — Tài liệu và artifacts sử dụng",
        "time": "30–45 giây",
        "goal": "Khẳng định khả năng truy vết của báo cáo.",
        "speech": [
            "Thiết kế tổng thể được đối chiếu từ SGSTR_DESIGN.md và E2_DESIGN.md.",
            "Số liệu so sánh ABC và Semantic trên 812 records được lấy từ báo cáo full comparison; số liệu adaptation/dev và các giai đoạn A/B/C lấy từ các artifacts tương ứng trong workspace.",
            "Thực nghiệm E1 được lấy từ scoring audit và optimization report. Các biểu đồ trong slide được dựng lại trực tiếp từ các số liệu đó.",
            "Toàn bộ nhận xét trong báo cáo giới hạn ở bằng chứng đã có; các giả thuyết chưa được kiểm chứng được trình bày như giới hạn hoặc kế hoạch tiếp theo.",
        ],
        "emphasis": "Sẵn sàng mở artifact cấp record khi được hỏi về một con số hoặc transition cụ thể.",
        "transition": "Em xin kết thúc phần trình bày và sẵn sàng trao đổi thêm.",
    },
]


qa = [
    ("Vì sao vẫn giữ trọng số E1 cũ?", "Vì nghiệm development không tăng Top-1 accuracy, fixed Top-5 đã tạo trần, và trọng số V giảm gần về 0 có nguy cơ bám đặc thù population. Nghiệm mới chỉ cho thấy gate bảo thủ hơn."),
    ("False correction bằng 0 có phải hệ thống không phát hành sai?", "Không. False correction là làm sai một provenance vốn đúng. Wrong KEEP hoặc wrong RECONCILE trên provenance vốn sai vẫn là wrong publication và phải báo cáo riêng."),
    ("Tại sao Semantic có hai record đúng thành sai?", "Semantic chuyển hai RECONCILE đúng của ABC thành ABSTAIN. Do ABSTAIN giữ provenance ban đầu, final period set trở lại sai. Đây là trade-off của gate chặt hơn."),
    ("C8 đã chứng minh hiệu quả chưa?", "C8 đã có implementation và negative tests, nhưng strong-C8 chưa có empirical coverage đầy đủ trên adaptation/dev vì metadata expected/covered membership chưa xuất hiện trọn vẹn trong published assignments."),
    ("Tại sao cần tập độc lập mới?", "Các population hiện tại đã được dùng cho phát triển, audit hoặc quan sát kết quả tổng hợp. Tập mới giúp kiểm tra generalization mà không điều chỉnh rule theo kết quả."),
]


def set_font(run, size=13, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


doc = Document()
section = doc.sections[0]
section.top_margin = Cm(1.8)
section.bottom_margin = Cm(1.8)
section.left_margin = Cm(2.2)
section.right_margin = Cm(2.2)

for style_name in ["Normal", "Title", "Heading 1", "Heading 2"]:
    style = doc.styles[style_name]
    style.font.name = "Times New Roman"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
doc.styles["Normal"].font.size = Pt(13)
doc.styles["Heading 1"].font.size = Pt(16)
doc.styles["Heading 2"].font.size = Pt(14)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("KỊCH BẢN BÁO CÁO CHI TIẾT\nTIẾN ĐỘ SG-STR NGÀY 17/11/2026")
set_font(r, 18, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Dùng kèm Bao_cao_tien_do_SGSTR_17-11-2026.pptx")
set_font(r, 13, italic=True)

p = doc.add_paragraph()
r = p.add_run("Thời lượng gợi ý: ")
set_font(r, bold=True)
p.add_run("khoảng 22–27 phút, chưa gồm phần hỏi đáp.")
p = doc.add_paragraph()
r = p.add_run("Cách sử dụng: ")
set_font(r, bold=True)
p.add_run("Không cần đọc nguyên văn. Mỗi slide gồm mục tiêu, lời trình bày, cách diễn giải hình hoặc biểu đồ, điểm cần nhấn mạnh và câu chuyển.")

for slide in slides:
    doc.add_heading(slide["title"], level=1)
    p = doc.add_paragraph()
    r = p.add_run("Thời lượng gợi ý: ")
    set_font(r, bold=True)
    p.add_run(slide["time"])
    p = doc.add_paragraph()
    r = p.add_run("Mục tiêu: ")
    set_font(r, bold=True)
    p.add_run(slide["goal"])

    doc.add_heading("Lời trình bày chi tiết", level=2)
    for text in slide["speech"]:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Cm(0.7)
        p.paragraph_format.first_line_indent = Cm(-0.3)
        p.paragraph_format.space_after = Pt(5)
        p.add_run(text)

    if slide.get("visual"):
        p = doc.add_paragraph()
        r = p.add_run("Cách diễn giải hình/biểu đồ: ")
        set_font(r, bold=True)
        p.add_run(slide["visual"])

    p = doc.add_paragraph()
    r = p.add_run("Điểm cần nhấn mạnh: ")
    set_font(r, bold=True)
    p.add_run(slide["emphasis"])
    p = doc.add_paragraph()
    r = p.add_run("Câu chuyển: ")
    set_font(r, bold=True)
    p.add_run(slide["transition"])

doc.add_heading("Gợi ý trả lời câu hỏi", level=1)
for question, answer in qa:
    p = doc.add_paragraph()
    r = p.add_run(question)
    set_font(r, bold=True)
    p = doc.add_paragraph(answer)
    p.paragraph_format.left_indent = Cm(0.7)

doc.add_heading("Các lỗi diễn giải cần tránh", level=1)
for text in [
    "Không gọi bộ trọng số E1 development là bộ trọng số tối ưu cuối cùng.",
    "Không nói Semantic cải thiện mọi record; báo cáo rõ 22 sai→đúng và 2 đúng→sai trên population 812.",
    "Không đồng nhất false correction bằng 0 với không có wrong publication.",
    "Không dùng kết quả 812 records và adaptation/dev như cùng một benchmark.",
    "Không khẳng định strong C8 đã được chứng minh rộng trên dữ liệu thật.",
    "Không gọi adaptation/dev là final held-out evaluation.",
]:
    doc.add_paragraph(text, style="List Bullet")

doc.save(TARGET)
print(TARGET)
