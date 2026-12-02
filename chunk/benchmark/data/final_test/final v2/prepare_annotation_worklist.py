import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

out = Path(__file__).resolve().parent
base = out.parent
comparison = json.loads((out / "comparison.json").read_text(encoding="utf-8"))

def records(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def table_rows(folder, kind, pdf):
    return [r for r in records(folder / f"chunks_{kind}.jsonl")
            if r["source_file"] == pdf and r["chunk_type"] == "table_row"]

def compact(value):
    if value is not None:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

def page_link(cell, pdf, page):
    cell.hyperlink = f"../pdf/{quote(pdf)}#page={page}"
    cell.style = "Hyperlink"

def bbox_overlap(a, b):
    overlap = max(0, min(a["bottom"], b["bottom"]) - max(a["top"], b["top"]))
    height = min(a["bottom"] - a["top"], b["bottom"] - b["top"])
    return height > 0 and overlap / height >= 0.5

wb = Workbook()
summary = wb.active
summary.title = "Tong hop"
source = wb.create_sheet("Doi chieu dong nguon")
queue = wb.create_sheet("Duyet 85 dong OCR")
values = wb.create_sheet("Duyet tung gia tri")
summary.append(["PDF", "Trang PDF", "Native raw", "Native clean", "OCR raw", "OCR clean",
                "Shared", "OCR-only", "Native-only", "Delta clean", "Trang native", "Trang OCR"])
source.append(["PDF", "Trang PDF", "Phan loai", "Chunk ID", "Row label trich xuat",
               "Gia tri theo thu tu", "Row bbox", "Xac minh dong nguon", "Ghi chu"])
queue.append(["PDF", "Trang PDF", "Chunk ID", "Trang thai worklist", "Phan loai",
              "Row label trich xuat", "Raw text", "Table title", "Statement type", "Unit",
              "Row bbox", "Localization status", "Geometry source", "Rotation",
              "Header path / groups", "Evidence periods", "Can kiem tra chung geometry",
              "Row label theo PDF", "Financial values OK", "Source column alignment OK",
              "Geometry OK", "Temporal provenance OK", "Quyet dinh cua nguoi duyet", "Ghi chu"])
values.append(["PDF", "Trang PDF", "Chunk ID", "Value index (0-based)", "Source index serialized",
               "Raw value", "Source column ordinal", "Raw temporal header", "Parent header",
               "Extracted period label", "Extracted period object", "Value bbox",
               "Child header bbox", "Parent header bbox", "Gia tri theo PDF",
               "Cot theo PDF", "Ky Gold da xac minh", "Bang chung ky / ghi chu"])
results = []
seen_ocr = set()
for item in comparison["pdfs"]:
    pdf = item["pdf"]
    assert digest(base / "pdf" / pdf) == comparison["source_pdf_sha256"][pdf]
    ocr_dir = out / "runs" / Path(pdf).stem
    native = table_rows(base / "chunks", "clean", pdf)
    ocr = table_rows(ocr_dir, "clean", pdf)
    native_pages = sorted({r["page"] for r in native})
    ocr_pages = sorted({r["page"] for r in ocr})
    assert not set(native_pages) & set(ocr_pages), "Same-page comparison required"
    native_raw = table_rows(base / "chunks", "raw", pdf)
    ocr_raw = table_rows(ocr_dir, "raw", pdf)
    assert (len(native_raw), len(native), len(ocr_raw), len(ocr)) == (
        item["raw_v1"], item["clean_v1"], item["raw_ocr"], item["clean_ocr"])
    processing = {r["page"]: r for r in records(ocr_dir / "page_processing.jsonl")}
    assert len(processing) == item["pages"]
    assert all(r["ocr_status"] == "SUCCESS" for r in processing.values())

    result = dict(item, shared=0, ocr_only=len(ocr), native_only=len(native),
                  native_table_pages=native_pages, ocr_table_pages=ocr_pages)
    results.append(result)
    summary.append([pdf, item["pages"], len(native_raw), len(native), len(ocr_raw), len(ocr),
                    0, len(ocr), len(native), len(ocr)-len(native),
                    ", ".join(map(str, native_pages)), ", ".join(map(str, ocr_pages))])
    for label, row in sorted([("NATIVE_ONLY", r) for r in native] + [("OCR_ONLY", r) for r in ocr],
                             key=lambda pair: (pair[1]["page"], pair[1]["chunk_id"])):
        ctx = row["context"]
        page = row["page"]
        row_id = row["chunk_id"]
        source.append([pdf, page, label, row_id, ctx.get("row_label"),
                       " | ".join(str(v.get("raw_value")) for v in ctx["values"]),
                       compact(ctx.get("source_bbox")), None, None])
        page_link(source.cell(source.max_row, 2), pdf, page)
        if label == "NATIVE_ONLY":
            continue
        assert row_id not in seen_ocr and row["text_source"] == "ocr"
        seen_ocr.add(row_id)
        peers = [other["chunk_id"] for other in ocr if other["page"] == page and
                 other["chunk_id"] != row_id and bbox_overlap(ctx["source_bbox"], other["context"]["source_bbox"])]
        pg = processing[page]
        queue.append([pdf, page, row_id, "PENDING_REVIEW", label, ctx.get("row_label"), row["text"],
                      ctx.get("table_title"), ctx.get("statement_type"), ctx.get("unit"),
                      compact(ctx.get("source_bbox")), ctx.get("localization_status"), pg.get("geometry_source"),
                      pg.get("applied_rotation"), compact({k: ctx.get(k) for k in
                      ("column_headers", "header_groups", "composite_headers", "multi_row_header_status")}),
                      compact(ctx.get("evidence_periods")), " | ".join(peers) or None])
        page_link(queue.cell(queue.max_row, 2), pdf, page)
        for index, val in enumerate(ctx["values"]):
            values.append([pdf, page, row_id, index, val.get("value_index"),
                           val.get("raw_value"), val.get("source_column_ordinal"),
                           val.get("raw_temporal_header"), val.get("parent_header"),
                           val.get("period_label"), compact(val.get("period")),
                           compact(val.get("source_bbox")), compact(val.get("child_header_bbox")),
                           compact(val.get("parent_header_bbox"))])
            page_link(values.cell(values.max_row, 2), pdf, page)

summary.append(["TONG 3 PDF", sum(r["pages"] for r in results), 20, 20, 85, 85, 0, 85, 20, 65])
guide = wb.create_sheet("Huong dan", 0)
for line in [
    "Final v2 | Worklist giai doan 1",
    "Doi chieu cung PDF va so trang vat ly (bat dau tu 1). Cac tap trang co table_row native va OCR khong giao nhau.",
    "OCR-only / Native-only phan loai theo ung vien co cau truc giua hai lan chunking. Phan loai chua xac minh dung sai tren PDF.",
    "Mo link tai cot Trang PDF. Neu trinh doc PDF khong nhay den trang, dung so trang vat ly ghi trong bang.",
    "Duyet 85 dong OCR: kiem tra nhan, gia tri, can cot, vi tri nguon, ky; ghi nhan va quyet dinh sau khi xem PDF.",
    "Duyet tung gia tri: kiem tra raw value va cot tren PDF, sau do dien ky Gold va bang chung. Ky trich xuat chi de tham chieu.",
    "Value index trong worklist la vi tri 0-based trong context.values; cot Source index serialized ghi gia tri neu chunk co field nay.",
    "Geometry: toa do pixel dau ra OCR 250 DPI. Can kiem tra lai neu co chunk khac cung trang chong theo truc doc.",
    "Khong suy ra ordinal cot vat ly tu vi tri trong danh sach values khi co cot trong hoac header nhieu tang.",
    "Day la worklist, chua phai Gold. PENDING_REVIEW khong phai nhan Gold chinh thuc.",
]:
    guide.append([line])
guide.column_dimensions["A"].width = 125
for ws in wb.worksheets:
    ws.freeze_panes = "D2" if ws in (source, queue, values) else "A2"
    if ws != guide:
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            number = col[0].column
            max_len = max(len(str(c.value)) for c in col if c.value is not None)
            ws.column_dimensions[get_column_letter(number)].width = min(52, max(19, max_len + 2))
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
            ws.row_dimensions[row[0].row].height = 44 if ws in (source, queue, values) else 30
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor="203D55")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 35

path = out / "final_v2_annotation_worklist.xlsx"
wb.save(path)
verified = load_workbook(path, read_only=True)
assert verified[source.title].max_row == 106
assert verified[queue.title].max_row == 86
assert verified[values.title].max_row == 171
verified.close()
for name, expected in comparison["original_chunk_artifact_sha256"].items():
    assert digest(base / "chunks" / name) == expected
report = {
    "stage": 1,
    "source_population": {"pdfs": len(json.loads((base/"chunks/manifest.json").read_text(encoding="utf-8-sig"))["pdf_sha256"]), "companies": len({r["company"] for r in json.loads((base/"independent_metadata.json").read_text(encoding="utf-8-sig"))})},
    "selection_basis": comparison["selection"],
    "matching_rule": "Same source PDF and physical page are required. Page sets are disjoint for every selected PDF. Counts are emitted candidates pending PDF verification.",
    "pdfs": results,
    "ocr_worklist_pending": len(seen_ocr),
    "value_checks": values.max_row - 1,
    "ocr_rows_flagged_vertical_overlap": sum(bool(row[16]) for row in queue.iter_rows(min_row=2, values_only=True)),
    "worklist_sha256": digest(path),
}
(out / "source_row_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))

