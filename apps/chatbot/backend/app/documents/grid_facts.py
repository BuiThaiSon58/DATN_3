"""On-demand balance sheet extraction for pages with missing table structure."""
from datetime import datetime
from functools import lru_cache
import os
import re
import shutil
import subprocess

from .finance import plain
from .storage import document_folder


@lru_cache(maxsize=32)
def scan(path, stamp, page, executable, version):
    import cv2
    import numpy as np
    import pymupdf

    with pymupdf.open(path) as pdf:
        sheet = pdf[page-1]
        if sheet.rect.get_area() > 900000:
            return "", None
        pix = sheet.get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
        a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
        b = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        for shape in [(80, 1), (1, 80)]:
            b -= cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, shape))
        data = subprocess.run([executable, "stdin", "stdout", "-l", "vie+eng", "--psm", "6"],
                              input=cv2.imencode(".png", 255-b)[1].tobytes(), capture_output=True,
                              check=True, timeout=10).stdout.decode("utf8")
        currency = next((i+1 for i, p in enumerate(pdf) if i < 12 and
                         re.search(r"ghi chep k.{0,6}toan.{0,35}\(vnd\)", plain(p.get_text()))), None)
        return data, currency


def extract(text, currency=None):
    header = plain("\n".join(text.splitlines()[:7]))
    if "bao cao tinh hinh tai chinh hop nhat" not in header:
        return
    if re.search(r"nghin|trieu|ty dong|usd|ngan dong", header):
        return
    if "don vi tinh: vnd" in header:
        currency = None
    elif not currency or "don vi tinh" in header:
        return
    dates = re.findall(r"(?<!\d)(\d{1,2}/\d{1,2}/20\d\d)\b", header)
    if len(dates) >= 2 and dates[-2] != dates[-1]:
        date = dates[-2]
        if datetime.strptime(date, "%d/%m/%Y") <= datetime.strptime(dates[-1], "%d/%m/%Y"):
            return
    else:
        m = re.search(r"tai ngay (\d+) thang (\d+) nam (20\d\d).*s[oe] cu[do]i ky", header)
        if not m:
            return
        date = "/".join(m.groups())
    day = datetime.strptime(date, "%d/%m/%Y").date().isoformat()
    for line in text.splitlines():
        label = plain(line)
        if re.match(r"tong cong tai san\b.*\b280\b", label):
            code = "280"
        elif re.search(r"\btien va .*khoan .*tien 110\b", label):
            code = "110"
        elif re.match(r"(?:iv|w)\.\s*hang\s*t[eo]n\s*kho\b", label):
            code = "140"
        else:
            continue
        values = re.findall(r"(?<![\d.,(-])\d{1,3}(?:[.,]\d{3}){2,}(?![\d.,)])", line)
        if not values or len(values) > 2 or len(set(re.findall(r"[.,]", values[0]))) != 1:
            continue
        if code == "110" and not re.search(r"110[° |—L]*" + re.escape(values[0]), line):
            continue
        if len(values) < 2 and code != "140":
            if code != "280" or not re.search(r"\b280\s*\|?\s*"+re.escape(values[0])+r"\s+\d", line):
                continue
        if code == "140" and (text.count(values[0]) < 2 or not re.search(re.escape(values[0])+r"\s*\|\s*[^|]*[0-9]", line)):
            continue
        yield code, day, values[0], line, currency


def recover_rows(root, doc, report, rows, plans):
    if report["scope"] != "CONSOLIDATED" or not report["company"] or not doc.startswith("doc_"):
        return []
    path = document_folder(root, doc) / (doc + ".pdf")
    if not path.is_file():
        return []
    exe = os.getenv("TESSERACT_CMD") or shutil.which("tesseract") or "C:/Program Files/Tesseract-OCR/tesseract.exe"
    found = []
    pages = {}
    for r in rows:
        if r["document_id"] == doc and 0 < (r.get("page") or 0) <= 12:
            pages.setdefault(r["page"], []).append(r)
    for page, group in pages.items():
        body = plain(" ".join(r["text"] for r in group))
        if not re.search("tai san ngan|tinh hinh tai chinh|tai san dai han|tai san a. tai san", body[:650]):
            continue
        try:
            text, currency = scan(path, path.stat().st_mtime_ns, page, exe, "grid-v1")
            facts = list(extract(text, currency))
        except (ImportError, OSError, subprocess.SubprocessError, ValueError, RuntimeError):
            continue
        for code, day, value, line, note in facts:
            for metric, period in plans:
                if code not in metric.code.split("|") or period.get("date") != day:
                    continue
                ctx = dict(statement_type="BALANCE_SHEET", row_label=metric.label, code=code,
                           unit="VND", evidence_periods=[period], values=[dict(raw_value=value, period=period)])
                found.append({**group[0], "chunk_id": f"{doc}_p{page:04}_grid_{code}", "text": line,
                              "context": ctx, "document_metadata": report, "origin": "grid_ocr",
                              "source_location": {"page": page}, "rank": None, "base_score": None,
                              "chunk_type": "table_row", "currency_page": note})
    return found


def fact_rows(rows, overlays, reports, plans, candidates):
    """Include matching out-of-window facts and conflicts before resolving a unit."""
    from .finance import assess
    from src.retrieval.retriever import source_location
    known = {r["chunk_id"] for r in candidates}
    for row in rows:
        key = row["chunk_id"]
        if key in known or row["chunk_type"] != "table_row":
            continue
        ctx = overlays.get(key, row["context"])
        candidate = {**row, "context": ctx}
        if any(assess(candidate, m, p) or (ctx.get("native_conflict") and m.matches(ctx))
               for m, p in plans):
            yield {**candidate, "origin": "fact", "rank": None, "base_score": None,
                   "source_location": source_location(row), "document_metadata": reports[row["document_id"]]}
