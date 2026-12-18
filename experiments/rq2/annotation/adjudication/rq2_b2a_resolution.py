"""Materialize a source-grounded, AI-assisted B2A draft; not an experiment.

The decisions below are explicit annotations, not model predictions. Only the
four authorized inputs are opened. Existing outputs are never overwritten.
Run from the repository root: python -B experiments/rq2/annotation/adjudication/rq2_b2a_resolution.py
"""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
INPUTS = {
    "queries": ROOT / "data/queries/queries.jsonl",
    "needs_review": ROOT / "data/output/rq2/query_audit_b1_20261009/needs_review.jsonl",
    "gold_evidence": ROOT / "data/gold/rq1/gold_evidence.jsonl",
    "chunks": ROOT / "data/chunks/chunks.jsonl",
}
OUT = ROOT / "data/output/rq2/b2a_review_20261009"
EXPECTED = ["Q004", "Q007", "Q008", "Q020", "Q033", "Q041", "Q046", "Q051", "Q058", "Q060", "Q063", "Q064", "Q070", "Q071", "Q074", "Q082", "Q084", "Q089"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def basis(document, page, kind, number, reason):
    return {"chunk_id": f"{document}_p{page:04d}_{kind}_{number:03d}", "reason": reason}


def entry(qtype, operation, descriptions, citations, note=None, issue=None, pdf=None):
    unit_type = "NUMERIC_FACT" if qtype in {"SINGLE_FACT", "DERIVED", "COMPARISON"} else "NARRATIVE_ASSERTION"
    return {
        "final_query_type": qtype,
        "final_answer_operation": operation,
        "required_evidence_units": [{"unit_id": f"U{i}", "unit_type": unit_type, "description": text} for i, text in enumerate(descriptions, 1)],
        "answer_operation_note": note,
        "resolution_basis": citations,
        "pdf_needed": pdf is not None,
        "pdf_request": pdf,
        "remaining_issue": issue,
        "status": "UNRESOLVED" if issue else "RESOLVED",
    }


F1 = "FPT_Baocaotaichinh_Q1_2026_Hopnhat"
F25 = "FPT_Baocaotaichinh_Q2_2025_Hopnhat"
F26 = "FPT_Baocaotaichinh_Q2_2026_Congtyme"
V25 = "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat"
V1 = "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme"
V26 = "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat"
H25 = "HPG_Baocaotaichinh_Q2_2025_Congtyme"
H26 = "HPG_Baocaotaichinh_Q2_2026_Hopnhat"


def decisions():
    result = {}
    result["Q004"] = entry("ENUMERATION", "ENUMERATE", [
        "Điều kiện ghi nhận doanh thu bán hàng của FPT hợp nhất Q1/2026: đã chuyển giao phần lớn rủi ro và lợi ích gắn liền với quyền sở hữu sản phẩm hoặc hàng hóa cho người mua.",
        "Điều kiện ghi nhận doanh thu bán hàng của FPT hợp nhất Q1/2026: không còn nắm giữ quyền quản lý hàng hóa như chủ sở hữu hoặc quyền kiểm soát hàng hóa.",
        "Điều kiện ghi nhận doanh thu bán hàng của FPT hợp nhất Q1/2026: doanh thu được xác định tương đối chắc chắn.",
        "Điều kiện ghi nhận doanh thu bán hàng của FPT hợp nhất Q1/2026: sẽ thu được lợi ích kinh tế từ giao dịch bán hàng.",
        "Điều kiện ghi nhận doanh thu bán hàng của FPT hợp nhất Q1/2026: xác định được chi phí liên quan đến giao dịch bán hàng.",
    ], [basis(F1, 17, "text", 2, "Mục doanh thu bán hàng giới thiệu danh sách đồng thời thỏa mãn năm điều kiện; xác định điểm bắt đầu, không coi lời dẫn là điều kiện thứ sáu."),
        basis(F1, 17, "text", 3, "Chứa đủ năm điều kiện (a)-(e); sau (e) chuyển sang doanh thu dịch vụ. Mỗi điều kiện là một requirement độc lập, không chia theo câu hoặc chunk.")])
    result["Q007"] = entry("NARRATIVE", "SYNTHESIZE", [], [
        basis(F25, 22, "text", 1, "Báo cáo bộ phận tiếp theo; đơn vị triệu đồng; header nhiều tầng của các bộ phận, loại trừ và tổng cộng bị trải phẳng."),
        basis(F25, 22, "text", 2, "Các nhãn 'nước ngoài', 'trong nước' tiếp tục header ở chunk khác, chưa xác minh được đầy đủ cấu trúc cột."),
        basis(F25, 22, "text", 3, "Có dòng tài sản bộ phận ngày 30/6/2025 và bảy số liệu; không đủ xác minh từng cột hoặc ranh giới mô tả + giá trị. Không biến số lượng ô thành số units."),
    ], issue="Cần xác minh header nhiều tầng và ánh xạ các số liệu của dòng tài sản bộ phận với từng bộ phận, loại trừ, tổng hợp nhất; sau đó mới chốt answer boundary (cơ cấu bộ phận kèm giá trị hay tổng). Không thể suy chắc chắn từ text đã trải phẳng.",
        pdf={"document": F25 + ".pdf", "page": 22})
    result["Q008"] = entry("ENUMERATION", "ENUMERATE", [
        "Điều kiện ghi nhận doanh thu cung cấp dịch vụ của FPT hợp nhất Q2/2025: doanh thu được xác định tương đối chắc chắn.",
        "Điều kiện ghi nhận doanh thu cung cấp dịch vụ của FPT hợp nhất Q2/2025: có khả năng thu được lợi ích kinh tế từ giao dịch cung cấp dịch vụ.",
        "Điều kiện ghi nhận doanh thu cung cấp dịch vụ của FPT hợp nhất Q2/2025: xác định được phần công việc đã hoàn thành tại ngày lập bảng cân đối kế toán.",
        "Điều kiện ghi nhận doanh thu cung cấp dịch vụ của FPT hợp nhất Q2/2025: xác định được chi phí phát sinh cho giao dịch và chi phí để hoàn thành giao dịch cung cấp dịch vụ.",
    ], [basis(F25, 18, "text", 4, "Mục doanh thu dịch vụ nêu rõ bốn điều kiện, có (a)-(c); lời dẫn kết quả đáng tin cậy là khung của danh sách, không thêm unit trùng lặp."),
        basis(F25, 18, "text", 5, "Phần tiếp tục chứa điều kiện (d), gồm cả chi phí đã phát sinh và chi phí hoàn thành. Đây là một điều kiện chi phí trọn vẹn, không tách theo hai cụm từ.")],
        note="Rubric draft: toàn bộ bốn điều kiện của danh sách (a)-(d). Quy tắc thời điểm ghi nhận đối với giao dịch nhiều kỳ trong lời dẫn không phải điều kiện bổ sung của danh sách; reviewer cần phê duyệt boundary này.")
    result["Q020"] = entry("SINGLE_FACT", "LOOKUP", [
        "Tổng tài sản thuế thu nhập hoãn lại trước bù trừ thuế thu nhập hoãn lại phải trả, thuộc mục 12(a) của VNM hợp nhất Q2/2025 tại ngày 30/06/2025, đơn vị VND (không phải tài sản thuế hoãn lại thuần hoặc tổng cộng thêm mục 12(b)).",
    ], [basis(V25, 45, "text", 1, "Mục 12(a) có dòng riêng 'Tổng tài sản thuế thu nhập hoãn lại', header 30/6/2025 và 1/1/2025, đơn vị VND. Query dùng đúng tên dòng tổng này."),
        basis(V25, 45, "table", 2, "Dòng tổng tài sản thuế thu nhập hoãn lại với hai cột ngày; đối chiếu row identity chứ không chọn theo tên section."),
        basis(V25, 45, "text", 2, "Có dòng tổng thuế hoãn lại phải trả và dòng riêng 'Tài sản thuế thu nhập hoãn lại thuần', rồi mới sang 12(b). Phân biệt gross và net được xác lập từ các dòng đối chiếu.")],
        note="Lookup dòng tổng tài sản trong 12(a), không dùng dòng thuần và không thực hiện phép tính gross/net. Tên mục có 'thuần' không thay đổi row identity mà query hỏi.")
    result["Q033"] = entry("DERIVED", "PERCENT_CHANGE", [
        f"Số dư phải trả ngắn hạn của dòng gộp bảo hiểm xã hội, bảo hiểm y tế và bảo hiểm thất nghiệp tại {date} của FPT hợp nhất, đơn vị VND."
        for date in ["31/12/2025 (đầu kỳ)", "31/03/2026 (cuối kỳ)"]
    ], [basis(F1, 32, "table", 5, "Một dòng duy nhất có label ghép ba loại bảo hiểm và hai cột 31/03/2026, 31/12/2025; không có ba measures riêng để tách units."),
        basis(F1, 32, "text", 2, "Mục 22 các khoản phải trả phải nộp khác, phần ngắn hạn; xác nhận dòng, ngày và đơn vị VND.")],
        note="(Số dư cuối kỳ - số dư đầu kỳ) / số dư đầu kỳ × 100%; đầu kỳ là mẫu số. Nếu đầu kỳ bằng 0, phần trăm không xác định. Chỉ hai operands, không unit cho phần trăm suy ra.")
    result["Q041"] = entry("DERIVED", "DIFFERENCE", [
        f"Số dư phải thu ngắn hạn của dòng gộp lãi dự thu tiền gửi, tiền cho vay tại {date} của FPT hợp nhất, đơn vị VND."
        for date in ["31/12/2024 (đầu kỳ)", "30/06/2025 (cuối kỳ)"]
    ], [basis(F25, 26, "table", 1, "Label lãi dự thu tiền gửi, tiền cho vay là một row duy nhất với hai ngày; không tách lãi tiền gửi và lãi cho vay."),
        basis(F25, 26, "text", 1, "Mục 8 phải thu khác, phần ngắn hạn, có header hai ngày và VND."),
        basis(F25, 26, "text", 2, "Dòng lãi dự thu ghép trong phần ngắn hạn xác nhận row identity.")],
        note="Cuối kỳ - đầu kỳ, đơn vị VND; dương là tăng, âm là giảm. Kết quả chênh lệch không là evidence unit.")
    result["Q046"] = entry("DERIVED", "DIFFERENCE", [
        f"Lưu chuyển tiền thuần từ hoạt động {activity} của FPT công ty mẹ trên báo cáo riêng, cho sáu tháng 01/01/2026-30/06/2026, đơn vị VND (flow trong kỳ, gồm dấu âm/dương)."
        for activity in ["kinh doanh", "đầu tư"]
    ], [basis(F26, 8, "text", 1, "Báo cáo lưu chuyển tiền tệ riêng cho 01/01/2026-30/06/2026; cột lũy kế năm 2026, năm 2025 và đơn vị VND xác định khoảng thời gian."),
        basis(F26, 8, "text", 3, "Dòng mã 20 lưu chuyển tiền thuần từ hoạt động kinh doanh; xác định operand thứ nhất, không dùng lợi nhuận hay cash balance."),
        basis(F26, 8, "text", 4, "Dòng mã 30 lưu chuyển tiền thuần từ hoạt động đầu tư; xác định operand thứ hai trên cùng báo cáo/kỳ.")],
        note="Quy ước trả lời draft: A = kinh doanh, B = đầu tư theo thứ tự query; nêu chênh lệch có dấu A-B. Nếu diễn đạt độ lớn chênh lệch, dùng |A-B| và nói rõ chiều. Source xác định operands/kỳ, không quyết định quy ước dấu. Không thêm unit cho phép trừ.")
    result["Q051"] = entry("DERIVED", "DIFFERENCE", [], [
        basis(F26, 15, "text", 2, "Mục đầu tư nắm giữ đến đáo hạn phần (a) ngắn hạn có tiền gửi có kỳ hạn, ngày 30/06/2026 và 31/12/2025, VND."),
        basis(F26, 15, "text", 3, "Source có 'Các khoản cho vay' trong (a) ngắn hạn và một dòng cùng tên trong (b) dài hạn. Query không giới hạn kỳ hạn hoặc nói tổng cộng."),
        basis(F26, 15, "table", 2, "Row cho vay ngắn hạn riêng không đủ cơ sở loại bỏ dòng cho vay dài hạn khi xác định information requirement.")],
        note="Sau khi chốt phạm vi cho vay: A = tiền gửi có kỳ hạn, B = khoản cho vay đã xác định; dùng A-B, dấu cho biết khoản lớn hơn. Không tạo unit cho phép trừ hoặc kết luận khoản nào lớn hơn.",
        issue="Cần người ra query xác nhận 'các khoản cho vay' là ngắn hạn, dài hạn hay tổng hai loại. Text đã thể hiện hai dòng rõ ràng; PDF không giải quyết được lựa chọn scope mà query chưa nêu. Không tự chọn dòng Gold hoặc cộng hai dòng.")
    result["Q058"] = entry("DERIVED", "DIFFERENCE", [], [
        basis(H25, 21, "text", 1, "Mục cổ phiếu có số lượng đăng ký phát hành và hai dòng 'Cổ phiếu phổ thông' dưới hai parent labels: đã bán ra công chúng và đang lưu hành; đơn vị cổ phiếu, ngày 30/06/2025."),
        basis(H25, 21, "table", 1, "Dòng số lượng cổ phiếu đăng ký phát hành là operand đầu, không phải mệnh giá."),
        basis(H25, 21, "table", 2, "Label cổ phiếu phổ thông riêng không xác định parent role. Hai số bằng nhau ở source không làm hai financial facts trở thành cùng một requirement.")],
        note="Sau khi chốt role của cổ phiếu phổ thông: A = đăng ký phát hành, B = phổ thông thuộc role được chọn, đơn vị cổ phiếu; xét A-B có bằng 0 không và nếu khác 0 thì nêu độ lớn/chiều. Không unit riêng cho kết luận hoặc phép trừ.",
        issue="Cần xác nhận query hỏi cổ phiếu phổ thông đã bán ra công chúng hay đang lưu hành. Không chọn role chỉ vì hai dòng có cùng số liệu hoặc vì Gold định vị một chunk. Text đủ nêu ambiguity; không yêu cầu PDF.")
    for qid, metric, table, operation in [("Q060", "chi phí lãi vay", 1, "COMPARE"), ("Q063", "chi phí khuyến mại", 2, "COMPARE"), ("Q064", "lương và thưởng", 3, "DIFFERENCE")]:
        dates = ["01/01/2026 (đầu kỳ)", "30/06/2026 (cuối kỳ)"] if qid == "Q064" else ["30/06/2026", "01/01/2026"]
        result[qid] = entry("DERIVED" if qid == "Q064" else "COMPARISON", operation, [
            f"Số dư {metric} phải trả ngắn hạn của HPG hợp nhất tại {date}, đơn vị VND; là balance tại ngày, không phải chi phí phát sinh trong kỳ hoặc mức lương cá nhân."
            for date in dates
        ], [basis(H26, 26, "text", 1, f"Mục 14 chi phí phải trả, phần ngắn hạn, header 30/06/2026 và 01/01/2026, VND; dòng '{metric}' là số dư phải trả (stock), không phải expense flow. Lương và thưởng là một dòng gộp."),
            basis(H26, 26, "table", table, "Row riêng xác nhận metric và hai cột ngày; một financial fact cho mỗi ngày, không tách label ghép thành measures không có trong source.")],
            note="Cuối kỳ - đầu kỳ; dương là tăng, âm là giảm, VND. Không thêm unit cho kết quả." if qid == "Q064" else "Trả hai số dư theo đúng thứ tự ngày của query; không yêu cầu thêm phép tính chênh lệch.")
    for qid, doc, scope, citations, perpetual in [
        ("Q070", V1, "VNM riêng Q1/2025", [basis(V1, 20, "text", 1, "Mục 5 hàng tồn kho: cơ sở đo lường, bình quân gia quyền, chi phí đưa hàng về vị trí/trạng thái hiện tại và cấu phần giá gốc thành phẩm/dở dang."), basis(V1, 20, "text", 2, "Tiếp tục mục 5 với định nghĩa giá trị thuần có thể thực hiện và phương pháp kê khai thường xuyên; kết thúc trước mục 6 tài sản cố định. Đây là ranh giới toàn bộ chính sách inventory được hỏi.")], True),
        ("Q084", V26, "VNM hợp nhất Q2/2026", [basis(V26, 28, "text", 3, "Bắt đầu mục 6 hàng tồn kho sau chính sách phải thu; có cơ sở đo lường, bình quân gia quyền, giá gốc đưa hàng về vị trí/trạng thái và phần đầu câu giá gốc thành phẩm/dở dang."), basis(V26, 28, "text", 4, "Nối câu giá gốc với nguyên vật liệu, nhân công trực tiếp, sản xuất chung theo công suất bình thường; định nghĩa giá trị thuần rồi chuyển mục 7 tài sản sinh học. Không có kê khai thường xuyên trong boundary này.")], False),
    ]:
        assertions = [
            "cơ sở đo lường hàng tồn kho theo giá thấp hơn giữa giá gốc và giá trị thuần có thể thực hiện được",
            "phương pháp bình quân gia quyền để xác định giá gốc hàng tồn kho",
            "phạm vi giá gốc hàng tồn kho gồm các chi phí đưa hàng đến địa điểm và trạng thái hiện tại",
            "cấu phần giá gốc thành phẩm và sản phẩm dở dang gồm nguyên vật liệu, nhân công trực tiếp và chi phí sản xuất chung được phân bổ phù hợp" + (" theo mức công suất bình thường" if qid == "Q084" else ""),
            "cách xác định giá trị thuần có thể thực hiện: giá bán ước tính trừ chi phí hoàn thành và chi phí bán hàng ước tính",
        ]
        if perpetual:
            assertions.append("phương pháp kê khai thường xuyên để ghi nhận/kế toán hàng tồn kho")
        result[qid] = entry("NARRATIVE", "SYNTHESIZE", [f"Chính sách hàng tồn kho của {scope}: {assertion}." for assertion in assertions], citations,
            note="Rubric draft bao quát các khía cạnh substantive trong đúng subsection hàng tồn kho. Cấu phần giá gốc thành phẩm/dở dang là một requirement về công thức đầy đủ, không tách mỗi thành phần hoặc mỗi câu thành unit. Không nhập chính sách từ document khác. Human review cần phê duyệt mức atomicity này.")
    result["Q071"] = entry("COMPARISON", "COMPARE", [
        f"Số dư chi phí trả trước ngắn hạn của dòng gộp bảo trì hệ thống và triển khai phần mềm của VNM riêng tại {date}, đơn vị VND."
        for date in ["31/03/2025", "01/01/2025"]
    ], [basis(V1, 35, "text", 3, "Phần (a) chi phí trả trước ngắn hạn có một dòng duy nhất 'Bảo trì hệ thống và triển khai phần mềm', hai ngày và VND."),
        basis(V1, 35, "table", 17, "Row ghép hai hoạt động có hai cột ngày; không tách bảo trì và triển khai thành hai giá trị không được source trình bày riêng.")],
        note="Trả hai số dư của cùng một dòng theo thứ tự ngày được hỏi; không cần unit cho chênh lệch.")
    for qid, doc, scope, date, period, income_period in [
        ("Q074", V1, "riêng", "31/03/2025", "ba tháng kết thúc ngày 31/03/2025", "ba tháng kết thúc ngày 31/03/2025"),
        ("Q082", V25, "hợp nhất", "30/06/2025", "sáu tháng kết thúc ngày 30/06/2025", "quý II và giai đoạn sáu tháng cùng kết thúc ngày 30/06/2025"),
        ("Q089", V26, "hợp nhất", "30/06/2026", "sáu tháng kết thúc ngày 30/06/2026", "quý II và giai đoạn sáu tháng cùng kết thúc ngày 30/06/2026"),
    ]:
        citations = [basis(doc, 5, "text", 1, "Đoạn mở đầu báo cáo soát xét liệt kê báo cáo tình hình tài chính, báo cáo kết quả hoạt động kinh doanh và báo cáo lưu chuyển tiền tệ; xác định tên báo cáo và kỳ. Với Q074, thuyết minh cũng đã nằm trong chunk này."),
            basis(doc, 5, "text", 2, "Q074: tiếp tục thông tin phê duyệt phát hành sau danh sách đã đủ ở chunk trước. Q082/Q089: nối danh sách phạm vi, gồm báo cáo lưu chuyển tiền tệ và thuyết minh. Không lấy nhãn statement_type thay nội dung phạm vi."),
            basis(doc, 6, "text", 1, "Mục kết luận của kiểm toán viên diễn đạt theo dạng không nhận thấy vấn đề khiến BCTC không phản ánh trung thực, hợp lý trên các khía cạnh trọng yếu; không đổi thành ý kiến kiểm toán đảm bảo hợp lý.")]
        if qid != "Q074":
            citations.extend([basis(doc, 6, "text", 2, "Tiếp tục kết luận về chế độ kế toán doanh nghiệp và quy định pháp lý liên quan đến lập/trình bày BCTC."), basis(doc, 5, "text", 4, "Phần cơ sở soát xét phân biệt phạm vi soát xét với kiểm toán; không bày tỏ ý kiến kiểm toán.")])
        result[qid] = entry("SYNTHESIS", "SYNTHESIZE", [
            f"Phạm vi soát xét VNM {scope}: báo cáo tình hình tài chính {scope} tại ngày {date}.",
            f"Phạm vi soát xét VNM {scope}: báo cáo kết quả hoạt động kinh doanh {scope} cho {income_period}.",
            f"Phạm vi soát xét VNM {scope}: báo cáo lưu chuyển tiền tệ {scope} cho {period}.",
            f"Phạm vi soát xét VNM {scope}: các thuyết minh kèm theo báo cáo tài chính {scope} giữa niên độ tương ứng.",
            f"Nội dung kết luận chung của kiểm toán viên về BCTC {scope} VNM giữa niên độ tại {date} và kỳ được soát xét: dạng kết luận soát xét không nhận thấy vấn đề làm BCTC không phản ánh trung thực và hợp lý trên khía cạnh trọng yếu, theo chuẩn mực kế toán Việt Nam, chế độ kế toán doanh nghiệp Việt Nam và quy định pháp lý liên quan." + (" Source Q074 cụ thể nói tình hình tài chính, kết quả kinh doanh và lưu chuyển tiền tệ trước hợp nhất; cần giữ qualifier này khi trình bày kết luận." if qid == "Q074" else ""),
        ], citations, note="Bốn requirements về bốn thành phần BCTC được liệt kê và một requirement về nội dung kết luận. Với Q2, quý II và sáu tháng là hai kỳ của cùng báo cáo kết quả kinh doanh; giữ cả hai trong description, không tạo thêm một statement unit. Thuyết minh là thành phần riêng; các chính sách trong thuyết minh không phải danh sách assertions mới của query này.")
    return result


def validate(records, queries, review, chunks):
    errors = []
    ids = [row["query_id"] for row in records]
    if len(ids) != 18 or len(set(ids)) != 18 or set(ids) != set(EXPECTED) or set(ids) != {r["query_id"] for r in review}:
        errors.append("Expected exactly the 18 unique B1 NEEDS_REVIEW IDs.")
    for row in records:
        qid = row["query_id"]
        if row["query_text"] != queries[qid]["query"]:
            errors.append(f"{qid}: query text changed")
        units = row["required_evidence_units"]
        if [u["unit_id"] for u in units] != [f"U{i}" for i in range(1, len(units) + 1)]:
            errors.append(f"{qid}: nonunique/nonsequential unit IDs")
        if any(u["unit_type"] not in {"NUMERIC_FACT", "NARRATIVE_ASSERTION"} or not u["description"].strip() for u in units):
            errors.append(f"{qid}: invalid unit type/description")
        if row["status"] == "RESOLVED":
            if not units or not row["resolution_basis"] or row["remaining_issue"] is not None:
                errors.append(f"{qid}: incomplete RESOLVED record")
        elif row["status"] == "UNRESOLVED":
            if units or not row["remaining_issue"]:
                errors.append(f"{qid}: incomplete UNRESOLVED record")
        else:
            errors.append(f"{qid}: unknown status")
        for citation in row["resolution_basis"]:
            if citation["chunk_id"] not in chunks or not citation["reason"].strip():
                errors.append(f"{qid}: invalid source citation {citation['chunk_id']}")
        request = row["pdf_request"]
        if row["pdf_needed"]:
            if not request or not request.get("document") or not isinstance(request.get("page"), int):
                errors.append(f"{qid}: missing document/page")
            elif not any(chunks[c["chunk_id"]]["source_file"] == request["document"] and chunks[c["chunk_id"]]["page"] == request["page"] for c in row["resolution_basis"] if c["chunk_id"] in chunks):
                errors.append(f"{qid}: PDF page does not match cited source")
        elif request is not None:
            errors.append(f"{qid}: unnecessary PDF request")
    return errors


def main():
    before = {name: digest(path) for name, path in INPUTS.items()}
    queries = {r["query_id"]: r for r in read_jsonl(INPUTS["queries"])}
    review = read_jsonl(INPUTS["needs_review"])
    gold = {r["query_id"]: r for r in read_jsonl(INPUTS["gold_evidence"])}
    chunks = {r["chunk_id"]: r for r in read_jsonl(INPUTS["chunks"])}
    draft = decisions()
    records = [{"query_id": qid, "query_text": queries[qid]["query"], **draft[qid]} for qid in EXPECTED]
    errors = validate(records, queries, review, chunks)
    after = {name: digest(path) for name, path in INPUTS.items()}
    if before != after:
        errors.append("Authorized source input changed during processing.")
    if errors:
        raise SystemExit("B2A NOT READY\n" + "\n".join(errors))
    summary = {"total": len(records), "resolved": sum(r["status"] == "RESOLVED" for r in records), "unresolved": sum(r["status"] == "UNRESOLVED" for r in records), "pdf_needed": sum(r["pdf_needed"] for r in records), "total_required_units": sum(len(r["required_evidence_units"]) for r in records)}
    manifest = {
        "annotation_stage": "B2A — Resolve ambiguous query requirements",
        "annotation_status": "AI-assisted Gold draft",
        "final_gold": False,
        "inputs": {name: {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256_before": before[name], "sha256_after": after[name]} for name, path in INPUTS.items()},
        "input_files_unchanged": before == after,
        "ranking_or_method_outcome_used": False,
        "experiment_run": False,
        "gold_relevance_usage": "Source locator only; empty Gold lists do not imply missing source evidence.",
        "queries_with_empty_gold_locator": [q for q in EXPECTED if not gold.get(q, {}).get("gold_evidence")],
        "validation": {"automated_schema_and_input_checks": "PASS", "errors": [], "semantic_review": "AI-assisted manual source review, not an automated proof; pending human approval", "manual_checks": ["Operands only: calculations and inferred conclusions are not units.", "Context constraints qualify facts; no standalone provenance-field units.", "Narrative/list boundaries and combined rows have explicit source justifications.", "Stock/flow and gross/net distinctions use source sections and rows.", "Uncertain scopes remain unresolved; no forced resolution."]},
        "source_chunks_used": sorted({c["chunk_id"] for r in records for c in r["resolution_basis"]}),
        "ready_status": "B2A READY FOR HUMAN REVIEW",
    }
    report = ["# B2A — Resolve ambiguous query requirements", "", "AI-assisted Gold draft — chưa phải final Gold. Đây là annotation methodology; không chạy experiment hoặc dùng ranking/method outcome.", "", f"Kết quả: {summary['resolved']} RESOLVED, {summary['unresolved']} UNRESOLVED, {summary['pdf_needed']} yêu cầu PDF, {summary['total_required_units']} units draft. Cả bốn input giữ nguyên SHA-256.", "", "| Query | Units | Operation | Status | PDF needed |", "|---|---:|---|---|---|"]
    report.extend(f"| {r['query_id']} | {len(r['required_evidence_units'])} | {r['final_answer_operation']} | {r['status']} | {'Yes' if r['pdf_needed'] else 'No'} |" for r in records)
    report.extend(["", "## UNRESOLVED queries", ""])
    report.extend(f"- {r['query_id']}: {r['remaining_issue']}" for r in records if r["status"] == "UNRESOLVED")
    report.extend(["", "## PDF checks required", "", "- Q007: FPT_Baocaotaichinh_Q2_2025_Hopnhat.pdf, trang vật lý 22 (source page=22). Cần ảnh toàn trang có bảng và header nhiều tầng. Xác minh các cột bộ phận, loại trừ, tổng hợp nhất và dòng tài sản 30/06/2025 trước khi chốt units.", "- Q051/Q058 cần clarification của người ra query, không cần PDF chỉ để lựa chọn một nghĩa mà query chưa quy định.", "", "## Narrative-boundary decisions", "", "- Q004: đủ năm điều kiện bán hàng (a)-(e); dừng trước mục dịch vụ. Lời dẫn không là unit thứ sáu.", "- Q008: đủ bốn điều kiện dịch vụ (a)-(d); không nhập lời dẫn thành unit lặp. Quy tắc giao dịch nhiều kỳ ngoài danh sách điều kiện là lựa chọn boundary draft cần human review.", "- Q070: sáu khía cạnh substantive của mục hàng tồn kho, gồm kê khai thường xuyên thực sự có trong source; dừng trước tài sản cố định.", "- Q084: năm khía cạnh substantive của mục hàng tồn kho; không nhập kê khai thường xuyên từ Q070. Câu giá gốc nối giữa hai chunks, dừng trước tài sản sinh học.", "- Q070/Q084: thành phần giá gốc sản phẩm và sản phẩm dở dang được giữ thành một requirement về công thức đầy đủ; reviewer cần phê duyệt atomicity, không chia theo số câu.", "- Q074/Q082/Q089: bốn thành phần báo cáo trong phạm vi + một kết luận soát xét, tổng năm units/query. Quý II và sáu tháng của cùng báo cáo kết quả kinh doanh được giữ đầy đủ như temporal qualifiers của một scope requirement. Không gọi kết luận soát xét là ý kiến kiểm toán.", "", "## Aggregation decisions", "", "- Q033: ba loại bảo hiểm là một dòng gộp ở mỗi ngày → hai operands, không sáu units.", "- Q041: lãi dự thu tiền gửi, tiền cho vay là một dòng gộp ở mỗi ngày → hai operands.", "- Q064: lương và thưởng là một dòng số dư phải trả ngắn hạn ở mỗi ngày → hai operands, không expense flow hay mức lương cá nhân.", "- Q071: bảo trì hệ thống và triển khai phần mềm là một dòng trả trước ngắn hạn ở mỗi ngày → hai facts.", "- Q051: không tự cộng khoản cho vay ngắn hạn và dài hạn, cũng không chọn một dòng bằng Gold locator.", "", "## Other source-grounded decisions", "", "- Q020: chọn gross theo đúng row 'Tổng tài sản thuế thu nhập hoãn lại' trong 12(a); phân biệt với dòng 'Tài sản thuế thu nhập hoãn lại thuần'. Không dựa riêng tên mục.", "- Q060/Q063/Q064: mục chi phí phải trả và header ngày xác lập stock tại ngày, không flow trong kỳ.", "- Q033: phần trăm dùng đầu kỳ làm baseline; Q041/Q064 dùng cuối kỳ trừ đầu kỳ.", "- Q046: hai flow H1/2026; quy ước dấu A-B là convention draft, không claim source quy định phép trừ. Có thể trình bày độ lớn |A-B| kèm chiều, không thay đổi units.", "- Q004/Q007/Q046 được kiểm tra corpus dù Gold locator rỗng.", "", "## Validation", "", "PASS: đủ 18 IDs, không trùng, query text nguyên văn, units và citations hợp lệ, trạng thái/remaining_issue/PDF nhất quán, bốn input bất biến. Kiểm tra semantic là AI-assisted source review và cần human approval; validator không chứng minh độc lập tính đúng của Gold.", "", "Chi tiết từng unit, chunk_id và lý do ở b2_review_resolution.jsonl; hash input và phạm vi kiểm tra ở b2_review_manifest.json. RESOLVED chỉ là xử lý ambiguity trong draft, không phải Gold đã được phê duyệt. Các record UNRESOLVED giữ units rỗng.", "", "B2A READY FOR HUMAN REVIEW", ""])
    if OUT.exists():
        raise SystemExit(f"Refusing to overwrite existing output directory: {OUT}")
    OUT.mkdir(parents=True)
    with (OUT / "b2_review_resolution.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    for name, value in [("b2_review_summary.json", summary), ("b2_review_manifest.json", manifest)]:
        with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    with (OUT / "b2_review_report.md").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(report))
    saved = read_jsonl(OUT / "b2_review_resolution.jsonl")
    assert saved == records
    assert not validate(saved, queries, review, chunks)
    assert {name: digest(path) for name, path in INPUTS.items()} == before
    print(json.dumps(summary, ensure_ascii=False))
    print(f"Output: {OUT}")
    print("B2A READY FOR HUMAN REVIEW")


if __name__ == "__main__":
    main()
