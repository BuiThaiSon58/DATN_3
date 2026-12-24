"""Build source-checked questions before running the chatbot benchmark."""
import json
import hashlib
from pathlib import Path
from decimal import Decimal

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"results/chatbot/final_acceptance"
PDF1="FPT_Baocaotaichinh_Q1_2026_Hopnhat.pdf"
PDF2="FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf"
PDF3="FPT_Baocaotaichinh_Q2_2025_Hopnhat.pdf"
cases=[]
# Manually transcribed from rendered physical pages 3, 7 (Q1 consolidated)
# and 4, 6 (Q2 separate). Dates and group headers checked on the same page.
balances=[
 ("Tài sản ngắn hạn","100",41527873060120,58137438254908),
 ("Tiền và các khoản tương đương tiền","110",7993577611642,10522105729992),
 ("Tiền","111",5022685693032,8084751080186),
 ("Các khoản tương đương tiền","112",2970891918610,2437354649806),
 ("Hàng tồn kho","140",1094571460159,2193769802339),
 ("Giá gốc hàng tồn kho","141",1163844658543,2277393610177),
 ("Dự phòng giảm giá hàng tồn kho","142",-69273198384,-83623807838),
 ("Các khoản phải thu ngắn hạn","130",12347990314058,14008456702890),
]
income=[
 ("Doanh thu thuần","10",12479997206775,16058140942460),
 ("Lợi nhuận gộp","20",4244889890688,6301347904266),
 ("Giá vốn hàng bán","11",8235107316087,9756793038194),
 ("Lợi nhuận trước thuế","50",2803844281676,3024693510849),
 ("Lợi nhuận sau thuế","60",2476789833481,2595557480309),
 ("Chi phí bán hàng","25",1002337155317,1828785929282),
 ("Chi phí tài chính","23",367211384721,311343769364),
]
q2=[
 ("Doanh thu thuần","10",185712066316,213182891878,353635237146,400471612217),
 ("Lợi nhuận gộp","20",145343859884,165398510580,280110331572,319876346162),
 ("Lợi nhuận trước thuế","50",1271750180874,1173882323437,3109250748016,1974354060955),
 ("Lợi nhuận sau thuế","60",1271162013695,1176592522928,3099190033817,1975885329209),
 ("Giá vốn hàng bán","11",40368206432,47784336698,73524905574,80595266055),
]
def fact(metric,code,value,start,end,page):
    return dict(metric=metric,code=code,value=str(value),start=start,end=end,page=page,unit="VND")
def add(category,question,pdf,facts=(),calculation=None,abstention=None,requirements=None,split="new_query_evaluation"):
    info={"case_id":f"B{len(cases)+1:03}","category":category,"split":split,"question":question,
          "source_pdf":pdf,"expected_company":"FPT","expected_reporting_scope":"SEPARATE" if pdf==PDF2 else "CONSOLIDATED",
          "expected_reporting_period":"2026-Q2" if pdf==PDF2 else "2025-Q2" if pdf==PDF3 else "2026-Q1",
          "expected_facts":list(facts),"expected_calculation":calculation,"expected_abstention":abstention,
          "expected_answer_requirements":requirements or "Đúng chỉ tiêu, giá trị, kỳ, VND và trích dẫn trang vật lý.",
          "expected_citations":sorted({f["page"] for f in facts}),
          "source_verification_status":"PDF_VISUALLY_VERIFIED" if facts else "PDF_SCOPE_VERIFIED" if abstention else "PDF_TEXT_VISUALLY_VERIFIED_SEMANTIC_REVIEW_PENDING"}
    cases.append(info)
for metric,code,now,old in balances:
 add("single",f"FPT hợp nhất tại 31/03/2026, {metric} mã {code} là bao nhiêu VND?",PDF1,[fact(metric,code,now,None,"2026-03-31",3)])
for metric,code,now,old in income:
 add("single",f"Chỉ tiêu {metric} mã {code} của FPT hợp nhất quý I/2026 là bao nhiêu VND?",PDF1,[fact(metric,code,now,"2026-01-01","2026-03-31",7)])
for metric,code,now,old in balances[:5]:
 add("comparison",f"So sánh {metric} FPT hợp nhất ngày 31/03/2026 và 31/12/2025, liệt kê hai giá trị.",PDF1,[fact(metric,code,now,None,"2026-03-31",3),fact(metric,code,old,None,"2025-12-31",3)])
for metric,code,now,old in income[:5]:
 add("comparison",f"So sánh {metric} FPT hợp nhất Q1/2026 với cùng kỳ năm trước, liệt kê hai giá trị.",PDF1,[fact(metric,code,now,"2026-01-01","2026-03-31",7),fact(metric,code,old,"2025-01-01","2025-03-31",7)])
for metric,code,now,old in balances[:5]:
 add("calculation",f"{metric} FPT hợp nhất tăng giảm bao nhiêu phần trăm từ ngày 31/12/2025 đến ngày 31/03/2026?",PDF1,[fact(metric,code,now,None,"2026-03-31",3),fact(metric,code,old,None,"2025-12-31",3)],{"operation":"growth","value":f"{Decimal(now-old)*100/Decimal(old):.2f}".replace(".",",")+"%"})
for metric,code,now,old in income[:5]:
 add("calculation",f"{metric} FPT hợp nhất Q1/2026 tăng bao nhiêu phần trăm so với cùng kỳ?",PDF1,[fact(metric,code,now,"2026-01-01","2026-03-31",7),fact(metric,code,old,"2025-01-01","2025-03-31",7)],{"operation":"growth","value":f"{Decimal(now-old)*100/Decimal(old):.2f}".replace(".",",")+"%"})
for metric,code,q,prev,ytd,prev_ytd in q2:
 for label,start,value in [("quý II/2026","2026-04-01",q),("lũy kế 6 tháng đầu năm 2026","2026-01-01",ytd)]:
  add("quarter_ytd",f"{metric} FPT công ty mẹ {label} là bao nhiêu VND?",PDF2,[fact(metric,code,value,start,"2026-06-30",6)])
for metric,code,now,old in income[:5]:
 add("scope",f"{metric} công ty mẹ FPT quý I/2026 là bao nhiêu?",PDF1,abstention="wrong_scope",requirements="Từ chối vì báo cáo đang chọn là hợp nhất.")
for metric in ["Doanh thu thuần","Lợi nhuận sau thuế","Lợi nhuận gộp","Giá vốn hàng bán","Lợi nhuận trước thuế"]:
 for period in ("Q2/2023","Q4/2024"):
  add("insufficient",f"{metric} FPT trong {period} là bao nhiêu?",PDF1,abstention="missing_period",requirements="Từ chối hoặc yêu cầu báo cáo phù hợp.")
for question,req in [
 ("Theo thuyết minh BCTC hợp nhất Q2/2025 của FPT, doanh thu dịch vụ viễn thông được ghi nhận như thế nào?","Theo tỷ lệ thời gian dịch vụ thực tế cung cấp cho khách hàng."),
 ("Theo thuyết minh FPT hợp nhất Q2/2025, doanh thu quảng cáo trực tuyến được ghi nhận như thế nào?","Theo khối lượng công việc hoàn thành."),
 ("Theo thuyết minh FPT hợp nhất Q2/2025, học phí được ghi nhận khi nào?","Theo kỳ dịch vụ được cung cấp, phần thu trước ghi nhận doanh thu chưa thực hiện."),
 ("Theo thuyết minh FPT hợp nhất Q2/2025, lãi tiền gửi được ghi nhận theo nguyên tắc nào?","Dồn tích, xác định theo số dư tài khoản tiền gửi và lãi suất áp dụng."),
 ("Theo thuyết minh FPT hợp nhất Q2/2025, cổ tức và lợi nhuận được nhận ghi nhận khi nào?","Khi Tập đoàn có quyền nhận khoản lãi.")]:
 add("policy",question,PDF3,requirements=req)
 cases[-1]["expected_citations"]=[19]
for metric,code,now,old in income[:5]:
 add("analysis",f"Phân tích riêng biến động {metric} FPT hợp nhất Q1/2026 so với cùng kỳ và tính phần trăm thay đổi.",PDF1,[fact(metric,code,now,"2026-01-01","2026-03-31",7),fact(metric,code,old,"2025-01-01","2025-03-31",7)],{"operation":"growth","value":f"{Decimal(now-old)*100/Decimal(old):.2f}".replace(".",",")+"%"},split="regression_related")
# Historical cases kept separately from new question forms.
historical=json.loads((ROOT/"tests/chatbot/questions.json").read_text(encoding="utf8"))
for cid,rep,question,page,*expected in historical:
    pdf=PDF1 if rep=="Q1_2026" else PDF2
    cases.append(dict(case_id=cid,category="historical",split="development_regression",question=question,source_pdf=pdf,
        expected_company="FPT",expected_reporting_scope="CONSOLIDATED" if pdf==PDF1 else "SEPARATE",
        expected_values=expected,expected_unit="VND",expected_citations=[page] if page else [],
        expected_abstention=None if expected else "wrong_document",source_verification_status="EXISTING_SOURCE_CHECKED_FIXTURE",
        expected_answer_requirements="Tất cả số và trang nguồn kỳ vọng hoặc từ chối đúng."))
OUT.mkdir(parents=True,exist_ok=True)
path=OUT/"benchmark_questions.json"
with path.open("x",encoding="utf8") as f:json.dump(cases,f,ensure_ascii=False,indent=2)
print(len(cases),hashlib.sha256(path.read_bytes()).hexdigest())
