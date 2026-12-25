"""Prefer PDF-bound metadata. Record field origins separately from the frozen OCR data."""
import re

from src.provenance.query_provenance import QUARTER_RE
from .finance import plain, quarter_period


def _statement_quarter(rows):
    """Require the same first closing date in two distinct early page headers."""
    headers = {}
    for row in rows:
        page = row.get("page")
        if page and 2 <= page <= 6:
            headers.setdefault(page, row["text"][:450])
    ends = {("31", 3): 1, ("30", 6): 2, ("30", 9): 3, ("31", 12): 4}
    periods = []
    for header in headers.values():
        # OCR may corrupt letters in “Tại ngày … tháng … năm …”. Keep digits exact.
        match = re.search(
            r"\bt[a4]i\s+ng\w{2,4}\s+(\d{1,2})\s+th[a-z]{2,5}\s+(\d{1,2})\s+n[ai5]m\s+(20\d{2})\b",
            plain(header),
        )
        if match:
            quarter = ends.get((match[1], int(match[2])))
            if not quarter:
                return None
            periods.append(f"{match[3]}-Q{quarter}")
    return periods[0] if len(periods) >= 2 and len(set(periods)) == 1 else None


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
    file_period = f"{quarter[2]}-Q{quarter[1]}" if quarter else None
    if (origins.get("period") == "cover" and file_period and fields["period"] != file_period
            and file_period == _statement_quarter(rows)):
        fields["period"] = file_period
        origins["period"] = "statement_headers+filename"
    fill("period", file_period, "filename")
    fill("scope", "CONSOLIDATED" if "_hopnhat" in name or "_hop_nhat" in name else "SEPARATE" if "_congtyme" in name else None, "filename")
    return dict(**fields, origins=origins)
