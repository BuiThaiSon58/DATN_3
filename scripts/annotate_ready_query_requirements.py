"""Materialize explicit source-reviewed requirements for the 69 READY queries.

This is an AI-assisted annotation draft, not a retrieval/evaluation pipeline.
Only the authorized query/audit/corpus/Gold-locator/frozen-example files are
parsed. Existing outputs are never overwritten. No candidate support labels.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/output/rq2/ready_query_requirements/v1"
FROZEN = ROOT / "data/output/rq2/b2a_review_20261009"
INPUTS = {
    "canonical_queries": ROOT / "data/queries/queries.jsonl",
    "semantic_audit": ROOT / "data/output/rq2/query_audit_b1_20261009/query_audit.jsonl",
    "chunks": ROOT / "data/chunks/chunks.jsonl",
    "gold_evidence_locator": ROOT / "data/gold/rq1/gold_evidence.jsonl",
    "frozen_resolution": FROZEN / "b2_review_resolution_v3.jsonl",
    "frozen_manifest": FROZEN / "b2_review_manifest_v3.json",
    "frozen_report": FROZEN / "b2_review_report_v3.md",
    "exclusions": FROZEN / "rq2_exclusions.jsonl",
}
OPERATIONS = {"LOOKUP", "COMPARE", "DIFFERENCE", "PERCENT_CHANGE", "RATIO", "ENUMERATE", "SYNTHESIZE"}
ESCALATION_TYPES = {"AMBIGUOUS_QUERY_SEMANTICS", "PDF_LAYOUT_REQUIRED", "SOURCE_BOUNDARY_UNCLEAR", "AGGREGATION_SCOPE_UNCLEAR", "TEMPORAL_ROLE_UNCLEAR", "FINANCIAL_ROLE_UNCLEAR", "OTHER_REQUIRES_HUMAN_REVIEW"}
F1 = "FPT_Baocaotaichinh_Q1_2026_Hopnhat"
F25 = "FPT_Baocaotaichinh_Q2_2025_Hopnhat"
F26 = "FPT_Baocaotaichinh_Q2_2026_Congtyme"
H25 = "HPG_Baocaotaichinh_Q2_2025_Congtyme"
H26 = "HPG_Baocaotaichinh_Q2_2026_Hopnhat"
V1 = "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme"
V25 = "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat"
V26 = "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat"
SCOPES = {F1: "FPT hợp nhất Q1/2026", F25: "FPT hợp nhất Q2/2025", F26: "FPT công ty mẹ, báo cáo riêng Q2/2026", H25: "HPG công ty mẹ, báo cáo riêng Q2/2025", H26: "HPG hợp nhất Q2/2026", V1: "VNM riêng giữa niên độ Q1/2025", V25: "VNM hợp nhất giữa niên độ Q2/2025", V26: "VNM hợp nhất giữa niên độ Q2/2026"}
Q126 = "Q1/2026 (01/01/2026–31/03/2026)"
Q125 = "Q1/2025 (01/01/2025–31/03/2025)"
Q124 = "Q1/2024 (01/01/2024–31/03/2024)"
Q226 = "Q2/2026 (01/04/2026–30/06/2026)"
Q225 = "Q2/2025 (01/04/2025–30/06/2025)"
Q224 = "Q2/2024 (01/04/2024–30/06/2024)"
H126 = "sáu tháng đầu năm 2026 (01/01/2026–30/06/2026)"
H125 = "sáu tháng đầu năm 2025 (01/01/2025–30/06/2025)"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def ref(doc, page, kind, number):
    return f"{doc}_p{page:04d}_{kind}_{number:03d}"


def t(doc, page, number):
    return ref(doc, page, "text", number)


def b(doc, page, number):
    return ref(doc, page, "table", number)


def specifications():
    """Human-readable declarative decisions, grounded in inspected source text."""
    specs = {}

    def facts(qid, doc, metric, periods, refs, boundary, unit="VND", priority=None, note=None):
        specs[qid] = {"doc": doc, "units": [("NUMERIC_FACT", f"{metric} {period} của {SCOPES[doc]}, đơn vị {unit}.") for period in periods], "refs": refs, "boundary": boundary, "priority": priority, "note": note}

    facts("Q001", F1, "Giá trị ghi sổ hàng tồn kho trên báo cáo tình hình tài chính (chỉ tiêu tổng hợp mã 140, sau dự phòng; không phải giá gốc mã 141)", ["tại ngày 31/03/2026"], [b(F1,3,12),t(F1,3,1),t(F1,3,2),t(F1,3,3)], "Header ngày và VND, dòng tổng hợp IV/mã 140 và chi tiết 141/142 xác định balance trình bày sau dự phòng. Chọn reported carrying amount theo cấu trúc báo cáo, không thêm giá gốc/dự phòng thành requirements.", priority="HIGH")
    facts("Q002", F1, "Lợi nhuận gộp về bán hàng và cung cấp dịch vụ trên báo cáo kết quả kinh doanh", ["trong " + Q126], [b(F1,7,5),t(F1,7,1),t(F1,7,2)], "Dòng lợi nhuận gộp mã 20; header QUÝ I và năm 2026 xác định flow quý, không số dư hoặc một unit cho từng hoạt động bán hàng/dịch vụ.")
    facts("Q003", F1, "Lưu chuyển tiền thuần từ hoạt động đầu tư trên báo cáo lưu chuyển tiền tệ", ["trong " + Q126], [t(F1,9,1),t(F1,9,4)], "Dòng mã 30 là net investing cash flow; header lũy kế Q1 kết thúc 31/03/2026 xác định khoảng ba tháng. Tìm corpus dù Gold locator rỗng.")
    facts("Q005", F25, "Lợi nhuận sau thuế thu nhập doanh nghiệp toàn Tập đoàn trên báo cáo kết quả kinh doanh (mã 60, không riêng cổ đông công ty mẹ)", ["trong " + Q225], [b(F25,8,19),t(F25,8,2),t(F25,8,3),t(F25,8,4)], "Label lợi nhuận sau thuế và mã 60 nối với cột QUÝ II năm 2025; phần lũy kế sáu tháng là cột khác. Không dùng số làm tròn trong giải trình để thay fact báo cáo.", priority="HIGH")
    facts("Q006", F25, "Lưu chuyển tiền thuần từ hoạt động kinh doanh trên báo cáo lưu chuyển tiền tệ", ["trong " + H125], [t(F25,10,1),t(F25,10,3)], "Header 01/01–30/06/2025, VND và dòng mã 20 xác định net operating cash flow lũy kế sáu tháng, không flow riêng Q2.")
    for qid, metric, periods, table, body in [
        ("Q009", "Lợi nhuận sau thuế thu nhập doanh nghiệp trên báo cáo kết quả kinh doanh (mã 60)", ["trong " + Q226], 16, 3),
        ("Q010", "Tổng lợi nhuận kế toán trước thuế trên báo cáo kết quả kinh doanh (mã 50)", ["trong " + H126], 14, 3),
        ("Q011", "Doanh thu hoạt động tài chính trên báo cáo kết quả kinh doanh", ["trong " + Q226], 5, 2),
        ("Q012", "Chi phí quản lý doanh nghiệp trên báo cáo kết quả kinh doanh", ["trong " + H126], 9, 2),
    ]:
        facts(qid, F26, metric, periods, [b(F26,6,table),t(F26,6,1),t(F26,6,body)], "Dòng metric được định danh trên báo cáo riêng; header phân biệt Quý 2 với lũy kế và năm hiện hành/so sánh. Requirement dùng đúng khoảng thời gian được hỏi, không hiểu năm-only parsed header là full-year flow.")
    facts("Q013", H25, "Số dư chi phí xây dựng cơ bản dở dang trên bảng cân đối kế toán (mã 242)", ["tại ngày 30/06/2025"], [b(H25,3,13),t(H25,3,1),t(H25,3,2)], "Dòng mã 242 thuộc tài sản dở dang dài hạn và header ngày xác định stock, không tổng vốn đầu tư hoặc chi phí phát sinh trong kỳ.")
    facts("Q014", H25, "Doanh thu cung cấp dịch vụ trong thuyết minh kết quả kinh doanh", ["trong " + Q225], [b(H25,22,1),t(H25,22,1)], "Thuyết minh VI.1 có dòng doanh thu cung cấp dịch vụ, header Quý II 2025/2024 và VND; chỉ hỏi dòng dịch vụ, không các điều kiện ghi nhận doanh thu.")
    facts("Q015", H25, "Số dư chi phí trả trước dài hạn trên bảng cân đối kế toán (mã 261)", ["tại ngày 30/06/2025"], [b(H25,3,17),t(H25,3,1),t(H25,3,3)], "Mã 261 chi phí trả trước dài hạn và ngày 30/06/2025 xác định balance dài hạn, không chi phí phân bổ trong kỳ.")
    facts("Q016", H26, "Tiền thu từ đi vay trên báo cáo lưu chuyển tiền tệ (mã 33)", ["trong " + H126], [t(H26,8,1)], "Header sáu tháng 01/01–30/06/2026, VND và dòng tiền thu đi vay mã 33 xác định cash inflow; không vay outstanding hoặc net financing flow.")
    facts("Q017", H26, "Tổng doanh thu bán hàng và cung cấp dịch vụ trước các khoản giảm trừ, dòng Cộng trong thuyết minh VII.1", ["trong " + Q226], [t(H26,31,1),t(H26,6,1),t(H26,6,2),t(H26,6,3)], "Query hỏi tổng doanh thu ở thuyết minh; section VII.1 và dòng Cộng xác định gross total gồm các nhóm nguồn doanh thu, không doanh thu thuần sau giảm trừ. Source chỉ cần một aggregate fact, không từng thành phần.", priority="HIGH", note="Dòng Cộng OCR trong thuyết minh không khớp cách ghi số gross revenue ở trang 6. Không chuẩn hóa/đoán giá trị; row/quarter identity vẫn rõ để định nghĩa requirement. Reviewer cần kiểm tra số nguồn nếu dùng làm answer key sau này.")
    facts("Q018", H26, "Lợi nhuận sau thuế toàn Tập đoàn trong thuyết minh giải trình biến động kết quả kinh doanh", ["trong " + Q226], [t(H26,37,1)], "Đoạn thuyết minh trực tiếp nêu lợi nhuận sau thuế toàn Tập đoàn Quý II/2026, đơn vị tỷ đồng; không riêng cổ đông công ty mẹ và không lợi nhuận lũy kế sáu tháng.", unit="tỷ đồng", priority="MEDIUM", note="Requirement dùng scale của đoạn thuyết minh (số làm tròn tỷ đồng); không thêm requirement cho độ chính xác từ báo cáo khác.")
    facts("Q019", V25, "Tiền chi mua tài sản cố định và tài sản dài hạn khác trên báo cáo lưu chuyển tiền tệ (mã 21, một dòng gộp)", ["trong " + H125], [b(V25,13,1),t(V25,13,1)], "Một dòng cash outflow mã 21 gộp hai loại tài sản; header giai đoạn sáu tháng kết thúc ngày 30/6/2025, không point-in-time dù table chunk ghi ngày-only.", priority="HIGH")
    facts("Q021", V26, "Chi phí vận chuyển thuộc mục 5 Chi phí bán hàng trong thuyết minh", ["trong " + H126], [b(V26,63,10),t(V26,63,2)], "Mục 5, dòng chi phí vận chuyển và header 'Giai đoạn sáu tháng kết thúc ngày' xác định selling-expense flow; không số dư phải trả/chi phí vận chuyển trong inventory cost.")
    facts("Q022", V26, "Lợi nhuận kế toán trước thuế trong thuyết minh đối chiếu thuế suất thực tế", ["trong " + H126], [b(V26,66,1),t(V26,66,1)], "Mục đối chiếu thuế suất có đúng dòng lợi nhuận kế toán trước thuế và header sáu tháng 2026/2025; không after-tax profit hoặc balance tại ngày.")
    facts("Q025", F1, "Tổng các khoản phải thu ngắn hạn trên báo cáo tình hình tài chính (mã 130)", ["tại ngày 31/03/2026", "tại ngày 31/12/2025 (đầu kỳ)"], [b(F1,3,7),t(F1,3,1),t(F1,3,2)], "Mã 130 là total short-term receivables sau dự phòng, không chỉ phải thu khách hàng; hai cột ngày xác định hai operands.")
    facts("Q026", F1, "Tổng cộng tài sản trên báo cáo tình hình tài chính (mã 280)", ["tại ngày 31/12/2025 (đầu kỳ)", "tại ngày 31/03/2026 (cuối kỳ)"], [t(F1,4,1),t(F1,4,4)], "Dòng tổng cộng tài sản mã 280 và hai ngày; lấy trực tiếp tổng, không biến từng nhóm tài sản hoặc phần trăm suy ra thành units. Gold locator rỗng không ngăn kiểm tra corpus.")
    facts("Q027", F1, "Chi phí bán hàng trên báo cáo kết quả kinh doanh", ["trong " + Q126], [b(F1,7,9),t(F1,7,1),t(F1,7,2)], "Dòng chi phí bán hàng, header Quý I 2026 và VND xác định expense flow quý, không accrued balance.")
    facts("Q028", F1, "Doanh thu hoạt động tài chính trên báo cáo kết quả kinh doanh", ["trong " + Q126, "trong " + Q125 + " (kỳ so sánh)"], [t(F1,7,1),t(F1,7,2)], "Cùng dòng doanh thu tài chính ở hai cột năm của nhóm QUÝ I; hai flows Q1 hiện hành/so sánh, không hai ngày hoặc hai đơn vị.")
    facts("Q029", F1, "Lợi nhuận sau thuế thu nhập doanh nghiệp toàn Tập đoàn (mã 60, không riêng cổ đông công ty mẹ)", ["trong " + Q126], [t(F1,7,1),t(F1,7,4),t(F1,7,1)], "Định nghĩa margin cần PAT toàn Tập đoàn và net sales trong cùng quý. Trang 7 có dòng net sales mã 10 và PAT mã 60; không dùng số làm tròn/biến động trong giải trình.")
    specs["Q029"]["units"].append(("NUMERIC_FACT", f"Doanh thu thuần về bán hàng và cung cấp dịch vụ (mã 10, sau giảm trừ) trong {Q126} của {SCOPES[F1]}, đơn vị VND."))
    facts("Q030", F1, "Tiền và các khoản tương đương tiền cuối kỳ trên báo cáo lưu chuyển tiền tệ (mã 70)", ["tại ngày 31/03/2026", "tại ngày 31/03/2025 (cuối kỳ so sánh, không đầu năm 2026)"], [t(F1,10,1),t(F1,10,2)], "Header dòng tiền Q1 hiện hành/so sánh và dòng cuối kỳ mã 70 xác định hai closing balances; không dòng tiền đầu kỳ mã 60.", priority="HIGH", note="OCR giá trị cuối kỳ 2026 bị đứt một số chữ số; metric và association hai cột năm với hai ngày cuối Q1 vẫn rõ. Draft chỉ định nghĩa financial requirements, không khôi phục/chứng nhận số tiền OCR làm answer key.")
    facts("Q032", F1, "Số dư kinh phí công đoàn phải trả ngắn hạn", ["tại ngày 31/12/2025 (đầu kỳ)", "tại ngày 31/03/2026 (cuối kỳ)"], [b(F1,32,4)], "Row kinh phí công đoàn dưới (a) Ngắn hạn, hai cột ngày và VND; hai balances của cùng metric, không chi phí trích trong kỳ.")
    facts("Q034", F25, "Tiền và các khoản tương đương tiền trên báo cáo tình hình tài chính (mã 110, dòng tổng hợp)", ["tại ngày 30/06/2025"], [b(F25,4,2),t(F25,4,1)], "Mã 110 là dòng tổng tiền và tương đương tiền, khác hai dòng thành phần; query chỉ hỏi aggregate balance tại ngày.")
    facts("Q035", F25, "Tổng cộng tài sản trên báo cáo tình hình tài chính (mã 270)", ["tại ngày 31/12/2024 (đầu kỳ)", "tại ngày 30/06/2025 (cuối kỳ)"], [t(F25,5,1),t(F25,5,4)], "Header hai ngày và dòng tổng cộng tài sản xác định hai operands cho thay đổi phần trăm; không units cho phép cộng tài sản ngắn/dài hạn.")
    facts("Q036", F25, "Chi phí bán hàng trên báo cáo kết quả kinh doanh (mã 25)", ["trong " + Q225], [b(F25,8,10),t(F25,8,1),t(F25,8,2),t(F25,8,3)], "Danh sách label có chi phí bán hàng; mã 25 ở block QUÝ II năm 2025/2024 nối đúng dòng. Không chọn cột lũy kế sáu tháng.", priority="HIGH")
    facts("Q037", F25, "Giá vốn hàng bán trên báo cáo kết quả kinh doanh (mã 11)", ["trong " + Q224 + " (baseline)", "trong " + Q225], [b(F25,8,4),t(F25,8,1),t(F25,8,2)], "Dòng giá vốn mã 11 và header QUÝ II xác định current/prior-quarter operands, không lũy kế hoặc balance tại ngày.", priority="HIGH")
    facts("Q038", F25, "Lưu chuyển tiền thuần từ hoạt động tài chính trên báo cáo lưu chuyển tiền tệ (mã 40)", ["trong " + H125], [t(F25,11,1),t(F25,11,2)], "Dòng subtotal mã 40 và header lũy kế sáu tháng xác định financing cash flow, khác net cash flow toàn kỳ mã 50.")
    facts("Q039", F25, "Số dư thuế giá trị gia tăng phải thu Nhà nước trong thuyết minh thuế", ["tại ngày 30/06/2025"], [b(F25,32,1),t(F25,32,2),t(F25,32,3)], "Header 30/6/2025–31/12/2024 và parent label 'Thuế và các khoản phải thu Nhà nước' xác định VAT receivable; không dòng VAT payable hoặc bảng phát sinh thuế trong kỳ.", priority="HIGH")
    facts("Q040", F25, "Số dư chi phí phải trả ngắn hạn của dòng trích trước giá vốn các dự án tích hợp hệ thống", ["tại ngày 30/06/2025", "tại ngày 31/12/2024"], [b(F25,33,1),t(F25,33,1)], "Mục 20 chi phí phải trả ngắn hạn và hai cột ngày xác định accrued stock của một dòng, không expense flow hoặc tổng mọi chi phí phải trả.")
    facts("Q042", F26, "Giá trị ghi sổ hàng tồn kho trên báo cáo tình hình tài chính (chỉ tiêu tổng hợp mã 140)", ["tại ngày 30/06/2026", "tại ngày 31/12/2025 (đầu kỳ)"], [b(F26,4,11),t(F26,4,1),t(F26,4,2)], "Dòng IV mã 140 xác định reported inventory balance; chọn financial role theo cấu trúc báo cáo chứ không vì dòng 141 cùng số liệu.", priority="HIGH")
    facts("Q043", F26, "Tổng tài sản ngắn hạn trên báo cáo tình hình tài chính (mã 100, numerator)", ["tại ngày 30/06/2026"], [t(F26,4,1),t(F26,5,1)], "Dòng tài sản ngắn hạn mã 100 và nợ ngắn hạn mã 310 cùng ngày; ratio chỉ cần hai aggregate balances, không từng dòng cấu phần.")
    specs["Q043"]["units"].append(("NUMERIC_FACT", f"Tổng nợ ngắn hạn trên báo cáo tình hình tài chính (mã 310, denominator) tại ngày 30/06/2026 của {SCOPES[F26]}, đơn vị VND."))
    facts("Q044", F26, "Doanh thu hoạt động tài chính trên báo cáo kết quả kinh doanh", ["trong " + Q226, "trong " + Q225 + " (kỳ so sánh)"], [b(F26,6,5),t(F26,6,1),t(F26,6,2)], "Dòng doanh thu tài chính và header Quý 2 năm 2026/2025 cung cấp đúng hai operands. Gold locator giải trình chỉ có một giá trị làm tròn nên mở rộng sang báo cáo cùng document; không suy đủ từ Gold locator.")
    facts("Q045", F26, "Lợi nhuận sau thuế thu nhập doanh nghiệp trên báo cáo kết quả kinh doanh (mã 60, numerator)", ["trong " + Q226], [t(F26,6,1),t(F26,6,3),b(F26,6,16)], "Dòng PAT mã 60 và net sales mã 10 cùng nhóm Quý 2 năm 2026; numerator và denominator là hai facts, margin là derived result.")
    specs["Q045"]["units"].append(("NUMERIC_FACT", f"Doanh thu thuần về bán hàng và cung cấp dịch vụ (mã 10, sau giảm trừ, denominator) trong {Q226} của {SCOPES[F26]}, đơn vị VND."))
    facts("Q047", F26, "Số dư tiền gửi có kỳ hạn thuộc đầu tư nắm giữ đến ngày đáo hạn ngắn hạn", ["tại ngày 30/06/2026"], [b(F26,15,1),t(F26,15,2)], "Section 2(a) ngắn hạn và row tiền gửi có kỳ hạn xác định đúng investment balance, không tương đương tiền kỳ hạn gốc không quá ba tháng ở section 1.")
    facts("Q048", F26, "Số dư kinh phí công đoàn phải trả ngắn hạn", ["tại ngày 30/06/2026", "tại ngày 31/12/2025"], [b(F26,21,1),t(F26,21,2)], "Section 12 phải trả ngắn hạn khác và hai ngày xác định hai balances, không flow trích kinh phí công đoàn.")
    facts("Q049", F26, "Số dư khoản cho Công ty TNHH Đầu tư FPT vay trong bảng số dư bên liên quan", ["tại ngày 31/12/2025 (đầu kỳ)", "tại ngày 30/06/2026 (cuối kỳ)"], [b(F26,26,1),t(F26,26,1)], "Parent label số dư các khoản cho vay và entity Công ty TNHH Đầu tư FPT xác định khoản phải thu cho vay cụ thể, khác FPT Digital/Smart Cloud và số dư đi vay.")
    facts("Q052", H25, "Tiền và các khoản tương đương tiền trên báo cáo tình hình tài chính (mã 110, tổng hợp)", ["tại ngày 30/06/2025"], [b(H25,2,2),t(H25,2,1)], "Mã 110 và header ngày, VND xác định aggregate cash balance, không chỉ tiền gửi ngân hàng hay một cấu phần.")
    facts("Q053", H25, "Giá vốn hàng bán trên báo cáo kết quả kinh doanh (mã 11)", ["trong " + Q224 + " (baseline)", "trong " + Q225], [b(H25,5,3),t(H25,5,1),t(H25,5,2)], "Label giá vốn và mã 11 trong block cột Quý II 2025/2024 xác định hai flows; không cột sáu tháng.")
    facts("Q054", H25, "Lợi nhuận sau thuế thu nhập doanh nghiệp trên báo cáo kết quả kinh doanh (mã 60, numerator)", ["trong " + Q225], [t(H25,5,1),t(H25,5,2),t(H25,5,3),b(H25,5,2)], "Label/formula mã 60 nối rõ dòng PAT ở numeric block; mã 10 xác định net sales; header cột Quý II 2025/2024 riêng sáu tháng. Không dùng lợi nhuận trước thuế thay PAT dù số hiện tại bằng nhau.", priority="HIGH")
    specs["Q054"]["units"].append(("NUMERIC_FACT", f"Doanh thu thuần về bán hàng và cung cấp dịch vụ trên báo cáo kết quả kinh doanh (mã 10, denominator) trong {Q225} của {SCOPES[H25]}, đơn vị VND."))
    facts("Q055", H25, "Số dư tiền gửi ngân hàng trong thuyết minh tiền", ["tại ngày 30/06/2025", "tại ngày 01/01/2025"], [b(H25,12,2),t(H25,12,2)], "Dòng tiền gửi ngân hàng thuộc mục V.1 Tiền; hai ngày, đơn vị VND. Không thay bằng tiền gửi có kỳ hạn trong investments hoặc tổng tiền/tương đương tiền.")
    facts("Q056", H25, "Số dư các khoản tương đương tiền trong thuyết minh tiền", ["tại ngày 01/01/2025 (đầu kỳ)", "tại ngày 30/06/2025 (cuối kỳ)"], [b(H25,12,3),t(H25,12,2),t(H25,12,3)], "Mục V.1 có dòng tương đương tiền nối sang chunk tiếp theo; hai ngày kế thừa header section, không dùng dòng tổng cash.")
    facts("Q057", H25, "Số lượng cổ phiếu đăng ký phát hành trong thuyết minh cổ phiếu", ["tại ngày 01/01/2025 (đầu kỳ)", "tại ngày 30/06/2025 (cuối kỳ)"], [b(H25,21,1),t(H25,21,1)], "Role đăng ký phát hành được query nêu rõ và source có dòng riêng; hai ngày và đơn vị cổ phiếu. Không dùng issued/sold hay outstanding chỉ vì bằng số.", unit="cổ phiếu", priority="HIGH")
    facts("Q059", H26, "Số dư quỹ khen thưởng, phúc lợi trong thuyết minh các quỹ doanh nghiệp (một dòng gộp)", ["tại ngày 30/06/2026"], [b(H26,30,4),t(H26,30,2)], "Mục 18 các quỹ, một row ghép khen thưởng/phúc lợi với hai ngày; chỉ hỏi một aggregate balance, không tách thành hai quỹ có giá trị riêng không trình bày.", priority="HIGH")
    facts("Q061", H26, "Số dư chi phí xây dựng cơ bản dở dang của dự án KLT/KLIT Gang thép Dung Quất", ["tại ngày 01/01/2026 (đầu kỳ)", "tại ngày 30/06/2026 (cuối kỳ)"], [b(H26,20,1),t(H26,20,2)], "Bảng chi tiết XDCB dở dang có đúng dự án Dung Quất và hai cột ngày; đây là project stock, không tổng XDCB hoặc mức tăng phát sinh trong kỳ.")
    facts("Q066", V1, "Giá trị ghi sổ hàng tồn kho trên báo cáo tình hình tài chính (chỉ tiêu tổng hợp mã 140, sau dự phòng)", ["tại ngày 31/03/2025", "tại ngày 01/01/2025 (đầu kỳ)"], [t(V1,7,1),t(V1,7,2)], "Cấu trúc mã 140 tổng hợp, 141 giá gốc và 149 dự phòng phân biệt carrying balance; header ngày xác định hai stock facts. Không thêm gross/provision requirements.", priority="HIGH")
    facts("Q067", V1, "Tổng tài sản ngắn hạn trên báo cáo tình hình tài chính (mã 100, numerator)", ["tại ngày 31/03/2025"], [t(V1,7,1),t(V1,9,1)], "Mã 100 và mã 310 nợ ngắn hạn trên hai trang cùng báo cáo, header 31/3/2025; ratio dùng totals, không từng cấu phần.")
    specs["Q067"]["units"].append(("NUMERIC_FACT", f"Tổng nợ ngắn hạn trên báo cáo tình hình tài chính (mã 310, denominator) tại ngày 31/03/2025 của {SCOPES[V1]}, đơn vị VND."))
    facts("Q068", V1, "Giá vốn hàng bán và dịch vụ cung cấp trên báo cáo kết quả kinh doanh (một dòng mã 11)", ["trong " + Q124 + " (baseline)", "trong " + Q125], [b(V1,10,3),t(V1,10,1)], "Header giai đoạn ba tháng kết thúc 31/3/2025 và 31/3/2024 xác định flows quý; một row ghép hàng bán/dịch vụ, không hai measures hoặc hai point-in-time values.")
    facts("Q069", V1, "Tiền và các khoản tương đương tiền cuối kỳ trên báo cáo lưu chuyển tiền tệ (mã 70)", ["tại ngày 31/03/2025", "tại ngày 31/03/2024 (cuối kỳ so sánh)"], [t(V1,12,1),t(V1,12,2)], "Header hai kỳ ba tháng và dòng closing cash mã 70 xác định hai balances cuối Q1; ngày so sánh không phải ngày 01/01/2025.")
    facts("Q072", V1, "Số dư chi phí thuê hoạt động trả trước ngắn hạn trong thuyết minh chi phí trả trước", ["tại ngày 01/01/2025 (đầu kỳ)", "tại ngày 31/03/2025 (cuối kỳ)"], [t(V1,35,2),t(V1,35,3),t(V1,36,1)], "Mục 10(a) có row Thuê hoạt động, header hai ngày; kiểm tra phần dài hạn 10(b) không có dòng riêng cùng tên (chi phí đất/công cụ/khác không tự đồng nhất với thuê hoạt động). Hai balances, không tiền thuê trả trong kỳ.", note="Boundary là dòng Thuê hoạt động được source trình bày riêng ở phần ngắn hạn; không suy thêm thuê dài hạn từ chi phí đất hoặc chi phí khác.")
    facts("Q075", V25, "Giá trị ghi sổ hàng tồn kho trên báo cáo tình hình tài chính (chỉ tiêu tổng hợp mã 140, sau dự phòng)", ["tại ngày 30/06/2025", "tại ngày 01/01/2025 (đầu kỳ)"], [t(V25,7,1),t(V25,7,2),t(V25,7,3)], "Mã 140 inventory carrying amount phân biệt mã 141 gross và 149 allowance; header hai ngày xác định hai balance requirements.", priority="HIGH")
    facts("Q076", V25, "Tổng tài sản trên báo cáo tình hình tài chính (mã 270)", ["tại ngày 01/01/2025 (đầu kỳ)", "tại ngày 30/06/2025 (cuối kỳ)"], [t(V25,8,1),t(V25,8,4)], "Dòng tổng tài sản mã 270 và hai cột ngày cung cấp hai operands; không một requirement mới cho percent change.")
    facts("Q077", V25, "Chi phí bán hàng trên báo cáo kết quả kinh doanh (mã 25)", ["trong " + Q225], [b(V25,10,8),t(V25,10,1),t(V25,10,3)], "Header Quý II kết thúc ngày và giai đoạn sáu tháng là hai nhóm cột khác nhau; mã 25 thuộc cột Quý II/2025, không point-in-time dù table chunk có date-only headers.", priority="HIGH")
    facts("Q078", V25, "Doanh thu hoạt động tài chính trên báo cáo kết quả kinh doanh (mã 21)", ["trong " + Q225, "trong " + Q224 + " (kỳ so sánh)"], [t(V25,10,1),t(V25,10,2)], "Row doanh thu tài chính và hai cột của nhóm Quý II xác định hai quarterly flows; không cột sáu tháng hoặc hai stocks.", priority="HIGH")
    facts("Q079", V25, "Lưu chuyển tiền thuần từ hoạt động tài chính trên báo cáo lưu chuyển tiền tệ", ["trong " + H125], [t(V25,13,1),t(V25,13,2),t(V25,13,3)], "Header giai đoạn sáu tháng trên cùng trang và financing subtotal nối giữa chunks xác định net financing cash flow; không tổng dòng tiền toàn kỳ.", priority="MEDIUM")
    facts("Q080", V25, "Tiền và các khoản tương đương tiền cuối kỳ trên báo cáo lưu chuyển tiền tệ (mã 70)", ["tại ngày 30/06/2025", "tại ngày 30/06/2024 (cuối kỳ so sánh)"], [t(V25,14,1),t(V25,14,2)], "Header hai kỳ sáu tháng và dòng cuối kỳ mã 70 xác định closing cash của hai ngày cuối kỳ, không cash đầu năm hoặc flow trong kỳ.")
    facts("Q083", V26, "Lưu chuyển tiền thuần từ hoạt động tài chính trên báo cáo lưu chuyển tiền tệ", ["trong " + H126], [t(V26,14,1),t(V26,14,2),t(V26,14,3)], "Header giai đoạn sáu tháng và section hoạt động tài chính, dòng subtotal cuối section nối sang chunk 003 ('tài chính') xác định financing flow, không net cash flow toàn kỳ.", priority="HIGH", note="OCR label subtotal bị nhiễu; tên section, continuation và vị trí subtotal vẫn xác định được financial role cho requirement. Không sửa OCR hoặc dùng công thức cộng cash flows làm unit.")
    facts("Q086", V26, "Số dư chi phí thuê hoạt động trả trước/chờ phân bổ ngắn hạn trong thuyết minh", ["tại ngày 01/01/2026 (đầu kỳ)", "tại ngày 30/06/2026 (cuối kỳ)"], [t(V26,48,3),t(V26,49,1),t(V26,49,2)], "Section 11(a) có row Thuê hoạt động và hai ngày; phần dài hạn 11(b) không trình bày một dòng/cột riêng cùng tên. Không đồng nhất thuê hoạt động với chi phí đất hoặc chi phí khác, không dùng flow phân bổ trong kỳ.", note="Source dùng tên Chi phí chờ phân bổ; đây là prepaid balance query gọi chi phí trả trước, không expense recognized during period.")
    facts("Q087", V26, "Số dư chi phí quảng cáo trả trước/chờ phân bổ ngắn hạn trong thuyết minh", ["tại ngày 01/01/2026 (baseline)", "tại ngày 30/06/2026"], [t(V26,48,3),t(V26,49,1),t(V26,49,2)], "Dòng Quảng cáo riêng ở 11(a), hai cột ngày; section dài hạn không có dòng/cột quảng cáo riêng. Không thay bằng chi phí quảng cáo và nghiên cứu thị trường expense flow ở phần kết quả kinh doanh.", priority="HIGH")
    # Narrative conclusions are single facts with LOOKUP, not five-unit scope queries.
    for qid, doc, date, period in [("Q073",V1,"31/03/2025","ba tháng kết thúc 31/03/2025"),("Q081",V25,"30/06/2025","sáu tháng kết thúc 30/06/2025"),("Q088",V26,"30/06/2026","sáu tháng kết thúc 30/06/2026")]:
        extra = " Giữ nội dung source về tình hình tài chính, kết quả kinh doanh và lưu chuyển tiền tệ trước hợp nhất." if qid == "Q073" else " Source kết luận cũng bao gồm kết quả kinh doanh Quý II và sáu tháng; giữ đúng phạm vi diễn đạt của kết luận."
        specs[qid] = {"doc": doc, "units": [("NARRATIVE_ASSERTION", f"Nội dung kết luận chung của kiểm toán viên trong báo cáo soát xét {SCOPES[doc]} tại {date} và kỳ {period}: dạng kết luận không nhận thấy vấn đề khiến BCTC không phản ánh trung thực, hợp lý trên các khía cạnh trọng yếu theo chuẩn mực kế toán Việt Nam, chế độ kế toán doanh nghiệp Việt Nam và quy định pháp lý liên quan." + extra)], "refs": [t(doc,6,1)] + ([] if doc == V1 else [t(doc,6,2)]), "boundary": "Mục Kết luận của kiểm toán viên là một substantive assertion hoàn chỉnh về kết luận soát xét. Query chỉ hỏi kết luận, không hỏi liệt kê các báo cáo được soát xét; không thêm bốn scope units như frozen scope+conclusion examples.", "priority": "HIGH", "note": "Giữ SINGLE_FACT/LOOKUP của audit: lookup một narrative conclusion; unit type NARRATIVE_ASSERTION không bắt buộc đổi answer operation thành SYNTHESIZE. Không đổi kết luận soát xét thành audit opinion."}
    return specs


def escalation_specs():
    return {
        "Q031": {"type": "FINANCIAL_ROLE_UNCLEAR", "doc": F1, "refs": [t(F1,25,1),t(F1,25,2),b(F1,25,1)], "issue": "Mục 8 có 'Phải thu khác' riêng dưới ngắn hạn và dài hạn, ngoài ra có các subtotals. Query không xác định dòng/kỳ hạn hoặc tổng; Gold locator ngắn hạn không chứng minh intended financial fact.", "needed": "Human xác nhận cần dòng phải thu khác ngắn hạn, dài hạn hay tổng/phạm vi khác; không tự chọn hoặc cộng các dòng."},
        "Q050": {"type": "AMBIGUOUS_QUERY_SEMANTICS", "doc": F26, "refs": [b(F26,15,2),t(F26,15,2),t(F26,15,3)], "issue": "Có 'Các khoản cho vay' ở cả phần ngắn hạn và dài hạn. Query không xác định kỳ hạn hoặc tổng. Không hiểu Gold locator của short-term row là chỉ dẫn intended financial fact; vấn đề phạm vi tương tự frozen exclusion Q051.", "needed": "Human chốt short-term, long-term hay aggregate intended loans; nếu không phục hồi được nghĩa thì human quyết định resolve/exclude. Query chưa bị loại trong draft này."},
        "Q062": {"type": "FINANCIAL_ROLE_UNCLEAR", "doc": H26, "refs": [b(H26,27,1),t(H26,27,1)], "issue": "Mục 16 có dòng dự phòng bảo hành sản phẩm, hàng hóa ở cả dự phòng ngắn hạn và dài hạn, với hai bộ balances khác nhau. Query không nêu kỳ hạn hoặc tổng; không tự dùng short-term Gold row.", "needed": "Human xác nhận financial role ngắn hạn, dài hạn hay tổng dự phòng bảo hành trước khi định nghĩa hai operands."},
        "Q065": {"type": "PDF_LAYOUT_REQUIRED", "doc": H26, "page": 6, "refs": [t(H26,6,i) for i in range(1,6)], "issue": "Trang báo cáo kết quả kinh doanh tách khối labels/codes khỏi khối số liệu; không có structured table row cho net sales/PAT trong corpus page này. Cột quý/sáu tháng có header nhưng row-to-cell alignment dựa vào thứ tự OCR chưa được xác minh; không đoán mapping từ khối số liệu.", "needed": "Ảnh/PDF trang vật lý 6, xác minh dòng doanh thu thuần mã 10 và PAT toàn Tập đoàn mã 60, cột Quý II/2026, VND. Margin cần hai operands, không thêm ratio result."},
        "Q085": {"type": "FINANCIAL_ROLE_UNCLEAR", "doc": V26, "refs": [b(V26,48,12),t(V26,48,3),t(V26,49,1),t(V26,49,2)], "issue": "Công cụ và dụng cụ là một dòng chi phí chờ phân bổ ngắn hạn ở 11(a), đồng thời là một cột roll-forward dài hạn ở 11(b). Query chỉ nêu metric và hai ngày, không chốt ngắn hạn/dài hạn/tổng; cùng label không đồng nghĩa cùng financial fact.", "needed": "Human xác nhận requirement về công cụ/dụng cụ là ngắn hạn, dài hạn hay tổng; nếu chọn dài hạn cần chốt opening/closing balances thay vì các flow tăng/phân bổ."},
    }


def make_records(ready, queries, chunks, specs, escalation):
    records, escalations = [], []
    for audit in ready:
        qid = audit["query_id"]
        record = {"query_id": qid, "query_text": queries[qid]["query"], "final_query_type": audit["query_type"], "final_answer_operation": audit["answer_operation"], "required_evidence_units": None, "answer_operation_note": None, "resolution_basis": [], "source_review_note": None, "pdf_needed": False, "pdf_request": None, "remaining_issue": None, "annotation_status": "AI_ASSISTED_DRAFT", "operation_changed_from_audit": False, "operation_change_reason": None, "human_review_priority": "HIGH"}
        if qid in escalation:
            e = escalation[qid]
            record.update({"annotation_status": "NEEDS_ESCALATION", "remaining_issue": e["issue"], "source_review_note": "READY trong semantic audit không đủ để tự động approve financial role. Chưa exclude; yêu cầu human quyết định.", "resolution_basis": [{"chunk_id": cid, "reason": e["issue"]} for cid in e["refs"]]})
            if e["type"] == "PDF_LAYOUT_REQUIRED":
                record["pdf_needed"] = True
                record["pdf_request"] = {"document": e["doc"] + ".pdf", "page": e["page"], "issue": e["issue"]}
            escalations.append({"query_id": qid, "escalation_type": e["type"], "issue": e["issue"], "what_was_checked": e["refs"], "what_is_needed": e["needed"], "status": "NEEDS_HUMAN_REVIEW", **({"document": e["doc"] + ".pdf", "page": e["page"]} if e["type"] == "PDF_LAYOUT_REQUIRED" else {})})
        else:
            spec = specs[qid]
            record["required_evidence_units"] = [{"unit_id": f"U{i}", "unit_type": kind, "description": text} for i, (kind,text) in enumerate(spec["units"],1)]
            record["resolution_basis"] = [{"chunk_id": cid, "reason": spec["boundary"]} for cid in dict.fromkeys(spec["refs"])]
            record["source_review_note"] = spec["note"]
            record["human_review_priority"] = spec["priority"] or ("LOW" if audit["answer_operation"] == "LOOKUP" else "MEDIUM")
            op = audit["answer_operation"]
            if op == "PERCENT_CHANGE":
                record["answer_operation_note"] = "(Giá trị current/end - baseline/start) / baseline/start × 100%; baseline được ghi trong units. Nếu baseline bằng 0, phần trăm không xác định. Kết quả phần trăm không là evidence unit."
            elif op == "DIFFERENCE":
                record["answer_operation_note"] = "Tăng/giảm = số dư cuối kỳ - số dư đầu kỳ, đơn vị như operands. Hai financial facts là requirements; chênh lệch suy ra không là unit riêng."
            elif op == "RATIO":
                record["answer_operation_note"] = ("Biên lợi nhuận = lợi nhuận sau thuế / doanh thu thuần × 100%; hai operands phải thuộc cùng kỳ được hỏi." if qid in {"Q029", "Q045", "Q054"} else "Tỷ lệ = tổng tài sản ngắn hạn / tổng nợ ngắn hạn tại cùng ngày được hỏi; không nhân 100% khi query hỏi tỷ lệ, không phần trăm.") + " Không thêm unit cho ratio result. Denominator=0 thì tỷ lệ không xác định."
            elif op == "COMPARE":
                record["answer_operation_note"] = "Trả các financial facts theo thứ tự kỳ/ngày query hỏi; không tạo unit riêng cho kết luận so sánh hoặc phép tính không được hỏi."
        records.append(record)
    return records, escalations


def validate(records, escalations, ready, queries, frozen, excluded, chunks):
    expected = [r["query_id"] for r in ready]
    ids = [r["query_id"] for r in records]
    checks = {"exact_69_ready_unique_IDs_in_order": ids == expected and len(ids) == len(set(ids)) == 69, "no_excluded_Q051_Q058": not set(ids) & excluded, "no_overlap_with_frozen_difficult_queries": not set(ids) & set(frozen), "canonical_text_preserved": all(r["query_text"] == queries[r["query_id"]]["query"] for r in records), "audit_query_text_matches_canonical": all(r["query_text"] == queries[r["query_id"]]["query"] for r in ready), "all_operations_from_allowed_taxonomy": all(r["final_answer_operation"] in OPERATIONS for r in records)}
    errors = []
    for r in records:
        qid = r["query_id"]
        audit = next(a for a in ready if a["query_id"] == qid)
        units = r["required_evidence_units"]
        if r["annotation_status"] == "AI_ASSISTED_DRAFT":
            if not units or not r["resolution_basis"] or r["remaining_issue"] is not None:
                errors.append(qid + ": incomplete annotated draft")
            if units and ([u["unit_id"] for u in units] != [f"U{i}" for i in range(1,len(units)+1)] or any(u["unit_type"] not in {"NUMERIC_FACT","NARRATIVE_ASSERTION"} or not u["description"].strip() for u in units)):
                errors.append(qid + ": invalid units")
        elif r["annotation_status"] == "NEEDS_ESCALATION":
            if units is not None or not r["remaining_issue"] or r["human_review_priority"] != "HIGH":
                errors.append(qid + ": invalid escalation state")
        else:
            errors.append(qid + ": invalid annotation status")
        if r["final_answer_operation"] != audit["answer_operation"]:
            if not r["operation_changed_from_audit"] or not r["operation_change_reason"]:
                errors.append(qid + ": silent operation change")
        elif r["operation_changed_from_audit"]:
            errors.append(qid + ": spurious operation change")
        if any(c["chunk_id"] not in chunks or not c["reason"].strip() for c in r["resolution_basis"]):
            errors.append(qid + ": missing source citation")
        for citation in r["resolution_basis"]:
            chunk = chunks.get(citation["chunk_id"])
            if chunk:
                provenance = queries[qid]["gold_query_provenance"]
                meta = chunk["document_metadata"]
                if any(meta[key] != provenance[key] for key in ["company","scope"]) or meta["reporting_period"] != provenance["reporting_period"]["label"]:
                    errors.append(qid + ": citation from wrong document context")
        if r["pdf_needed"] and (not r["pdf_request"] or not r["pdf_request"].get("document") or not r["pdf_request"].get("page") or not r["remaining_issue"]):
            errors.append(qid + ": incomplete PDF request")
        if r["human_review_priority"] not in {"LOW","MEDIUM","HIGH"}:
            errors.append(qid + ": invalid review priority")
    checks["valid_record_schema_units_sources_and_operations"] = not errors
    checks["escalation_file_exactly_matches_escalated_records"] = {r["query_id"] for r in records if r["annotation_status"] == "NEEDS_ESCALATION"} == {e["query_id"] for e in escalations} and len({e["query_id"] for e in escalations}) == len(escalations) and all(e["escalation_type"] in ESCALATION_TYPES and e["status"] == "NEEDS_HUMAN_REVIEW" for e in escalations)
    return checks, errors


def main():
    hashes_before = {name: sha(path) for name,path in INPUTS.items()}
    queries = {r["query_id"]: r for r in rows(INPUTS["canonical_queries"])}
    audit = rows(INPUTS["semantic_audit"])
    ready = [r for r in audit if r["status"] == "READY"]
    frozen = {r["query_id"]: r for r in rows(INPUTS["frozen_resolution"])}
    exclusions = {r["query_id"] for r in rows(INPUTS["exclusions"])}
    if len(ready) != 69 or len({r["query_id"] for r in ready}) != 69 or {r["query_id"] for r in ready} & (set(frozen) | exclusions):
        raise SystemExit("RQ2 READY-QUERY REQUIREMENT ANNOTATION NOT READY\nInvalid READY population; no output written.")
    chunks = {r["chunk_id"]: r for r in rows(INPUTS["chunks"])}
    gold = {r["query_id"]: r for r in rows(INPUTS["gold_evidence_locator"])}
    guideline = json.loads(INPUTS["frozen_manifest"].read_text(encoding="utf-8"))
    INPUTS["frozen_report"].read_text(encoding="utf-8")
    specs, escalation = specifications(), escalation_specs()
    if set(specs) & set(escalation) or set(specs) | set(escalation) != {r["query_id"] for r in ready}:
        raise SystemExit("RQ2 READY-QUERY REQUIREMENT ANNOTATION NOT READY\nSpecifications do not exactly cover READY IDs.")
    records, escalations = make_records(ready,queries,chunks,specs,escalation)
    checks, errors = validate(records,escalations,ready,queries,frozen,exclusions,chunks)
    hashes_after = {name: sha(path) for name,path in INPUTS.items()}
    checks.update({"authorized_inputs_unchanged": hashes_before == hashes_after, "canonical_RQ1_87_queries": len(queries) == 87, "canonical_hash_matches_frozen_B2A_baseline": hashes_before["canonical_queries"] == guideline["canonical_queries"]["sha256_after"], "frozen_guideline_has_six_human_approved_rules": guideline["b2a_frozen"] and len(guideline["human_approved_guideline_rules"]) == 6, "frozen_artifacts_and_exclusions_unchanged": all(hashes_before[key] == hashes_after[key] for key in ["frozen_resolution","frozen_manifest","frozen_report","exclusions"]), "no_ranking_outcome_used": True, "no_retrieval_ranking_metrics_or_experiment_run": True})
    errors += [key for key,passed in checks.items() if not passed]
    if errors:
        raise SystemExit("RQ2 READY-QUERY REQUIREMENT ANNOTATION NOT READY\n" + "\n".join(errors))
    units = [u for r in records for u in (r["required_evidence_units"] or [])]
    priority = Counter(r["human_review_priority"] for r in records)
    draft = [r for r in records if r["annotation_status"] == "AI_ASSISTED_DRAFT"]
    summary = {"input_ready_queries": len(ready), "annotated_draft": len(draft), "needs_escalation": len(escalations), "total_required_units": len(units), "single_unit_queries": sum(len(r["required_evidence_units"]) == 1 for r in draft), "multi_unit_queries": sum(len(r["required_evidence_units"]) > 1 for r in draft), "numeric_units": sum(u["unit_type"] == "NUMERIC_FACT" for u in units), "narrative_units": sum(u["unit_type"] == "NARRATIVE_ASSERTION" for u in units), "review_priority_low": priority["LOW"], "review_priority_medium": priority["MEDIUM"], "review_priority_high": priority["HIGH"]}
    report = ["# RQ2 READY-query required evidence units — draft v1", "", "AI_ASSISTED_DRAFT, chưa phải final Gold. Query→requirements only; không tạo candidate→unit support labels, không merge full Gold hoặc chạy sufficiency/ranking/evaluation.", "", f"Population: đúng {len(ready)} READY IDs từ semantic audit; không overlap 18 frozen difficult IDs hoặc Q051/Q058. {len(draft)} drafted, {len(escalations)} NEEDS_ESCALATION; các escalations chưa bị exclude khỏi RQ2.", "", f"Tổng {len(units)} units chỉ cho các query đã draft; {summary['numeric_units']} numeric và {summary['narrative_units']} narrative. {summary['single_unit_queries']} single-unit, {summary['multi_unit_queries']} multi-unit. Không tính null requirements là zero-unit sufficient.", "", "## Query-type distribution", "", "| Type | Count |", "|---|---:|"]
    report.extend(f"| {key} | {value} |" for key,value in sorted(Counter(r["final_query_type"] for r in records).items()))
    report.extend(["", "## Per-query review", "", "| Query | Units | Operation | Annotation status | Priority |", "|---|---:|---|---|---|"])
    report.extend(f"| {r['query_id']} | {len(r['required_evidence_units']) if r['required_evidence_units'] is not None else 'null'} | {r['final_answer_operation']} | {r['annotation_status']} | {r['human_review_priority']} |" for r in records)
    report.extend(["", "## NEEDS_ESCALATION", ""])
    report.extend(f"- {e['query_id']} ({e['escalation_type']}): {e['issue']} Cần: {e['what_is_needed']}" for e in escalations)
    report.extend(["", "## HIGH-priority human review", "", ", ".join(r["query_id"] for r in records if r["human_review_priority"] == "HIGH"), "", f"Priority counts (toàn bộ 69): LOW={priority['LOW']}, MEDIUM={priority['MEDIUM']}, HIGH={priority['HIGH']}.", "", "## Source-boundary and role decisions", "", "- Bốn query inventory trên báo cáo tình hình tài chính dùng reported carrying amount, tổng hợp mã 140; phân biệt giá gốc/provision và không dựa vào numerical equality để chọn role. Các trường hợp này được HIGH priority.", "- Q031/Q050/Q062/Q085 phát hiện duplicate financial labels ở ngắn/dài hạn dù audit READY; Gold relevance locator không quyết định intended role. Giữ null requirements để human chốt.", "- Q072/Q086/Q087: thuê hoạt động/quảng cáo được trình bày riêng ở phần ngắn hạn; đã kiểm tra section dài hạn lân cận và không tự nhập chi phí đất/khác vào metric được hỏi.", "- Quarter/half-year flows phục hồi temporal meaning từ header của báo cáo, không coi date-only/year-only parsed headers là stocks hoặc full-year flows.", "- Q073/Q081/Q088: một NARRATIVE_ASSERTION về nội dung kết luận; giữ SINGLE_FACT/LOOKUP từ audit. Không copy năm units scope+conclusion từ frozen examples khi query chỉ hỏi conclusion.", "- Q017: total/gross revenue trong thuyết minh, không net sales. OCR số ở dòng tổng khác cách ghi gross revenue tại trang báo cáo; requirement identity không đổi, nhưng cần review giá trị trước khi lập answer key.", "- Q018: thuyết minh nêu PAT toàn Tập đoàn theo tỷ đồng; giữ measurement context của đoạn source, không phát minh requirement về extra numerical precision.", "- Q030: OCR số current closing cash thiếu digits, nhưng financial role/date association rõ; không khôi phục hoặc claim verified numerical answer. HIGH priority.", "- Q083: label OCR nhiễu nhưng section/continuation xác định financing subtotal flow; HIGH priority để kiểm tra lại basis.", "", "## Operation changes from audit", "", "Không có operation changes; tất cả records ghi operation_changed_from_audit=false. Unit type có thể là narrative dù operation LOOKUP.", "", "## PDF requests", "", "- Q065: HPG_Baocaotaichinh_Q2_2026_Hopnhat.pdf, trang vật lý 6. Xác minh header/cell alignment của net sales mã 10 và PAT toàn Tập đoàn mã 60, cột Quý II/2026, VND.", "", "## Guideline and validation", "", "Áp dụng sáu human-approved rules trong frozen manifest. Units là facts/operands hoặc substantive assertions; không có standalone provenance fields, derived results hoặc candidate support labels. Đây là semantic source review bởi AI, không phải independent human approval.", ""])
    report.extend(f"- PASS: {key}" for key in checks)
    report.extend(["", "Cả tám authorized input files giữ nguyên SHA-256. Canonical RQ1 vẫn 87 queries. Frozen difficult requirements và authoritative exclusions không sửa. Không đọc method outcomes; không gọi retrieval, ranking, metrics hoặc experiment.", "", "RQ2 READY-QUERY REQUIREMENT ANNOTATION READY FOR HUMAN REVIEW", ""])
    if OUT.exists():
        raise SystemExit("RQ2 READY-QUERY REQUIREMENT ANNOTATION NOT READY\nRefusing to overwrite existing output directory.")
    OUT.mkdir(parents=True)
    outputs = {
        "required_evidence_units_draft.jsonl": "".join(json.dumps(r,ensure_ascii=False) + "\n" for r in records),
        "needs_escalation.jsonl": "".join(json.dumps(e,ensure_ascii=False) + "\n" for e in escalations),
        "annotation_summary.json": json.dumps(summary,ensure_ascii=False,indent=2) + "\n",
        "annotation_report.md": "\n".join(report),
    }
    for name, content in outputs.items():
        with (OUT/name).open("x",encoding="utf-8",newline="\n") as stream:
            stream.write(content)
    manifest = {"version": 1, "created_on": "2026-10-10", "annotation_status": "AI_ASSISTED_DRAFT", "whole_RQ2_gold_final": False, "input_population": "Exactly the semantic-audit READY set", "input_query_ids": [r["query_id"] for r in ready], "input_count": len(ready), "inputs": {name: {"path": path.relative_to(ROOT).as_posix(), "sha256_before": hashes_before[name], "sha256_after": hashes_after[name]} for name,path in INPUTS.items()}, "output_hashes": {name: sha(OUT/name) for name in outputs}, "output_hash_scope": "All four payload outputs; manifest does not contain a recursive self-hash.", "gold_evidence_usage": "Source locator only, not a sufficiency inference or intended-answer authority.", "queries_with_empty_Gold_locators": [r["query_id"] for r in ready if not gold.get(r["query_id"],{}).get("gold_evidence")], "frozen_human_approved_guideline_rules": guideline["human_approved_guideline_rules"], "ranking_or_method_outcome_used": False, "retrieval_run": False, "ranking_run": False, "metrics_run": False, "experiment_run": False, "canonical_RQ1_unchanged": True, "frozen_B2A_artifacts_unchanged": True, "rq2_exclusions_unchanged": True, "candidate_to_unit_mapping_created": False, "source_review_method": "Explicit per-query source inspection and declarative annotation decisions; schema checks do not prove semantic Gold correctness.", "source_chunks_cited": sorted({c["chunk_id"] for r in records for c in r["resolution_basis"]}), "validation": {"structural_status": "PASS", "checks": checks, "errors": [], "semantic_checks": "AI source review: only operands/facts/assertions; financial roles and temporal identity described; pending human review, not final Gold."}, "completion_status": "RQ2 READY-QUERY REQUIREMENT ANNOTATION READY FOR HUMAN REVIEW"}
    with (OUT/"annotation_manifest.json").open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(manifest,ensure_ascii=False,indent=2) + "\n")
    saved, saved_escalations = rows(OUT/"required_evidence_units_draft.jsonl"), rows(OUT/"needs_escalation.jsonl")
    saved_checks, saved_errors = validate(saved,saved_escalations,ready,queries,frozen,exclusions,chunks)
    assert saved == records and saved_escalations == escalations and all(saved_checks.values()) and not saved_errors
    assert {name: sha(path) for name,path in INPUTS.items()} == hashes_before
    assert all(sha(OUT/name) == value for name,value in manifest["output_hashes"].items())
    print(json.dumps(summary,ensure_ascii=False))
    print(f"Output: {OUT}")
    print("RQ2 READY-QUERY REQUIREMENT ANNOTATION READY FOR HUMAN REVIEW")


if __name__ == "__main__":
    main()
