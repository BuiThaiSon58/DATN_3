"""Runtime financial units. No benchmark labels or query IDs."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
import re
import unicodedata

from src.provenance.query_provenance import QUARTER_RE, extract_query_provenance
from src.sgstr.integration import canonical_key, evidence_period


def plain(text):
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


@dataclass(frozen=True)
class Metric:
    code: str
    label: str
    pattern: str
    statement: str = "BALANCE_SHEET"
    aliases: str = ""

    def matches(self, context):
        return (self.matches_label(context, context.get("row_label")) or
                bool(context.get("native_partner") and self.matches_label(context, context["native_label"])))

    def matches_label(self, context, label):
        row = plain(label or "").strip(" .:_")
        row = re.sub(r"^[a-z]{1,4}[.,]\s*_?\s*", "", row)
        row = re.sub(r"\s+v[i]*\.\d+$", "", row)
        row = re.sub(r"\s*\([\d +=\-]+\)$", "", row)
        row = row.strip(" _")
        code = str(context.get("code") or "").strip()
        if context.get("statement_type") not in (None, "", self.statement):
            return False
        if code and code not in self.code.removeprefix("C").split("|") and not (
                self.code == "11" and re.fullmatch(r"VI+\d+", code) and row.endswith(" i1")):
            return False
        if self.code in ("140", "141") and not code:
            return False
        return bool(re.fullmatch(self.pattern, row))


INCOME = "INCOME_STATEMENT"
METRICS = [
    Metric("100", "Tài sản ngắn hạn", "tai san ngan han"),
    Metric("23", "Chi phí tài chính", "chi phi tai chinh", INCOME),
    Metric("25", "Chi phí bán hàng", "chi phi ban hang", INCOME),
    Metric("110", "Tiền và các khoản tương đương tiền", r"tien va (?:cac khoan )?tuong duong tien",
           aliases="tien va tuong duong tien"),
    Metric("111", "Tiền", "tien", aliases="tien mat"),
    Metric("112", "Các khoản tương đương tiền", r"(?:cac khoan )?tuong duong tien"),
    Metric("130", "Các khoản phải thu ngắn hạn", r"(?:cac khoan )?phai thu ngan han"),
    Metric("131", "Phải thu ngắn hạn của khách hàng", r"phai thu ngan han cua khach hang"),
    Metric("140", "Hàng tồn kho", "hang ton kho", aliases="ton kho"),
    Metric("141", "Giá gốc hàng tồn kho", "(?:gia goc )?hang ton kho"),
    Metric("142", "Dự phòng giảm giá hàng tồn kho", "du phong giam gia hang ton kho"),
    Metric("270|280", "Tổng tài sản", r"tong (?:cong )?tai san", aliases="tong cong tai san"),
    Metric("300", "Nợ phải trả", r"no\s*phai tra"),
    Metric("400", "Vốn chủ sở hữu", r"von chu so huu"),
    Metric("01", "Doanh thu bán hàng và cung cấp dịch vụ", "doanh thu (?:ve )?ban hang va cung cap dich vu", INCOME),
    Metric("02", "Các khoản giảm trừ doanh thu", "cac khoan giam tru(?: doanh thu)?", INCOME),
    Metric("10", "Doanh thu thuần", "doanh thu thuan(?: ve ban hang va cung cap dich vu)?", INCOME, "dtt"),
    Metric("11", "Giá vốn hàng bán", "gia von hang ban(?: va dich vu cung cap| i1)?", INCOME),
    Metric("20", "Lợi nhuận gộp", "loi nhuan gop(?: ve ban hang va cung cap dich vu)?", INCOME, "lai gop"),
    Metric("30", "Lợi nhuận thuần từ hoạt động kinh doanh", "loi nhuan thuan tu hoat dong kinh doanh", INCOME),
    Metric("40", "Lợi nhuận khác", "loi nhuan khac", INCOME),
    Metric("50", "Lợi nhuận trước thuế", "(?:tong )?loi nhuan (?:ke toan )?truoc thue", INCOME,
           "lntt|lai truoc thue|loi nhuan ke toan truoc thue"),
    Metric("51", "Chi phí thuế TNDN hiện hành", "chi phi thue (?:tndn|thu nhap doanh nghiep) hien hanh", INCOME),
    Metric("52", "Chi phí thuế TNDN hoãn lại", "chi phi thue (?:tndn|thu nhap doanh nghiep) hoan lai", INCOME),
    Metric("60", "Lợi nhuận sau thuế", "loi nhuan sau thue(?: thu nhap doanh nghiep| tndn)?", INCOME,
           "lnst|lai sau thue|lai rong|loi nhuan rong"),
    Metric("C20", "Lưu chuyển tiền thuần từ hoạt động kinh doanh",
           "(?:luu chuyen|dong) tien thuan tu hoat dong kinh doanh", "CASH_FLOW",
           "dong tien thuan tu hoat dong kinh doanh"),
]
BY_CODE = {m.code: m for m in METRICS}
FORMULAS = {"110": (("111", 1), ("112", 1)), "140": (("141", 1), ("142", 1)),
            "10": (("01", 1), ("02", -1)), "20": (("10", 1), ("11", -1)),
            "50": (("30", 1), ("40", 1)), "60": (("50", 1), ("51", -1), ("52", -1))}
SCALES = {"vnd": 1, "dong": 1, "nghin dong": 1000, "ngan dong": 1000,
          "trieu dong": 10**6, "ty dong": 10**9}


def amount(raw, unit):
    scale = SCALES.get(plain(unit or ""))
    text = str(raw).strip()
    if not scale or len(text) > 35 or not re.fullmatch(r"-?\d+(?:[.,]\d{3})*|\(\d+(?:[.,]\d{3})*\)", text):
        return None
    if re.search(r"[.,]", text) and len(re.split("[.,]", text.lstrip("-("))[0]) > 3:
        return None
    value = re.sub("[.,)]", "", text.replace("(", "-"))
    with localcontext() as ctx:
        ctx.prec = 50
        return Decimal(value) * scale


def intent(text, overview=False):
    if re.search("vi sao|tai sao|nguyen nhan|giai thich|ket luan|kiem toan vien", text):
        return "SYNTHESIS" if "bao quat" in text else "NARRATIVE"
    if overview or "tong hop" in text:
        return "SYNTHESIS"
    if re.search(r"\btang\b|giam bao nhieu|thay doi|phan tram|chenh lech|bien loi nhuan|ty le|%", text):
        return "DERIVED"
    if "so sanh" in text or "so voi" in text:
        return "COMPARISON"
    if re.search("liet ke|bao gom|gom nhung", text):
        return "ENUMERATION"
    return "SINGLE_FACT"


def requested(text, overview=False):
    if overview:
        return [BY_CODE[k] for k in ("10", "60", "50", "110", "270|280", "300", "400", "C20")]
    if re.search(r"thuyet minh|soat xet|co dong|chua phan phoi|thuoc ve|cua chu so huu|cuoi ky tren bao cao luu chuyen|tong tai san thue", text):
        return []
    if re.search("bien loi nhuan (?:rong|sau thue)|bien lnst", text):
        return [BY_CODE["10"], BY_CODE["60"]]
    if "bien loi nhuan gop" in text or "bien lai gop" in text:
        return [BY_CODE["10"], BY_CODE["20"]]
    explicit = re.findall(r"\bma(?: so)?\s*(\d{2,3})\b", text)
    if "ma" in text:
        explicit.extend(re.findall(r"\bma(?: so)?\s*\d{2,3}(?: va |, )(\d{2,3})\b", text))
    if explicit:
        return [m for m in METRICS if set(m.code.split("|")).intersection(explicit)]
    if "luu chuyen tien te" in text and "hoat dong kinh doanh" not in text:
        return []
    result = []
    # Match long labels first so that 110 does not request 112 as well.
    for metric in sorted(METRICS, key=lambda m: -len(m.label)):
        if metric.code == "111" and not re.search(r"^(?:so sanh )?tien [a-z]{3} (?:hop nhat|rieng|cong ty me) ", text):
            continue
        pattern = rf"\b(?:{plain(metric.label)}" + ("|" + metric.aliases if metric.aliases else "") + r")\b"
        if re.search(pattern, text):
            result.append(metric)
            text = re.sub(pattern, " ", text)
    return [m for m in METRICS if m in result]


def quarter_period(token):
    return extract_query_provenance(token)["evidence_periods"][0]


def periods_for(text, provenance, metric):
    periods = provenance["evidence_periods"]
    quarters = [quarter_period(m[0]) for m in QUARTER_RE.finditer(text)]
    points = [p for p in periods if p.get("date")]
    if metric.statement == "BALANCE_SHEET":
        if points:
            return points
        if len(periods) == 1 and "tu ngay" in text and "den ngay" in text:
            return [{"type": "POINT_IN_TIME", "date": periods[0][k]} for k in ("start", "end")]
    if quarters and not re.search("luy ke|thang dau|tu ngay", text):
        periods = list({q["label"]: q for q in quarters}.values())
        if len(periods) == 1 and re.search(r"cung ky|quy truoc", text):
            q = periods[0]["label"]
            year, number = int(q[:4]), int(q[-1])
            if "quy truoc" in text:
                year, number = (year, number-1) if number > 1 else (year-1, 4)
            else:
                year -= 1
            periods.append(quarter_period(f"Q{number}/{year}"))
    elif quarters and "luy ke" in text and not re.search("thang dau|tu ngay", text):
        q = quarters[-1]
        periods = [{"type": "RANGE", "start": q["start"][:4]+"-01-01", "end": q["end"]}]
    if metric.statement == "BALANCE_SHEET":
        return [{"type": "POINT_IN_TIME", "date": p["end"]} for p in periods if p.get("end")]
    return [p for p in periods if p.get("start")]


def period_text(p):
    def display_date(value):
        return "/".join(reversed(value.split("-")))

    if p.get("date"):
        return display_date(p["date"])
    quarter = re.fullmatch(r"(\d{4})-Q([1-4])", p.get("label") or "")
    if quarter:
        return f"quý {('I', 'II', 'III', 'IV')[int(quarter[2])-1]}/{quarter[1]}"
    if p.get("start") and p.get("end"):
        return f"{display_date(p['start'])} – {display_date(p['end'])}"
    return p.get("label") or "kỳ chưa xác định"


def assess(row, metric, period):
    """Return valid value–column pairs. A year-only label never proves a quarter."""
    ctx = row["context"]
    if row["chunk_type"] != "table_row" or not metric.matches(ctx) or ctx.get("native_conflict"):
        return []
    matches = []
    for i, value in enumerate(ctx.get("values") or []):
        p = evidence_period(value.get("period"))
        if not p or canonical_key(p) != canonical_key(period):
            continue
        number = amount(value.get("raw_value"), ctx.get("unit"))
        if number is not None:
            matches.append((number, i, str(value["raw_value"])))
    return matches


def join_header(row, candidates, metric, period):
    """Require matching table identity, validated headers and column index. No OCR repair."""
    ctx = row["context"]
    headers = ctx.get("column_headers") or []
    values = ctx.get("values") or []
    if not (ctx.get("structured_table_validated") and ctx.get("table_title") and
            headers and len(headers) == len(values) and ctx.get("statement_type") == metric.statement):
        return None
    page = row["source_location"]["page"]
    target = canonical_key(period)
    valid = {}
    for other in candidates:
        ref = other["context"]
        if (other["chunk_id"] == row["chunk_id"] or other["chunk_type"] != "table_row" or
                other["document_id"] != row["document_id"] or other["source_location"]["page"] != page or
                not ref.get("structured_table_validated") or ref.get("unit_scope") != "TABLE" or
                any(ctx.get(k) != ref.get(k) for k in ("statement_type", "table_title", "column_headers")) or
                len(ref.get("values") or []) != len(headers)):
            continue
        for col, value in enumerate(values):
            other_value = ref["values"][col]
            other_key = canonical_key(other_value.get("period"))
            if not other_key:
                continue
            unit = ctx.get("unit") or ref.get("unit")
            if ref.get("unit") and unit != ref["unit"]:
                continue
            # A conflicting date or year-only period is not a missing field.
            if value.get("period") and canonical_key(value["period"]) != other_key:
                continue
            if not value.get("period") and (len(set(headers)) != len(headers) or not headers[col]):
                continue
            number = amount(value.get("raw_value"), unit)
            if number is not None:
                valid.setdefault(col, {})[(other_key, unit)] = (number, value["raw_value"], other)
    matches = [(col, unit, data) for col, options in valid.items() if len(options) == 1
               for (key, unit), data in options.items() if key == target]
    return matches[0] if len(matches) == 1 else None


def verify_relation(rows, code, period):
    """Cross-check a reported total only. Never fabricate a missing row."""
    if code not in FORMULAS:
        return None
    fields = [code] + [k for k, _ in FORMULAS[code]]
    values = {}
    for row in rows:
        ctx = row["context"]
        k = ctx.get("code")
        if k not in fields:
            continue
        if not ctx.get("table_title") or not ctx.get("structured_table_validated"):
            continue
        for number, col, _ in assess(row, BY_CODE[k], period):
            table = (row["document_id"], row["source_location"]["page"], ctx["table_title"],
                     ctx.get("statement_type"), col, tuple(ctx.get("column_headers") or []))
            values.setdefault(table, {}).setdefault(k, []).append((number, row["chunk_id"]))
    confirmed = None
    for table in values.values():
        if any(len(table.get(k, [])) != 1 for k in fields):
            continue
        amounts = {k: table[k][0][0] for k in fields}
        if code == "140" and amounts["142"] > 0:
            continue
        if any(sign < 0 and amounts[k] < 0 for k, sign in FORMULAS[code]):
            continue
        total = sum(amounts[k] * sign for k, sign in FORMULAS[code])
        confirmed = {"matches": total == amounts[code], "sources": [table[k][0][1] for k in fields],
                     "operands": {k: str(v) for k, v in amounts.items()}}
        if not confirmed["matches"]:
            break
    return confirmed


def resolve(rows, metric, period, provenance, required=True):
    candidates, hints = [], []
    for r in rows:
        ctx = r["context"]
        meta = r.get("document_metadata") or {}
        if any(provenance.get(k) and meta.get(k) != provenance[k] for k in ("scope", "company")):
            continue
        if (r.get("base_score") == 0 or r["chunk_type"] != "table_row" or
                not metric.matches(ctx) or not r["source_location"].get("page")):
            continue
        if provenance.get("explicit_statement") and ctx.get("statement_type") != metric.statement:
            continue
        hints.append(r)
        candidates.extend((r, n, i, v) for n, i, v in assess(r, metric, period))
    joins = {}
    if not candidates:
        for row in hints:
            if row["context"].get("native_partner"):
                continue
            joint = join_header(row, rows, metric, period)
            if joint:
                col, scale, (n, raw, partner) = joint
                joins[row["chunk_id"]] = (scale, partner)
                candidates.append((row, n, col, str(raw)))
    conflict = len({n for _, n, _, _ in candidates}) > 1 or any(
        r["context"].get("native_conflict") and any(
            canonical_key(v.get("period")) == canonical_key(period)
            for v in r["context"].get("values") or []) for r in hints)
    source = hints[0] if hints else None
    unit = dict(label=metric.label, code=metric.code, period=period, statement_type=metric.statement,
                required=required, source_type="PDF", conflict=conflict, unit=None, value=None,
                company=provenance.get("company"), scope=provenance.get("scope"))
    if candidates and not conflict:
        source, _, col, value = candidates[0]
        unit.update(unit=source["context"].get("unit"), value=value, value_index=col)
        if source["context"].get("native_partner"):
            unit.update(native_joint=True, joint_source=source["context"]["native_partner"])
        if source["chunk_id"] in joins:
            scale, partner = joins[source["chunk_id"]]
            unit.update(unit=scale, joint_source=partner["chunk_id"])
    unit["chunk_id"] = source["chunk_id"] if source else None
    if source:
        unit["document_id"] = source.get("document_id")
        unit["matched_label"] = source["context"].get("native_label") or source["context"].get("row_label")
        unit["suggested_page"] = source["source_location"].get("page")
        available = ["metric", "page"]
        if plain(source["context"].get("unit") or "") in SCALES:
            available.append("unit")
        if any(canonical_key(v.get("period")) == canonical_key(period)
               for v in source["context"].get("values") or []):
            available.append("period")
        unit["available"] = available
    return source, unit


def annotate(unit):
    complete = unit["value"] is not None
    unit["status"] = "FULL" if complete else "PARTIAL" if unit["chunk_id"] else "NONE"
    unit["location_only"] = bool(not complete and unit["chunk_id"])
    available = unit.pop("available", ["page"] if unit["location_only"] else [])
    unit["provided_information"] = ["metric", "period", "value", "unit"] if complete else available
    reason = ("conflict" if unit["conflict"] else "estimated_page" if unit.get("location") == "estimated"
              else "unverified_column_or_value" if unit["location_only"] else "missing_metric")
    unit["missing_information"] = [] if complete else [
        k for k in ("metric", "period", "value", "unit") if k not in available]
    unit["partial_reason"] = None if complete else reason
    unit["potential_joint_with"] = ([unit["joint_source"]] if unit.get("joint_source") else
                                    (unit.get("relation") or {}).get("sources", []))


def support_matrix(rows, units, rules):
    """Assess individual candidates separately from the final group and conflict decision."""
    rows = list({r["chunk_id"]: r for r in rows}.values())
    matrix = {"chunks": [r["chunk_id"] for r in rows], "units": {}}
    for u in units:
        metric = BY_CODE[u["code"]]
        labels, partial = [], {}
        for i, row in enumerate(rows):
            key = row["chunk_id"]
            if u.get("commentary") and key == u["chunk_id"]:
                labels.append("FULL")
                continue
            if u.get("native_joint") and key in (u["joint_source"], u["chunk_id"]):
                native = key == u["joint_source"]
                labels.append("PARTIAL")
                partial[str(i)] = dict(provided_information=["metric", "value"] if native else ["period", "value", "unit"],
                                       missing_information=["period", "unit"] if native else ["metric"],
                                       potential_joint_with=[u["chunk_id"] if native else u["joint_source"]],
                                       partial_reason="native_ocr_alignment")
                continue
            if key == u.get("joint_source"):
                labels.append("PARTIAL")
                partial[str(i)] = dict(provided_information=["period", "unit"],
                                       missing_information=["metric", "value"],
                                       potential_joint_with=[u["chunk_id"]], partial_reason="same_table_header")
                continue
            if row["chunk_type"] != "table_row" or not metric.matches(row["context"]):
                labels.append("NONE")
                continue
            _, single = resolve([row], metric, u["period"], rules)
            annotate(single)
            labels.append(single["status"])
            if single["status"] == "PARTIAL":
                partial[str(i)] = {k: single[k] for k in ("provided_information", "missing_information",
                                                         "potential_joint_with", "partial_reason")}
                if key == u["chunk_id"] and u.get("joint_source"):
                    partial[str(i)]["potential_joint_with"] = [u["joint_source"]]
        matrix["units"][u["id"]] = dict(labels=labels, partial=partial, conflict=u["conflict"],
                                         location_only=u["location_only"])
    return matrix


def computations(text, units):
    """Only compute with verified numbers, consistent scope and unambiguous dates."""
    groups = {}
    for u in units:
        if u["value"] is None or u["conflict"]:
            continue
        number = amount(u["value"], u["unit"])
        if number is not None:
            groups.setdefault(u["code"], []).append((u, number))
    output = []

    def add(label, a, b, ratio):
        lhs, x = a
        rhs, y = b
        if lhs["document_id"] != rhs["document_id"] and not (
                lhs["company"] and lhs["company"] == rhs["company"] and
                lhs["scope"] and lhs["scope"] == rhs["scope"]):
            return
        diff = x-y
        if ratio == "difference":
            value = f"{diff:,.0f}".replace(",", ".") + " VND"
        elif y <= 0:
            value = None
        else:
            percent = (x if ratio == "margin" else diff) * 100 / y
            value = f"{percent:.2f}".replace(".", ",") + "%"
        output.append(dict(label=label, value=value, operation=ratio,
                           operands=[str(x), str(y)], sources=[lhs["chunk_id"], rhs["chunk_id"]]))

    if re.search(r"\bbien (?:loi nhuan|lai gop|lnst)\b", text):
        code = "20" if "gop" in text else "60"
        for profit in groups.get(code, []):
            for revenue in groups.get("10", []):
                if canonical_key(profit[0]["period"]) == canonical_key(revenue[0]["period"]):
                    label = "Biên lợi nhuận gộp" if code == "20" else "Biên lợi nhuận sau thuế"
                    add(label + " " + period_text(profit[0]["period"]), profit, revenue, "margin")
    elif re.search("tang|giam bao nhieu|thay doi|chenh lech|phan tram|%", text):
        for pairs in groups.values():
            if len(pairs) == 2:
                old, new = sorted(pairs, key=lambda p: p[0]["period"].get("end") or p[0]["period"]["date"])
                ratio = bool(re.search("tang truong|phan tram|%|ty le", text))
                add("Thay đổi " + new[0]["label"].lower(), new, old, "growth" if ratio else "difference")
    return output
