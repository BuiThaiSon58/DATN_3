"""Parse user-supplied rows without assigning PDF provenance."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, localcontext
import re

from .documents.finance import BY_CODE, QUARTER_RE, SCALES, plain, quarter_period

DATE = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)\b")
YEAR = re.compile(r"\b20\d{2}\b")
MONTHS = re.compile(r"\b(?:luy ke\s*)?(3|6|9|12)\s*thang\b")
SCALE = re.compile(r"\b(ty dong|trieu dong|nghin dong|ngan dong|vnd|(?<=\d )dong|(?<!cong )ty|trieu)\b")
PAGE = re.compile(r"\btrang\s*(?:thu\s*|pdf\s*)?(\d{1,5})\b")
NUMBER = re.compile(r"(?<![\w.,])(?:\(\s*[\d.,]+\s*\)|-?[\d]+(?:[.,]\d+)*)(?!\w)")
DAY = "POINT_IN_TIME"


def money(token, scale):
    """Vietnamese decimal comma, dot grouping. Reject malformed grouping."""
    text = token.replace(" ", "")
    negative = text.startswith(("-", "("))
    text = text.strip("()-")
    if len(text) > 32 or not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?", text):
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        value = Decimal(text.replace(".", "").replace(",", ".")) * scale
        if value != value.to_integral_value():
            return None
        return str(int(-value if negative else value))


def periods(text):
    """Return typed periods and remove temporal tokens before scanning amounts."""
    points, spans = [], []
    for d, m, y in DATE.findall(text):
        points.append(dict(type=DAY, date=date(int(y), int(m), int(d)).isoformat()))
    rest = DATE.sub(" ", text)
    if len(points) == 2 and re.search(r"\btu (?:ngay )?.*den\b", text):
        start, end = (p["date"] for p in points)
        if start >= end:
            raise ValueError("invalid range")
        spans.append(dict(type="CUSTOM_RANGE", start=start, end=end))
        points = []
    for match in QUARTER_RE.finditer(rest):
        spans.append(dict(quarter_period(match[0]), type="QUARTER"))
    rest = QUARTER_RE.sub(" ", rest)
    months = MONTHS.findall(rest)
    if months or re.search(r"\b(?:ca nam|nam 20\d\d)\b", rest):
        years = YEAR.findall(rest)
        if len(months) > 1 and len(months) != len(years):
            raise ValueError("ambiguous periods")
        for i, year in enumerate(years):
            month = int(months[i if len(months) > 1 else 0]) if months else 12
            last = monthrange(int(year), month)[1]
            spans.append(dict(type="YTD" if months else "ANNUAL", start=year+"-01-01",
                              end=f"{year}-{month:02}-{last:02}"))
        rest = YEAR.sub(" ", MONTHS.sub(" ", rest))
    return points, spans, rest


def period_key(p):
    return p.get("date") or p["start"] + "/" + p["end"]


def metric_for(line, codes):
    matches = []
    for code in codes:
        metric = BY_CODE[code]
        terms = [plain(metric.label), *metric.aliases.split("|")]
        if code == "C20":
            terms.extend(["dong tien kinh doanh", "dong tien hoat dong kinh doanh", "dong tien"])
        for term in terms:
            if term and re.search(r"\b" + re.escape(term) + r"\b", line):
                matches.append((len(term), code))
    if matches:
        return max(matches)[1]
    return None


def parse_rows(text, units, message_id):
    codes = {u["code"] for u in units}
    lines = [plain(line.replace("|", " ").replace("*", " ")) for line in text.splitlines() if line.strip()]
    if len(lines) > 100:
        return [], ["Hãy chia bảng thành các nhóm tối đa 100 dòng để đối chiếu."]
    rows, issues = [], []
    dates, ranges = [], []
    default_scale = 1
    # Headers and trailing date notes apply only to compatible rows.
    for line in lines:
        if metric_for(line, BY_CODE) or re.search(r"\bma(?: so)?\s*\d", line):
            continue
        days, intervals, _ = periods(line)
        dates.extend(days)
        ranges.extend(intervals)
        if match := SCALE.search(line):
            default_scale = scale_factor(match[1])
    for line in lines:
        code = metric_for(line, BY_CODE)
        if code and code not in codes:
            issues.append(f"{BY_CODE[code].label} nằm ngoài các chỉ tiêu đang xét.")
            continue
        try:
            days, intervals, body = periods(line)
        except ValueError:
            issues.append("Có ngày hoặc khoảng thời gian chưa hợp lệ. Bạn kiểm tra lại dòng này nhé.")
            continue
        if not code and not re.search(r"\bma(?: so)?\s*\d", line):
            continue
        if not code:
            raw_code = re.search(r"\bma(?: so)?\s*(\d{2,3})\b", line)
            choices = [k for k in codes if raw_code and raw_code[1] in k.lstrip("C").split("|")]
            if len(choices) != 1 or raw_code[1] == "20":
                issues.append("Cần tên chỉ tiêu để phân biệt mã dòng giữa các bảng.")
                continue
            code = choices[0]
        metric = BY_CODE[code]
        page = PAGE.search(body)
        page_no = int(page[1]) if page else None
        if printed := re.search(r"\b(\d{1,5})\s*\(trang in \d+\)", body):
            page_no = int(printed[1])
            body = body.replace(printed[0], " ")
        body = PAGE.sub(" ", re.sub(r"\(?trang in \d+\)?", " ", body))
        fields = NUMBER.findall(re.sub(r"\[\d+\]", " ", body))
        explicit = re.search(r"\bma(?: so)?\s*(\d{2,3})\b", body)
        if explicit and explicit[1] not in code.lstrip("C").split("|"):
            issues.append(f"Mã dòng của {metric.label} cần được kiểm tra lại.")
            continue
        if explicit and explicit[1] in fields:
            fields.remove(explicit[1])
        elif fields and len(fields) > 1 and fields[0] in code.lstrip("C").split("|") and len(fields) > len(days or intervals or dates or ranges):
            fields.pop(0)
        if not fields:
            continue
        scale = SCALE.search(body)
        if len({scale_factor(m[1]) for m in SCALE.finditer(body)}) > 1:
            issues.append(f"Hãy dùng cùng đơn vị cho các giá trị của {metric.label}.")
            continue
        factor = scale_factor(scale[1]) if scale else default_scale
        values = [money(token, factor) for token in fields]
        if None in values or "%" in body or re.search(r"\b(?:usd|eur|jpy|cny)\b", body):
            issues.append(f"Cần xác nhận giá trị và đơn vị VND của {metric.label}.")
            continue
        available = (days or dates) if metric.statement == "BALANCE_SHEET" else (intervals or ranges)
        if not available and not (days or intervals or dates or ranges) and len(values) == 1:
            available = [u["period"] for u in units if u["code"] == code]
        rows.append(dict(code=code, values=values, periods=available, page=page_no,
                         message_id=message_id, scale=factor, implicit_unit=not scale and default_scale == 1))
    return rows, issues


def scale_factor(name):
    return SCALES.get(name) or SCALES[name + " dong"]
