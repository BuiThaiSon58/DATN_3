"""Prefer PDF-bound metadata. Record field origins separately from the frozen OCR data."""
import re

from src.provenance.query_provenance import QUARTER_RE
from .finance import plain, quarter_period


def report_info(name, rows):
    meta = rows[0].get("document_metadata") or {}
    period = meta.get("reporting_period_detail") or meta.get("reporting_period")
    fields = dict(company=meta.get("company"), scope=meta.get("scope"),
                  period=period.get("label") if isinstance(period, dict) else period)
    origins = {k: "index" for k, v in fields.items() if v}
    cover = plain(" ".join(r["text"][:2000] for r in rows if r.get("page") in (1, 2))[:9000])
    titles = plain(" ".join({r["context"].get("table_title") or "" for r in rows}))
    name = plain(name)
    ticker = re.match(r"^(?:[0-9]+_+)?([a-z]{3})_+", name)
    quarter = re.search(r"_q([1-4])_(20\d\d)(?:_|\.)", name)

    def fill(key, value, origin):
        if value and not fields[key]:
            fields[key] = value
            origins[key] = origin

    issuers = {"FPT": r"cong ty (?:co phan|cp) fpt\b|fpt corporation",
               "HPG": r"cong ty (?:co phan|cp) tap doan hoa phat",
               "VNM": r"cong ty (?:co phan|cp) sua viet nam"}
    hits = [code for code, pattern in issuers.items() if re.search(pattern, cover)]
    if len(hits) == 1:
        fill("company", hits[0], "cover")
    for text, origin in [(cover, "cover"), (titles, "table_title")]:
        scopes = set(re.findall(r"bao cao (?:tai chinh|ket qua hoat dong kinh doanh|tinh hinh tai chinh) (hop nhat|rieng)", text))
        if len(scopes) == 1:
            fill("scope", "CONSOLIDATED" if "hop nhat" in scopes else "SEPARATE", origin)
    quarters = {quarter_period(m[0])["label"] for m in QUARTER_RE.finditer(cover)}
    if len(quarters) == 1:
        fill("period", quarters.pop(), "cover")
    fill("company", ticker[1].upper() if ticker else None, "filename")
    fill("period", f"{quarter[2]}-Q{quarter[1]}" if quarter else None, "filename")
    fill("scope", "CONSOLIDATED" if "_hopnhat" in name or "_hop_nhat" in name else "SEPARATE" if "_congtyme" in name else None, "filename")
    return dict(**fields, origins=origins)
