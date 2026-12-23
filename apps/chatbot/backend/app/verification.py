"""Buffer one paragraph at a time before exposing PDF-grounded claims to SSE."""
import re

from src.provenance.query_provenance import DATE_RE, QUARTER_RE, extract_query_provenance
from src.sgstr.integration import canonical_key
from .documents.finance import plain, requested


CITE = re.compile(r"\[\s*(?:số\s*)?(\d{1,3})\s*\]", re.I)
MONEY = re.compile(r"(?<!\w)(?:-|\()?\d+(?:[.,]\d+)*\)?(?:\s*(?:ty dong|trieu dong|nghin dong|vnd|dong|%))?")
DENIAL = re.compile(r"khong (?:the|co|du)|chua (?:co|du|the|xac dinh)|mau thuan")


def verify_paragraph(text, evidence):
    text = CITE.sub(lambda m: "[" + m[1] + "]", text.strip())
    numbers = {int(n) for n in CITE.findall(text)}
    lookup = {r["number"]: r for r in evidence if not r.get("location_only")}
    if not numbers or not numbers <= lookup.keys():
        return None
    body = plain(CITE.sub("", text).replace("*", ""))
    if DENIAL.search(body):
        return None
    for sentence in re.split(r"(?<=[.!?])\s+(?!\[)|\n", text):
        bare = plain(CITE.sub("", sentence).replace("*", ""))
        refs = {int(n) for n in CITE.findall(sentence)}
        if not refs and re.search(r"\d", bare):
            return None
        matching = [lookup[i] for i in refs]
        for metric in requested(bare):
            matching = [row for row in matching if (metric.matches(row) if row.get("row_label")
                        else plain(metric.label) in plain(row["excerpt"]))]
            if not matching:
                return None
        periods = extract_query_provenance(bare)["evidence_periods"]
        numbers_only = DATE_RE.sub("", QUARTER_RE.sub("", bare))
        tokens = MONEY.findall(numbers_only)
        if periods and tokens:
            # A matching amount and a matching date in two different columns are insufficient.
            if len(periods) != 1 or len(QUARTER_RE.findall(bare)) > 1:
                return None
            matching = [dict(row, excerpt="", values=[v for v in row.get("values", [])
                        if canonical_key(v.get("period")) == canonical_key(periods[0])])
                        for row in matching]
        else:
            tokens = MONEY.findall(bare)
        for token in tokens:
            if not any(_supports(token, row, check_dates=not periods) for row in matching):
                return None
    return text


def _supports(token, row, check_dates=True):
    # Preserve sign and scale. Reject a substring of a longer amount.
    ctx = plain(row["excerpt"])
    fields = [ctx]
    for v in row.get("values", []):
        p = v.get("period") or {}
        fields.append(plain(str(v["raw_value"]) + " " + (row.get("unit") or "")))
        for key in ("date", "start", "end"):
            if check_dates and p.get(key):
                fields.append("/".join(p[key].split("-")[::-1]))
    pattern = r"(?<![\d(\-])(?<!\d[.,])" + re.escape(token) + r"(?!\d|[.,]\d)"
    return any(re.search(pattern, value) for value in fields)


async def guarded(iterator, evidence):
    buffer = ""
    sent = False
    async for chunk in iterator:
        buffer += chunk
        while "\n\n" in buffer:
            paragraph, buffer = buffer.split("\n\n", 1)
            checked = verify_paragraph(paragraph, evidence)
            if checked:
                yield ("\n\n" if sent else "") + checked
                sent = True
        if len(buffer) > 10000:
            break
    checked = verify_paragraph(buffer, evidence) if len(buffer) <= 10000 else None
    if checked:
        yield ("\n\n" if sent else "") + checked
    elif not sent:
        source = next((r for r in evidence if r.get("page")), None)
        hint = f" Có thể kiểm tra trang thứ {source['page']} trong tệp PDF [{source['number']}]." if source else ""
        yield "Chưa xác minh được câu trả lời từ các nguồn đã chọn." + hint
