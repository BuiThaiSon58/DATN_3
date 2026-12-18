"""Materialize explicit B1 semantic audit decisions using queries.jsonl only.

This is a reviewed classification table for a pinned query snapshot, not a
general-purpose classifier. No evidence, labels, rankings or RQ1 outputs are read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "data/queries/queries.jsonl"
SOURCE_SHA256 = "970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc"
DEFAULT_OUTPUT = ROOT / "data/output/rq2/query_audit_b1_20261009"
TYPES = ("SINGLE_FACT", "COMPARISON", "DERIVED", "ENUMERATION", "NARRATIVE", "SYNTHESIS")
OPERATIONS = {"LOOKUP", "COMPARE", "DIFFERENCE", "PERCENT_CHANGE", "RATIO", "ENUMERATE", "SYNTHESIZE"}

# Explicit query-text decisions; the descriptions name requirements, not units.
SINGLE_FACTS = {
    "Q001": "giá trị hàng tồn kho tại ngày được hỏi",
    "Q002": "lợi nhuận gộp về bán hàng và cung cấp dịch vụ trong quý được hỏi",
    "Q003": "lưu chuyển tiền thuần từ hoạt động đầu tư trong quý được hỏi",
    "Q005": "lợi nhuận sau thuế thu nhập doanh nghiệp trong quý được hỏi",
    "Q006": "lưu chuyển tiền thuần từ hoạt động kinh doanh trong sáu tháng đầu năm",
    "Q009": "lợi nhuận sau thuế thu nhập doanh nghiệp trong quý được hỏi",
    "Q010": "tổng lợi nhuận kế toán trước thuế trong sáu tháng đầu năm",
    "Q011": "doanh thu hoạt động tài chính trong quý được hỏi",
    "Q012": "chi phí quản lý doanh nghiệp trong sáu tháng đầu năm",
    "Q013": "chi phí xây dựng cơ bản dở dang tại ngày được hỏi",
    "Q014": "doanh thu cung cấp dịch vụ trong quý được hỏi",
    "Q015": "chi phí trả trước dài hạn tại ngày được hỏi",
    "Q016": "tiền thu từ đi vay trong sáu tháng đầu năm",
    "Q017": "tổng doanh thu trong quý được hỏi",
    "Q018": "lợi nhuận sau thuế trong quý được hỏi",
    "Q019": "tiền chi mua tài sản cố định và tài sản dài hạn khác trong sáu tháng đầu năm",
    "Q020": "tổng tài sản thuế thu nhập hoãn lại tại ngày được hỏi",
    "Q021": "chi phí vận chuyển trong sáu tháng đầu năm",
    "Q022": "lợi nhuận kế toán trước thuế trong sáu tháng đầu năm",
    "Q027": "chi phí bán hàng trong quý được hỏi",
    "Q034": "tiền và các khoản tương đương tiền tại ngày được hỏi",
    "Q036": "chi phí bán hàng trong quý được hỏi",
    "Q038": "dòng tiền thuần từ hoạt động tài chính trong sáu tháng đầu năm",
    "Q039": "thuế giá trị gia tăng phải thu Nhà nước tại ngày được hỏi",
    "Q047": "tiền gửi có kỳ hạn tại ngày được hỏi",
    "Q052": "tiền và các khoản tương đương tiền tại ngày được hỏi",
    "Q059": "giá trị quỹ khen thưởng, phúc lợi tại ngày được hỏi",
    "Q073": "kết luận của kiểm toán viên về báo cáo và kỳ soát xét đã chỉ định",
    "Q077": "chi phí bán hàng trong quý được hỏi",
    "Q079": "dòng tiền thuần từ hoạt động tài chính trong sáu tháng đầu năm",
    "Q081": "kết luận của kiểm toán viên về báo cáo và kỳ soát xét đã chỉ định",
    "Q083": "dòng tiền thuần từ hoạt động tài chính trong sáu tháng đầu năm",
    "Q088": "kết luận của kiểm toán viên về báo cáo và kỳ soát xét đã chỉ định",
}
PAIRED_FACTS = {
    "Q025": "các khoản phải thu ngắn hạn",
    "Q028": "doanh thu hoạt động tài chính",
    "Q030": "tiền và các khoản tương đương tiền cuối kỳ",
    "Q031": "phải thu khác",
    "Q040": "trích trước giá vốn các dự án tích hợp hệ thống",
    "Q042": "hàng tồn kho",
    "Q044": "doanh thu hoạt động tài chính",
    "Q048": "kinh phí công đoàn",
    "Q055": "tiền gửi ngân hàng",
    "Q060": "chi phí lãi vay",
    "Q063": "chi phí khuyến mại",
    "Q066": "hàng tồn kho",
    "Q069": "tiền và các khoản tương đương tiền cuối kỳ",
    "Q071": "chi phí bảo trì hệ thống và triển khai phần mềm trả trước",
    "Q075": "hàng tồn kho",
    "Q078": "doanh thu hoạt động tài chính",
    "Q080": "tiền và các khoản tương đương tiền cuối kỳ",
    "Q085": "công cụ và dụng cụ",
}
PERCENT_CHANGES = {
    "Q026": "tổng tài sản",
    "Q033": "số dư bảo hiểm xã hội, y tế và thất nghiệp",
    "Q035": "tổng tài sản",
    "Q037": "giá vốn hàng bán",
    "Q050": "các khoản cho vay",
    "Q053": "giá vốn hàng bán",
    "Q057": "số lượng cổ phiếu đăng ký phát hành",
    "Q062": "dự phòng bảo hành sản phẩm, hàng hóa",
    "Q068": "giá vốn hàng bán",
    "Q076": "tổng tài sản",
    "Q087": "chi phí quảng cáo trả trước",
}
DIFFERENCES = {
    "Q032": "số dư kinh phí công đoàn ở ngày cuối và ngày đầu được nêu",
    "Q041": "số dư lãi dự thu tiền gửi, tiền cho vay ở hai ngày được nêu",
    "Q046": "dòng tiền thuần từ hoạt động kinh doanh và hoạt động đầu tư trong cùng kỳ",
    "Q049": "khoản cho Công ty TNHH Đầu tư FPT vay ở ngày cuối và ngày đầu được nêu",
    "Q051": "tiền gửi có kỳ hạn và các khoản cho vay tại cùng ngày",
    "Q056": "số dư các khoản tương đương tiền ở ngày cuối và ngày đầu được nêu",
    "Q058": "số cổ phiếu đăng ký phát hành và số cổ phiếu phổ thông tại cùng ngày",
    "Q061": "chi phí xây dựng cơ bản dở dang dự án KLT Gang thép Dung Quất ở hai ngày được nêu",
    "Q064": "mức lương và thưởng ở hai ngày được nêu",
    "Q072": "số dư chi phí thuê hoạt động trả trước ở ngày cuối và ngày đầu được nêu",
    "Q086": "số dư chi phí thuê hoạt động trả trước ở ngày cuối và ngày đầu được nêu",
}
RATIOS = {
    "Q029": "lợi nhuận sau thuế và doanh thu thuần trong cùng quý",
    "Q043": "tài sản ngắn hạn và nợ ngắn hạn tại cùng ngày",
    "Q045": "lợi nhuận sau thuế và doanh thu thuần trong cùng quý",
    "Q054": "lợi nhuận sau thuế và doanh thu thuần trong cùng quý",
    "Q065": "lợi nhuận sau thuế và doanh thu thuần trong cùng quý",
    "Q067": "tài sản ngắn hạn và nợ ngắn hạn tại cùng ngày",
}

# Issues stay unresolved. Each associated decision belongs to B2, not this audit.
REVIEWS = {
    "Q004": (
        "Query yêu cầu toàn bộ điều kiện ghi nhận doanh thu bán hàng nhưng không nêu số điều kiện hoặc ranh giới từng điều kiện.",
        "Xác định phạm vi danh sách đầy đủ và cách tách từng điều kiện thành requirement độc lập.",
    ),
    "Q007": (
        "‘Tài sản bộ phận ... được trình bày như thế nào’ chưa chỉ rõ cần cách trình bày, danh sách bộ phận, số liệu theo bộ phận hay kết hợp các nội dung này.",
        "Xác định ranh giới câu trả lời và số requirement; chưa quyết định SINGLE hay MULTI.",
    ),
    "Q008": (
        "Query yêu cầu toàn bộ điều kiện ghi nhận doanh thu dịch vụ nhưng không nêu số điều kiện hoặc phạm vi các điều kiện.",
        "Xác định danh sách điều kiện cần thiết và granularity của requirement; chưa gán số unit chính xác.",
    ),
    "Q020": (
        "Tên mục được dẫn có ‘- thuần’, trong khi đối tượng hỏi là ‘tổng tài sản thuế thu nhập hoãn lại’; chưa rõ hỏi tổng trước bù trừ hay giá trị thuần.",
        "Xác nhận đại lượng cần trả lời là gross total hay net amount; giữ nguyên query canonical.",
    ),
    "Q033": (
        "‘Số dư bảo hiểm xã hội, y tế và thất nghiệp’ chưa xác định là một số tổng hợp hay các khoản riêng với phần trăm thay đổi riêng.",
        "Xác nhận aggregation: một đại lượng ở hai ngày hay từng loại bảo hiểm; sau đó xác định số operand và mẫu số tương ứng.",
    ),
    "Q041": (
        "‘Số dư lãi dự thu tiền gửi, tiền cho vay’ có thể là một tổng chung hoặc hai khoản riêng; cách hiểu làm thay đổi số operand.",
        "Xác nhận yêu cầu tổng hợp hay riêng từng loại lãi dự thu và cách tính chênh lệch tương ứng.",
    ),
    "Q046": (
        "Query yêu cầu chênh lệch giữa hai dòng tiền nhưng không nêu lấy kinh doanh trừ đầu tư, chiều ngược lại hay độ lớn tuyệt đối.",
        "Chốt chiều phép trừ hoặc quy ước độ lớn chênh lệch; hai loại dòng tiền là hai operand.",
    ),
    "Q051": (
        "‘Chênh lệch bao nhiêu ... và khoản nào lớn hơn’ xác định hai đại lượng nhưng chưa chốt số chênh lệch có dấu hay độ lớn kèm kết luận lớn hơn.",
        "Chốt cách biểu diễn chênh lệch và chiều phép trừ; kết luận lớn hơn được suy ra từ hai operand, không tự thêm unit.",
    ),
    "Q058": (
        "Query hỏi có chênh lệch và nếu có chênh lệch bao nhiêu, nhưng chưa nêu số chênh lệch có dấu hay độ lớn tuyệt đối.",
        "Chốt chiều/độ lớn phép trừ và xử lý trường hợp bằng nhau; hai loại số cổ phiếu là hai operand.",
    ),
    "Q060": (
        "‘Chi phí lãi vay tại ngày’ chưa rõ là số dư nghĩa vụ/chi phí phải trả tại ngày hay chi phí ghi nhận cho khoảng thời gian kết thúc tại ngày đó.",
        "Xác nhận stock hay flow và, nếu là flow, khoảng thời gian cho từng giá trị được hỏi.",
    ),
    "Q063": (
        "‘Chi phí khuyến mại tại ngày’ chưa rõ là số dư tại ngày hay chi phí của một kỳ kết thúc tại ngày đó.",
        "Xác nhận stock hay flow và ranh giới thời gian của hai giá trị.",
    ),
    "Q064": (
        "‘Mức lương và thưởng’ chưa rõ là một số dư tổng hợp hay từng khoản riêng; ‘mức ... tại ngày’ cũng chưa phân biệt số dư với chi phí trong kỳ.",
        "Xác nhận đại lượng tổng hợp/riêng, stock/flow và các operand của phép tính thay đổi.",
    ),
    "Q070": (
        "Ranh giới narrative chưa rõ: ‘chính sách ghi nhận và đo lường hàng tồn kho’ không xác định các assertion bắt buộc để câu trả lời đầy đủ.",
        "Xác định answer rubric và granularity của assertion; chưa ấn định số unit hoặc SINGLE/MULTI.",
    ),
    "Q071": (
        "‘Chi phí bảo trì hệ thống và triển khai phần mềm trả trước’ chưa rõ chỉ một khoản tổng hợp hay hai khoản chi phí riêng tại mỗi ngày.",
        "Xác nhận aggregation và số requirement ở mỗi ngày; không suy số unit từ liên từ ‘và’.",
    ),
    "Q074": (
        "Có hai nhóm yêu cầu rõ là phạm vi các báo cáo được soát xét và kết luận chung, nhưng query không nêu số thành phần trong danh sách phạm vi.",
        "Chốt granularity từng thành phần phạm vi và assertion kết luận; tổng số unit hiện chưa xác định.",
    ),
    "Q082": (
        "Có hai nhóm yêu cầu là phạm vi các báo cáo được soát xét và kết luận chung; số thành phần phạm vi không được nêu trong query.",
        "Chốt granularity danh sách phạm vi và kết luận; không giả định số thành phần từ kiến thức ngoài query.",
    ),
    "Q084": (
        "Ranh giới narrative chưa rõ: ‘chính sách ghi nhận và đo lường hàng tồn kho’ không xác định các assertion cần có trong câu trả lời đầy đủ.",
        "Xác định answer rubric, ranh giới và granularity trước khi ấn định số unit.",
    ),
    "Q089": (
        "Query yêu cầu phạm vi các báo cáo được soát xét và kết luận chung; số thành phần trong phạm vi chưa được nêu.",
        "Chốt granularity danh sách phạm vi và assertion kết luận; chưa gán tổng số unit.",
    ),
}


def decisions() -> dict[str, dict]:
    result = {}

    def add(qid: str, kind: str, operation: str, count: int | None,
            structure: str, rationale: str) -> None:
        if qid in result:
            raise ValueError(f"Duplicate decision: {qid}")
        issue = REVIEWS.get(qid)
        result[qid] = {
            "query_type": kind,
            "answer_operation": operation,
            "estimated_unit_count": count,
            "unit_structure": structure,
            "annotation_issue": issue[0] if issue else None,
            "status": "NEEDS_REVIEW" if issue else "READY",
            "audit_rationale": rationale,
        }

    for qid, target in SINGLE_FACTS.items():
        rationale = f"Query yêu cầu một fact trực tiếp: {target}; source/context không tạo thêm requirement."
        if qid in {"Q073", "Q081", "Q088"}:
            rationale = "Query chỉ yêu cầu kết luận soát xét; ngày lập báo cáo và kỳ hoạt động xác định đối tượng của cùng kết luận."
        if qid == "Q020":
            rationale = "Query hỏi một số tiền trực tiếp, nhưng tên mục ‘thuần’ và từ ‘tổng’ chưa xác định cùng một đại lượng."
        add(qid, "SINGLE_FACT", "LOOKUP", 1, "SINGLE", rationale)
    for qid, target in PAIRED_FACTS.items():
        count, structure = (None, "MULTI") if qid == "Q071" else (2, "MULTI")
        add(qid, "COMPARISON", "COMPARE", count, structure,
            f"Query yêu cầu {target} tại hai ngày/kỳ được nêu để trả lời lần lượt, không yêu cầu tính chênh lệch.")
    for qid, target in PERCENT_CHANGES.items():
        count, structure = (None, "MULTI") if qid == "Q033" else (2, "MULTI")
        add(qid, "DERIVED", "PERCENT_CHANGE", count, structure,
            f"Query yêu cầu phần trăm thay đổi của {target} giữa kỳ/ngày gốc và kỳ/ngày mới; kết quả tính không là requirement riêng.")
    for qid, target in DIFFERENCES.items():
        count, structure = (None, "MULTI") if qid in {"Q041", "Q064"} else (2, "MULTI")
        rationale = f"Query yêu cầu tính chênh lệch của {target}; thông tin đầu vào là các operand, không phải thêm một unit cho kết quả."
        if qid in {"Q051", "Q058"}:
            rationale = "Query yêu cầu hai đại lượng cùng ngày và kết quả chênh lệch; nhận định lớn hơn/bằng nhau được suy ra từ cùng hai operand."
        add(qid, "DERIVED", "DIFFERENCE", count, structure, rationale)
    for qid, target in RATIOS.items():
        add(qid, "DERIVED", "RATIO", 2, "MULTI",
            f"Query yêu cầu tỷ lệ của {target}; cần tử số và mẫu số, không thêm unit cho tỷ lệ tính được.")
    for qid in ("Q004", "Q008"):
        add(qid, "ENUMERATION", "ENUMERATE", None, "MULTI",
            "Query hỏi các điều kiện ghi nhận đầy đủ; chắc chắn là danh sách nhiều thành phần nhưng query không cho biết số item.")
    add("Q007", "NARRATIVE", "SYNTHESIZE", None, "UNKNOWN",
        "Query hỏi cách trình bày tài sản bộ phận; không thể xác định ranh giới nội dung và số requirement từ wording hiện tại.")
    for qid in ("Q070", "Q084"):
        add(qid, "NARRATIVE", "SYNTHESIZE", None, "UNKNOWN",
            "Query yêu cầu mô tả chính sách ghi nhận và đo lường; số assertion độc lập không được xác định chỉ từ tên hai khía cạnh chính sách.")
    for qid in ("Q074", "Q082", "Q089"):
        add(qid, "SYNTHESIS", "SYNTHESIZE", None, "MULTI",
            "Query kết hợp danh sách các báo cáo trong phạm vi soát xét với kết luận chung; có nhiều requirement nhưng chưa biết số thành phần phạm vi.")
    if set(REVIEWS) != {qid for qid, row in result.items() if row["status"] == "NEEDS_REVIEW"}:
        raise ValueError("Review decisions and classifications disagree")
    return result


def validate(rows: list[dict], source_rows: list[dict]) -> None:
    keys = {"query_id", "query_text", "query_type", "answer_operation",
            "estimated_unit_count", "unit_structure", "annotation_issue", "status", "audit_rationale"}
    if len(rows) != len(source_rows) or len({r["query_id"] for r in rows}) != len(rows):
        raise ValueError("Count or duplicate query ID failure")
    for row, source in zip(rows, source_rows):
        if set(row) != keys or row["query_id"] != source["query_id"] or row["query_text"] != source["query"]:
            raise ValueError("Schema, ID, order or exact text failure")
        if row["query_type"] not in TYPES or row["answer_operation"] not in OPERATIONS:
            raise ValueError("Invalid type/operation")
        n, structure = row["estimated_unit_count"], row["unit_structure"]
        if structure not in {"SINGLE", "MULTI", "UNKNOWN"}:
            raise ValueError("Invalid unit structure")
        if n is not None and (type(n) is not int or n < 1):
            raise ValueError("Invalid count")
        if structure == "SINGLE" and n != 1:
            raise ValueError("SINGLE must estimate one unit")
        if structure == "MULTI" and n is not None and n < 2:
            raise ValueError("MULTI incompatible with count")
        if n is not None and n > 1 and structure != "MULTI":
            raise ValueError("Count greater than one requires MULTI")
        if structure == "UNKNOWN" and (n is not None or not row["annotation_issue"]):
            raise ValueError("UNKNOWN needs null count and specific issue")
        if row["status"] not in {"READY", "NEEDS_REVIEW"}:
            raise ValueError("Invalid status")
        if (row["status"] == "NEEDS_REVIEW") != bool(row["annotation_issue"]):
            raise ValueError("Status/issue mismatch")
        if not row["audit_rationale"]:
            raise ValueError("Missing rationale")


def build(output: Path) -> dict:
    source_bytes = SOURCE.read_bytes()
    digest = hashlib.sha256(source_bytes).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError("Query snapshot changed; explicit decisions need a fresh semantic review")
    source_rows = [json.loads(line) for line in source_bytes.decode("utf-8").splitlines() if line.strip()]
    chosen = decisions()
    if len(source_rows) != 87 or {r["query_id"] for r in source_rows} != set(chosen):
        raise ValueError("Every source query must have exactly one explicit decision")
    rows = [{"query_id": r["query_id"], "query_text": r["query"], **chosen[r["query_id"]]}
            for r in source_rows]
    validate(rows, source_rows)
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite audit: {output}")
    output.mkdir(parents=True)
    audit_file = output / "query_audit.jsonl"
    audit_file.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    restored = [json.loads(line) for line in audit_file.read_text(encoding="utf-8").splitlines()]
    validate(restored, source_rows)
    if restored != rows:
        raise ValueError("Audit serialization changed values")
    review = [{"query_id": r["query_id"], "query_text": r["query_text"],
               "reason_for_review": r["annotation_issue"],
               "decision_needed_in_step_2": REVIEWS[r["query_id"]][1]}
              for r in rows if r["status"] == "NEEDS_REVIEW"]
    (output / "needs_review.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in review), encoding="utf-8")
    statuses = Counter(r["status"] for r in rows)
    structures = Counter(r["unit_structure"] for r in rows)
    table = []
    for kind in TYPES:
        group = [r for r in rows if r["query_type"] == kind]
        table.append({"query_type": kind, "total": len(group),
                      **{s: sum(r["unit_structure"] == s for r in group) for s in ("SINGLE", "MULTI", "UNKNOWN")},
                      "NEEDS_REVIEW": sum(r["status"] == "NEEDS_REVIEW" for r in group)})
    totals = {"query_type": "TOTAL", "total": len(rows),
              **{s: structures[s] for s in ("SINGLE", "MULTI", "UNKNOWN")},
              "NEEDS_REVIEW": statuses["NEEDS_REVIEW"]}
    for column in ("total", "SINGLE", "MULTI", "UNKNOWN", "NEEDS_REVIEW"):
        if sum(r[column] for r in table) != totals[column]:
            raise ValueError("Summary conservation failure")
    summary = {
        "completion": "B1 AUDIT COMPLETE", "total_queries": len(rows),
        "READY": statuses["READY"], "NEEDS_REVIEW": statuses["NEEDS_REVIEW"],
        **{s: structures[s] for s in ("SINGLE", "MULTI", "UNKNOWN")},
        "estimated_one_unit_queries": sum(r["estimated_unit_count"] == 1 for r in rows),
        "estimated_multi_unit_queries": sum(isinstance(r["estimated_unit_count"], int)
                                             and r["estimated_unit_count"] > 1 for r in rows),
        "estimated_unit_count_null": sum(r["estimated_unit_count"] is None for r in rows),
        "by_query_type": table + [totals],
    }
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = ["# B1 — Query semantic audit", "", "B1 AUDIT COMPLETE", "",
              "Nguồn phân loại duy nhất: `data/queries/queries.jsonl` (87 query). Canonical input giữ nguyên bằng SHA-256.", "",
              "Các ước lượng là cấu trúc information requirement, chưa là annotation unit chính thức. NEEDS_REVIEW là đầu ra hợp lệ của B1 và chưa được resolve.", "",
              "Quy ước taxonomy: câu hỏi hai giá trị ‘lần lượt’ thuộc COMPARISON/COMPARE; không hàm ý phép trừ. Các nhóm số liệu ghép được review khi wording không xác định tổng hợp hay riêng. Operation chính không tạo thêm unit cho phép tính hoặc nhận định suy ra.", "",
              "Không đọc evidence, relevance labels, nội dung truy hồi, ranking hay kết quả thí nghiệm để tạo classification.", "",
              "| Query type | Total | SINGLE | MULTI | UNKNOWN | NEEDS_REVIEW |",
              "|---|---:|---:|---:|---:|---:|"]
    report += ["| " + " | ".join(str(r[c]) for c in ("query_type", "total", "SINGLE", "MULTI", "UNKNOWN", "NEEDS_REVIEW")) + " |"
               for r in table + [totals]]
    report += ["", "```text", f"Total queries: {len(rows)}",
               f"READY: {statuses['READY']}", f"NEEDS_REVIEW: {statuses['NEEDS_REVIEW']}", "",
               f"SINGLE: {structures['SINGLE']}", f"MULTI: {structures['MULTI']}", f"UNKNOWN: {structures['UNKNOWN']}", "",
               f"estimated one-unit queries: {summary['estimated_one_unit_queries']}",
               f"estimated multi-unit queries: {summary['estimated_multi_unit_queries']}",
               f"estimated unit count unknown: {summary['estimated_unit_count_null']}", "```", "",
               "MULTI có count=null là query chắc chắn có nhiều requirement nhưng chưa biết số lượng; không tính vào estimated multi-unit có số cụ thể.", "",
               "## NEEDS_REVIEW — quyết định cần ở Bước 2", ""]
    for r in review:
        report += [f"### {r['query_id']}", "", r["query_text"], "",
                   "Lý do review: " + r["reason_for_review"], "",
                   "Quyết định cần ở Bước 2: " + r["decision_needed_in_step_2"], ""]
    (output / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    if SOURCE.read_bytes() != source_bytes:
        raise ValueError("Canonical source changed during audit")
    manifest = {
        "completion": "B1 AUDIT COMPLETE",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "classification_source": "data/queries/queries.jsonl",
        "source_sha256_before": digest, "source_sha256_after": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "generator": "experiments/rq2/annotation/requirements/rq2_query_audit_b1.py",
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "output_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()},
        "validation": {"all_queries_audited": True, "unique_ids": True,
                       "exact_query_text_and_order_preserved": True, "summary_counts_match": True,
                       "all_review_rows_have_specific_issues_and_step_2_decisions": True,
                       "canonical_input_byte_identical": True},
        "scope": "B1 semantics only; no evidence annotation or experiment",
        "provenance_note": "Prior conversation includes evidence discussions; these explicit B1 decisions use only current query wording. Older pilots are not B1 inputs.",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir), ensure_ascii=False, indent=2))
