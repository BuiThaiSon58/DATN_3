"""Recover quarter columns only when the OCR parent spans the first pair of years."""
import json
import os
from pathlib import Path

from .finance import plain, quarter_period


def restore(ctx, words):
    years = ctx.get("column_headers") or []
    values = ctx.get("values") or []
    if (len(years) != 4 or years[:2] != years[2:] or len(values) != 4
            or not all(str(y).isdigit() and len(str(y)) == 4 for y in years)
            or not 2000 < int(years[0]) <= 2099 or int(years[0]) != int(years[1])+1
            or any((v.get("period") or {}).get("type") != "YEAR" or
                   str(v["period"].get("label")) != str(y) or v.get("parent_header")
                   for v, y in zip(values, years))):
        return
    boxes = [v["child_header_bbox"] for v in values]
    centers = [(b["left"]+b["right"])/2 for b in boxes]
    if any(a >= b for a, b in zip(centers, centers[1:])):
        return
    top = min(b["top"] for b in boxes)
    h = max(b["bottom"]-b["top"] for b in boxes)
    parents = sorted((w for w in words if top-4*h <= w["top"] < top-h/2
                      and w["top"]+w["height"] <= top+3), key=lambda w: w["left"])
    found = []
    for a,b in zip(parents, parents[1:]):
        if abs(a["top"]-b["top"]) > h/2 or b["left"]-a["left"]-a["width"] > h:
            continue
        center = (a["left"]+b["left"]+b["width"])/2
        if min(a["confidence"], b["confidence"]) < 70:
            continue
        if centers[0] < center < centers[1] and plain(a["text"]) == "quy":
            q = plain(b["text"])
            if q in ("i","ii","iii","iv","1","2","3","4"):
                found.append((q,a["top"]))
        if centers[2] < center < centers[3] and plain(a["text"]) in ("luy","lity") and plain(b["text"]) == "ke":
            found.append(("ytd",a["top"]))
    if len(found) != 2 or found[0][0] == "ytd" or found[1][0] != "ytd" or abs(found[0][1]-found[1][1]) > h:
        return
    periods = [quarter_period(f"quy {found[0][0]}/{year}") for year in years[:2]]
    periods += [dict(type="RANGE", start=p["start"][:4]+"-01-01", end=p["end"]) for p in periods]
    mapped = [dict(v, period=p, period_label=p.get("label") or p["start"]+" – "+p["end"])
              for v,p in zip(values,periods)]
    return dict(ctx, values=mapped, evidence_periods=periods, period_source="ocr_parent_geometry")


def recover(folder, chunks):
    pages, result = {}, {}
    for row in chunks:
        ctx = row["context"]
        if (ctx.get("statement_type") != "INCOME_STATEMENT" or not ctx.get("structured_table_validated")
                or len(ctx.get("values") or []) != 4):
            continue
        try:
            page = row["page"]
            if page not in pages:
                pages[page] = []
                cache = folder / "chunks" / "ocr_cache" / folder.name
                if os.name == "nt":
                    cache = Path("\\\\?\\" + str(cache.resolve()))
                files = list(cache.glob(f"p{page:04d}_*.json"))
                if len(files) == 1:
                    pages[page] = json.loads(files[0].read_text("utf8"))["words"]
            corrected = restore(ctx, pages[page])
            if corrected:
                result[row["chunk_id"]] = corrected
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            continue
    return result
