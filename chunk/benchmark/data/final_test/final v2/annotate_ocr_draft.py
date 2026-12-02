import json
import hashlib
from collections import Counter
from pathlib import Path

out = Path(__file__).resolve().parent
base = out.parent
gold = base / "gold/value_period_gold.jsonl"
before = hashlib.sha256(gold.read_bytes()).hexdigest()

# Visual transcriptions keyed by PDF index, physical page, and chunk row number.
cii_errors = {
    (8,2): ("Khấu hao TSCĐ, BĐSĐT và phân bổ lợi thế thương mại", "236.019.525.738", "239.445.694.797"),
    (8,3): ("Các khoản dự phòng", "(21.703.750.316)", "14.354.136.112"),
    (8,4): ("Lợi nhuận từ hoạt động kinh doanh trước thay đổi vốn lưu động", "579.517.354.827", "548.507.979.709"),
    (9,2): ("Tiền và tương đương tiền đầu kỳ", "776.200.994.232", "1.351.810.461.900"),
    (76,1): ("Giá vốn hoạt động thu phí giao thông", "250.103.744.130", "213.478.288.748"),
    (76,2): ("Giá vốn hoạt động kinh doanh bất động sản", "17.718.573.655", "20.607.128.019"),
    (76,3): ("Giá vốn các dịch vụ cung cấp", "13.132.993.659", "16.477.759.732"),
    (76,4): ("Cộng", "385.022.856.192", "270.936.337.536"),
    (77,1): ("Chi phí môi giới, hoa hồng", "534.870.990", "517.195.557"),
    (77,2): ("Chi phí dịch vụ mua ngoài và chi phí bằng tiền khác", "2.153.226.147", "809.280.554"),
    (77,3): ("Cộng", "20.732.829.248", "21.487.101.350"),
    (80,1): ("Bà Nguyễn Mai Bảo Trâm — Nhận tiền hỗ trợ vốn", "-", "3.800.000.000"),
    (80,2): ("Ông Dương Quang Châu — Chi phí lãi vay", "-", "181.873.973"),
}
value_errors = {(0,*k): v for k,v in cii_errors.items()}
value_errors[(1,17,4)] = ("Ngân hàng TMCP Quân đội", "9,621,749,983", "34,648,193,444")
label_fixes = {
    (0,8,1): "Lợi nhuận trước thuế",
    (0,9,1): "Lưu chuyển tiền thuần từ hoạt động tài chính",
    (1,23,2): "Chi phí sản xuất, kinh doanh dở dang",
    (1,26,1): "Chi phí bảo hiểm",
    (1,26,5): "Chi phí sửa chữa tài sản cố định",
    (1,31,1): "Chi phí thuê đất",
    (1,32,1): "Tài sản thừa chờ giải quyết",
    (1,32,7): "Các khoản phải trả, phải nộp khác",
    (1,32,8): "CỘNG",
    (1,32,9): "Nhận ký quỹ, ký cược dài hạn",
    (1,32,11): "Cho thuê kho tại Nghi Sơn Thanh Hóa",
    (1,32,15): "Khả năng không thực hiện được hợp đồng với khách hàng",
    (1,38,1): "Các khoản chi phí quản lý doanh nghiệp phát sinh trong kỳ",
    (1,38,4): "Chi phí dự phòng phải trả PVN liên quan đến nghĩa vụ BI",
    (1,40,1): "Số tiền đi vay thực thu trong kỳ",
    (1,40,2): "Số tiền đã thực trả gốc vay trong kỳ",
}

def point(date):
    return {"type": "POINT_IN_TIME", "date": date, "start": None, "end": None}

def q1(year):
    return {"type": "RANGE", "date": None, "start": f"{year}-01-01", "end": f"{year}-03-31"}

def read(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]

def write(path, records):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for r in records:
            stream.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    assert read(path) == records

source_hashes = json.loads((out / "comparison.json").read_text(encoding="utf-8"))["source_pdf_sha256"]
draft, review = [], []
for d, path in enumerate(sorted((out / "runs").glob("*/chunks_clean.jsonl"))):
    for r in read(path):
        if r["chunk_type"] != "table_row":
            continue
        pg = r["page"]
        pos = int(r["chunk_id"].rsplit("_", 1)[-1])
        key = (d, pg, pos)
        ctx = r["context"]
        vs = ctx["values"]
        assert len(vs) == 2
        assert [v["source_column_ordinal"] for v in vs] == [0,1]
        assert [v.get("value_index", i) for i,v in enumerate(vs)] == [0,1]
        if d == 0:
            periods = [q1(2026),q1(2025)]
            labels = ["Kỳ này","Kỳ trước"]
            basis = "PDF_QUARTERLY_CASH_FLOW_DURATION"
        elif d == 1 and pg in (38,40):
            periods = [q1(2026),q1(2025)]
            labels = ["Quý 1/2026","Quý 1/2025"]
            basis = "PDF_EXPLICIT_QUARTER"
        else:
            periods = [point("2026-03-31" if d == 1 else "2026-09-30"),point("2026-01-01")]
            labels = ["31/03/2026","01/01/2026"] if d == 1 else ["30/9/2026","1/1/2026"]
            basis = "PDF_EXPLICIT_AS_OF_DATE"
        if d==0 and (pg,pos)==(9,2):
            periods = [point("2026-01-01"),point("2025-01-01")]
        observed = [v["raw_value"] for v in vs]
        record = {
            "schema_version": "deferred_35pdf_value_period_gold_v1",
            "chunk_id": r["chunk_id"], "document_id": r["document_id"],
            "source_file": r["source_file"], "source_page": pg,
            "annotation_status": "DRAFT_PENDING_HUMAN_APPROVAL",
            "gold_value_period_mappings": [],
            "annotation_provenance": {
                "annotator": "CODEX_PDF_VISUAL_DRAFT", "verified_against_pdf": True,
                "source_basis": "RENDERED_SOURCE_PDF_ROW_AND_COLUMN_HEADERS",
                "prediction_blind": True, "sgstr_output_accessed": False, "query_accessed": False,
                "notes": "Dự thảo đối chiếu bằng ảnh PDF. Chờ người dùng phê duyệt.",
            },
            "review_details": [],
            "source_row_evidence": {
                "extracted_row_label": ctx["row_label"],
                "source_row_label": label_fixes.get(key),
                "source_row_bbox": ctx["source_bbox"],
                "source_values_in_chunk_order": observed,
                "evidence_image": f"annotation_evidence/{d}_{pg}.png",
                "source_pdf_sha256": source_hashes[r["source_file"]],
            },
        }
        evidence = record["source_row_evidence"]
        if key in value_errors or key == (2,32,1):
            record["annotation_status"] = "NEEDS_REVIEW"
            if key in value_errors:
                label,*actuals = value_errors[key]
                diff = [i for i, pair in enumerate(zip(observed,actuals)) if pair[0] != pair[1]]
                assert diff
                reason = "OCR_VALUE_MISMATCH_WITH_SOURCE_PDF"
                note = "Ít nhất một giá trị OCR khác số in trên PDF."
                evidence.update(source_row_label=label, pdf_values_in_column_order=actuals,
                                mismatched_value_indexes=diff)
            else:
                reason = "OCR_ROW_LABEL_MERGES_ADJACENT_SOURCE_ROWS"
                note = "Chunk ghép nhãn Phải thu về cổ tức và lợi nhuận được chia với Phải thu của người lao động. Cặp giá trị thuộc dòng Phải thu của người lao động."
                evidence.update(source_row_label="Phải thu của người lao động", pdf_values_in_column_order=observed,
                                evidence_image="annotation_evidence/more_32.png")
            record["review_details"].append({"reason_code":reason,"notes":note})
            evidence["pdf_header_periods"] = periods
            review.append(record)
            continue
        child = ("Giá gốc" if (d,pg) in {(1,23),(2,33)} else
                 "Giá trị ghi sổ" if (d,pg)==(2,32) else
                 "Số dư" if d==1 and pg==17 and pos in (9,10) else None)
        if child:
            basis = "PDF_VERIFIED_DATE_PARENT_AND_VALUE_CHILD_COLUMN"
            evidence["physical_financial_column_ordinals"] = [0,1] if child=="Số dư" else [0,2]
            evidence["evidence_image"] = (f"annotation_evidence/{d}_{pg}.png" if child=="Số dư"
                                          else f"annotation_evidence/more_{pg}.png")
        for i,v in enumerate(vs):
            date_header = {"raw_text": labels[i],"bbox": v["child_header_bbox"],"evidence_token_ids":[]}
            record["gold_value_period_mappings"].append({
                "value_index":i, "source_value":v["raw_value"], "source_value_bbox":v["source_bbox"],
                "source_column_ordinal":v["source_column_ordinal"],
                "parent_header": date_header if child else None,
                "child_header": {"raw_text":child,"bbox":None,"evidence_token_ids":[]} if child else date_header,
                "canonical_period":periods[i], "resolution_basis":basis,
            })
        draft.append(record)

assert len(draft)==70 and len(review)==15
assert len({r["chunk_id"] for r in draft+review}) == 85
assert not {r["chunk_id"] for r in draft+review} & {r["chunk_id"] for r in read(gold)}
assert hashlib.sha256(gold.read_bytes()).hexdigest()==before
assert all((out / r["source_row_evidence"]["evidence_image"]).is_file() for r in draft+review)
write(out / "value_period_gold_ocr_draft.jsonl", draft)
write(out / "NEEDS_REVIEW_OCR.jsonl", review)
print(Counter((r["source_file"], r["annotation_status"]) for r in draft+review))
print(Counter(d["reason_code"] for r in review for d in r["review_details"]))

