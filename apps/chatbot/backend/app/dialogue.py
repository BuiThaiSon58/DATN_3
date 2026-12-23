"""Session-only task transitions. PDF facts are immutable snapshots of server results."""
from datetime import datetime, timezone
from decimal import Decimal
import re
from uuid import uuid4

from .documents import finance as f
from .documents.search import _load_documents
from .supplied_data import DATE, PAGE, NUMBER, metric_for, parse_rows, period_key, periods
from src.provenance.query_provenance import extract_query_provenance


def key(code, period):
    return code + ":" + period_key(period)


def transition(task, state):
    task["status"] = state
    task["updated_at"] = datetime.now(timezone.utc).isoformat()
    task.setdefault("transitions", []).append(dict(status=state, at=task["updated_at"]))


def begin(chat, request, user, assistant):
    result = assistant.get("retrieval") or {}
    if not result.get("units") or result.get("continuation"):
        if result.get("notice") or (result and result.get("documents")):
            chat.pop("active_task_id", None)
        return
    reports = list(result.get("reports", {}).values())
    provenance = result.get("query_provenance", {})
    report = reports[0] if reports else {}
    task_id = uuid4().hex
    task = dict(task_id=task_id, conversation_id=chat["id"], original_message_id=user["id"],
                question=user["content"], intent=result["intent"], document_ids=sorted(request.document_ids),
                documents=result.get("documents", request.document_ids), sgstr=request.sgstr,
                company=provenance.get("company") or report.get("company"),
                scope=provenance.get("scope") or report.get("scope"),
                reporting_period=provenance.get("reporting_period") or report.get("period"),
                units=result["units"], facts={}, pending=[], revisions=[], extra_sources=[],
                source_message_id=assistant["id"], calculations=result.get("calculations", []))
    transition(task, "CREATED")
    transition(task, "IN_PROGRESS")
    for unit in task["units"]:
        if unit["value"] is None:
            continue
        value = f.amount(unit["value"], unit["unit"])
        if value is not None:
            k = key(unit["code"], unit["period"])
            task["facts"][k] = dict(code=unit["code"], period=unit["period"], value=str(value),
                                    source="PDF_VERIFIED", chunk_id=unit["chunk_id"],
                                    joint_source=unit.get("joint_source"), message_id=assistant["id"])
    finish(task)
    chat.setdefault("tasks", {})[task_id] = task
    chat.update(schema_version=1, active_task_id=task_id)
    assistant.update(task_id=task_id, task_status=task["status"])


def finish(task):
    derived_ids = {c.get("unit_id") for c in task["calculations"]}
    task["missing"] = [u["id"] for u in task["units"]
                       if key(u["code"], u["period"]) not in task["facts"] and u["id"] not in derived_ids]
    task["conflicts"] = [k for k, fact in task["facts"].items() if fact["source"] == "CONFLICTED"]
    for unit in task["units"]:
        k = key(unit["code"], unit["period"])
        if unit["conflict"] and k not in task["conflicts"]:
            task["conflicts"].append(k)
    transition(task, "WAITING_FOR_DATA" if task["missing"] or task["conflicts"] or task["pending"]
               else "COMPLETED")


def classify(question, task):
    text = f.plain(question)
    if not task and not re.search(r"\d[.,]\d{3}|bo sung|\d\s*(?:vnd|trieu|ty)\b", text) and "\n" not in question:
        return "NEW_QUERY"
    if re.search(r"^(huy|dung) (nhiem vu|phan tich|yeu cau)", text):
        return "CANCEL"
    if re.search(r"\b(?:la gi|khai niem|cong thuc)\b", text) and not re.search(r"\d[.,]\d{3}", text) and "\n" not in question:
        return "GENERAL_CHAT"
    if re.search(r"\b(sua|dinh chinh|toi nham|chinh lai|sai roi)\b", text):
        return "CORRECT_DATA"
    if re.search(r"\b(kiem tra lai|xac minh|doi chieu)\b", text):
        return "VERIFY_DATA"
    if task and task["pending"] and "?" not in text and re.search(r"luy ke|thang dau|quy|nam 20|ngay|20\d\d", text):
        try:
            _, _, remainder = periods(text)
        except ValueError:
            return "CLARIFICATION"
        if not NUMBER.search(remainder) and not re.search(r"\b(?:fpt|vnm|hpg)\b", text):
            return "CLARIFICATION"
    if supplied_message(question):
        return "PROVIDE_DATA"
    if re.search(r"trinh bay lai|viet lai|tom tat lai|rut gon|dang bang|doi dinh dang", text):
        return "REVISE_ANSWER"
    if re.search(r"tiep tuc|lam tiep|quay lai|phan tich tiep|nhan xet tiep", text):
        return "CONTINUE_TASK"
    if re.search(r"^(so nay|chi tieu nay|cac so nay|phan con thieu|con thieu gi|o trang nao)", text):
        return "FOLLOW_UP"
    return "NEW_QUERY"


def supplied_message(question):
    text = f.plain(question)
    if re.search(r"(?:^|\s)(?:-|—|n/a|chua ro)$", text) and metric_for(text, f.BY_CODE):
        return True
    if re.search(r"\d[.,]\d{3}", text) and metric_for(text, f.BY_CODE):
        return True
    if re.search(r"\b(?:cau hoi moi|nhiem vu moi|hay danh gia|phan tich tinh hinh)\b", text):
        return False
    if re.search(r"\b(bao nhieu|the nao|la gi|so sanh|tinh giup|ma so nao)\b", text) and "\n" not in question:
        return False
    rest = PAGE.sub("", f.QUARTER_RE.sub("", DATE.sub("", text)))
    rest = re.sub(r"\b(?:nam )?20\d\d\b|\b\d+ thang\b", "", rest)
    return bool(re.search(r"bo sung|du lieu toi gui", text) or
                (NUMBER.search(rest) and (metric_for(text, f.BY_CODE) or
                 re.search(r"^ma (so )?\d|^\d[\d.,]*\s*(vnd|ty|trieu|$)", rest))) or
                ("\n" in question and re.search(r"\d[.,]\d{3}", text)))


def verify_page(task, row, period, documents, sources):
    """Only a unique structured row with a proven period can confirm user input."""
    if not documents or not row["page"]:
        return None
    index, names, overlay, applied = documents
    metric = f.BY_CODE[row["code"]]
    matches = []
    for item in index.chunks:
        if item["chunk_type"] != "table_row" or item.get("page") != row["page"]:
            continue
        meta = item.get("document_metadata") or {}
        if item["document_id"] not in task["documents"] or any(
                task.get(k) and meta.get(k) and task[k] != meta[k] for k in ("company", "scope")):
            continue
        ctx = overlay.get(item["chunk_id"], item["context"])
        if not ctx.get("structured_table_validated") or ctx.get("statement_type") != metric.statement:
            continue
        for value, _, _ in f.assess({**item, "context": ctx}, metric, period):
            matches.append((value, item, ctx))
    if len(matches) != 1:
        return None
    value, item, ctx = matches[0]
    chunk = item["chunk_id"]
    if not any(s["chunk_id"] == chunk for s in sources):
        doc, page = item["document_id"], item["page"]
        source = dict(number=len(sources)+1, origin="page", document_id=doc, file_name=names[doc],
                      page=page, chunk_id=chunk, url=f"/api/documents/{doc}/pdf#page={page}",
                      excerpt=item["text"][:1500], row_label=ctx["row_label"], code=ctx.get("code"),
                      unit=ctx.get("unit"), chunk_type="table_row", sgstr_applied=chunk in applied,
                      values=ctx["values"], location_only=False)
        sources.append(source)
        task["extra_sources"].append(source)
    return dict(value=str(value), chunk_id=chunk)


def merge(task, row, period, value, correction, pdf):
    k = key(row["code"], period)
    old = task["facts"].get(k)
    if old:
        task["revisions"].append(old)
    fact = dict(row, period=period, value=value, source="USER_PROVIDED")
    del fact["values"], fact["periods"]
    if old and old.get("chunk_id"):
        pdf = dict(value=old.get("pdf_value", old["value"]), chunk_id=old["chunk_id"],
                   joint_source=old.get("joint_source"))
    if pdf:
        fact.update(pdf_value=pdf["value"], chunk_id=pdf["chunk_id"], joint_source=pdf.get("joint_source"))
        fact["source"] = "USER_PROVIDED_VERIFIED" if value == pdf["value"] else "CONFLICTED"
    elif old and not correction and (old["value"] != value or old["source"] == "CONFLICTED"):
        fact.update(source="CONFLICTED", previous=old["value"])
    task["facts"][k] = fact


def apply_rows(task, rows, correction, request, root, sources, issues):
    documents = None
    if any(row["page"] for row in rows) and len(task["documents"]) == 1:
        try:
            documents = _load_documents(root, request.model_copy(update={"document_ids": task["documents"]}))
        except (OSError, ValueError, KeyError):
            issues.append("Chưa mở được chỉ mục để đối chiếu trang PDF.")
    for row in rows:
        labels = row["periods"]
        if len(labels) != len(row["values"]) or len(set(map(period_key, labels))) != len(labels):
            task["pending"] = [r for r in task["pending"] if r["code"] != row["code"]] + [row]
            continue
        task["pending"] = [r for r in task["pending"] if r["code"] != row["code"]]
        for period, value in zip(labels, row["values"]):
            pdf = verify_page(task, row, period, documents, sources)
            if row["page"] and not pdf:
                issues.append(f"{f.BY_CODE[row['code']].label} ({f.period_text(period)}) chưa được xác nhận "
                              f"trên trang thứ {row['page']} của tệp PDF bạn chỉ định.")
            merge(task, row, period, value, correction, pdf)


def compute(task):
    blocked = {key(u["code"], u["period"]) for u in task["units"] if u["conflict"]}
    facts = {k: v for k,v in task["facts"].items() if v["source"] != "CONFLICTED" and k not in blocked}
    derived = []
    def add(label, result, keys):
        derived.append(dict(label=label, value=result, source="DERIVED", inputs=keys,
                            origins=[facts[k]["source"] for k in keys]))

    for unit in task["units"]:
        code, period = unit["code"], unit["period"]
        k = key(code, period)
        if code == "C20" and k not in facts and k not in blocked and period.get("label", "")[-2:] in ("Q2","Q3","Q4"):
            from datetime import date, timedelta
            start = period["start"][:4] + "-01-01"
            prior = (date.fromisoformat(period["start"])-timedelta(days=1)).isoformat()
            keys = [key(code, dict(start=start, end=end)) for end in (period["end"], prior)]
            if all(i in facts for i in keys) and k not in task["facts"] and task["company"] and task["scope"]:
                value = Decimal(facts[keys[0]]["value"]) - Decimal(facts[keys[1]]["value"])
                add("Dòng tiền kinh doanh " + f.period_text(period), fmt(value)+" VND", keys)
                derived[-1]["unit_id"] = unit["id"]
    if task["intent"] == "DERIVED":
        inputs = [dict(code=v["code"], period=v["period"], value=v["value"], unit="VND",
                       label=f.BY_CODE[v["code"]].label, document_id=task["task_id"], chunk_id=k,
                       conflict=False) for k,v in facts.items()]
        for calc in f.computations(f.plain(task["question"]), inputs):
            if calc["value"] is not None:
                add(calc["label"], calc["value"], calc["sources"])
        task["calculations"] = derived
        return
    for k, fact in facts.items():
        period = fact["period"]
        if fact["code"] == "60":
            base = key("10", period)
            if base in facts and Decimal(facts[base]["value"]) > 0:
                add("Biên lợi nhuận sau thuế " + f.period_text(period),
                    ratio(fact["value"], facts[base]["value"]), [k, base])
        if fact["code"] == "300":
            base = key("270|280", period)
            if base in facts and Decimal(facts[base]["value"]) > 0:
                add("Nợ phải trả trên tổng tài sản tại " + f.period_text(period),
                    ratio(fact["value"], facts[base]["value"]), [k, base])
    for code in sorted({fact["code"] for fact in facts.values()}):
        group = sorted((k for k,v in facts.items() if v["code"] == code), key=lambda k: period_key(facts[k]["period"]))
        if len(group) != 2:
            continue
        a, b = (facts[k] for k in group)
        p, q = a["period"], b["period"]
        if not (p.get("date") and q.get("date")) and not (
                p.get("start") and q.get("start") and p["start"][4:] == q["start"][4:] and p["end"][4:] == q["end"][4:]):
            continue
        old, new = Decimal(a["value"]), Decimal(b["value"])
        if old > 0:
            add(f"{f.BY_CODE[code].label} từ {f.period_text(p)} đến {f.period_text(q)}",
                ratio(new-old, old), group)
    task["calculations"] = derived


def ratio(a, b):
    return f"{Decimal(a)*100/Decimal(b):.2f}%".replace(".", ",")


def fmt(value):
    return f"{Decimal(value):,.0f}".replace(",", ".")


def compose(task, sources, issues, action, text):
    refs = {s["chunk_id"]: s["number"] for s in sources}
    facts = task["facts"]
    labels = {"USER_PROVIDED": "Bạn cung cấp", "USER_PROVIDED_VERIFIED": "Bạn cung cấp, đã khớp PDF",
              "PDF_VERIFIED": "PDF", "CONFLICTED": "Cần đối chiếu"}
    def origin(fact):
        return labels[fact["source"]] + "".join(
            f" [{refs[c]}]" for c in [fact.get("chunk_id"), fact.get("joint_source")] if c in refs)

    lines = []
    if action in ("PROVIDE_DATA", "CORRECT_DATA", "CLARIFICATION"):
        lines.append("Mình đã tiếp nhận phần bổ sung và đối chiếu với yêu cầu trước.\n")
    lines.extend(issues)
    brief = action == "REVISE_ANSWER" and re.search(r"rut gon|tom tat|ngan gon", text)
    if facts and not brief:
        lines.extend(["", "| Chỉ tiêu | Kỳ | Giá trị (VND) | Nguồn |", "|---|---|---:|---|"])
    for fact in facts.values():
        label = f.BY_CODE[fact["code"]].label
        period = f.period_text(fact["period"])
        value = fmt(fact["value"])
        if fact["source"] == "CONFLICTED":
            other = fact.get("pdf_value") or fact.get("previous")
            value = f"Bạn nhập {value}, " + ("PDF " if fact.get("pdf_value") else "lần trước ") + fmt(other)
        if brief:
            lines.append(f"- {label} ({period}) · {value} VND · {origin(fact)}")
        else:
            lines.append(f"| {label} | {period} | {value} | {origin(fact)} |")
    if any(v.get("implicit_unit") for v in facts.values()):
        lines.append("\nCác số bạn gửi chưa ghi đơn vị được tạm hiểu là VND.")
    if task["calculations"]:
        lines.append("\n**Kết quả tính toán**\n")
    for calc in task["calculations"]:
        inputs = [facts[i] for i in calc["inputs"]]
        note = "theo số bạn cung cấp" if "USER_PROVIDED" in calc["origins"] else "đã đối chiếu PDF"
        citations = sorted({refs[c] for v in inputs for c in (v.get("chunk_id"), v.get("joint_source")) if c in refs})
        lines.append(f"- {calc['label']} · **{calc['value']}** ({note})" +
                     "".join(f" [{n}]" for n in citations))
    if task["conflicts"]:
        lines.append("\nCác số liệu mâu thuẫn đã được giữ riêng và loại khỏi phép tính liên quan.")
    leverage = [c for c in task["calculations"] if c["label"].startswith("Nợ phải trả trên tổng")]
    if len(leverage) == 2:
        old, new = sorted(leverage, key=lambda c: c["inputs"][0])
        change = Decimal(new["value"][:-1].replace(",", ".")) - Decimal(old["value"][:-1].replace(",", "."))
        if change:
            direction = "giảm" if change < 0 else "tăng"
            lines.append(f"\nTheo hai tỷ lệ trên, tỷ trọng nợ trong tổng tài sản {direction}. "
                         "Để đánh giá khả năng thanh toán còn cần đối chiếu tài sản và nợ đến hạn.")
    missing = [u for u in task["units"] if u["id"] in task["missing"]]
    if missing:
        lines.append("\n**Còn thiếu** " + ", ".join(u["label"].lower() + " (" + f.period_text(u["period"]) + ")" for u in missing) + ".")
    for row in task["pending"]:
        label = f.BY_CODE[row["code"]].label
        prompt = "ngày chốt" if f.BY_CODE[row["code"]].statement == "BALANCE_SHEET" else "khoảng thời gian (riêng quý hay lũy kế)"
        lines.append(f"\nBạn cho biết {prompt} của từng giá trị **{label}** theo thứ tự đã gửi được không?")
    if any(u["code"] == "C20" and "-Q" in u["period"].get("label", "") for u in missing) and not task["pending"]:
        lines.append("\nĐể tính dòng tiền riêng quý, cần hai số lũy kế đến cuối quý và cuối quý trước trong cùng năm và cùng phạm vi.")
    return "\n".join(lines).strip()


def resume(chat, request, message_id, root, suggestion=None):
    tasks = chat.get("tasks", {})
    task = tasks.get(chat.get("active_task_id"))
    question = request.messages[-1].content
    text = f.plain(question)
    action = suggestion or classify(question, task)
    if action in ("NEW_QUERY", "GENERAL_CHAT"):
        return None
    if action == "CONTINUE_TASK" and ("quay lai" in text or "truoc" in text):
        choices = [t for t in tasks.values() if t != task and t["status"] != "CANCELLED" and
                   t["document_ids"] == sorted(request.document_ids) and t["sgstr"] == request.sgstr]
        if len(choices) > 1:
            choices = [t for t in choices if t.get("company") and t["company"].lower() in text]
        if len(choices) != 1:
            return {"content": "Bạn muốn tiếp tục yêu cầu nào? Hãy ghi rõ doanh nghiệp, kỳ và chỉ tiêu."}
        task = choices[0]
    if not task or task["status"] == "CANCELLED" or task["document_ids"] != sorted(request.document_ids) or task["sgstr"] != request.sgstr:
        if action in ("PROVIDE_DATA", "CORRECT_DATA", "CLARIFICATION") or supplied_message(question):
            return {"content": "Bạn muốn dùng các số liệu này cho doanh nghiệp, kỳ và yêu cầu nào?"}
        return None
    if action == "CANCEL":
        transition(task, "CANCELLED")
        return {"content": "Mình đã dừng nhiệm vụ này."}
    tickers = set(re.findall(r"\b[A-Z]{3}\b", question)) - {"VND","PDF","ROA","ROE","EPS","USD","III","EUR","JPY","CNY","DTT"}
    context = extract_query_provenance(question, {task.get("company") or "", "FPT", "HPG", "VNM", *tickers})
    if tickers - {task.get("company")} or any(context.get(k) and context[k] != task.get(k) for k in ("company","scope")):
        if action == "CORRECT_DATA":
            return {"content": "Phạm vi hoặc doanh nghiệp đã thay đổi. Hãy chọn PDF tương ứng để xác minh lại các chỉ tiêu."}
        return {"content": "Dữ liệu này khác doanh nghiệp hoặc phạm vi đang phân tích. Bạn muốn bắt đầu yêu cầu mới nào?"}
    original = next(m for m in chat["messages"] if m["id"] == task["source_message_id"])
    sources = [*original["sources"], *task["extra_sources"]]
    if action == "FOLLOW_UP" and "trang" in text:
        candidates = [s for s in sources if s["chunk_id"] in {u.get("chunk_id") for u in task["units"]}]
        if len(candidates) == 1:
            src = candidates[0]
            return dict(content=f"Bạn có thể xem trang thứ {src['page']} trong tệp PDF {src['file_name']} [{src['number']}].",
                        sources=sources)
        return dict(content="Bạn muốn xem trang của chỉ tiêu nào?")
    rows, issues = [], []
    try:
        if action == "CLARIFICATION":
            days, spans, _ = periods(text)
            for row in task["pending"]:
                if len(task["pending"]) > 1 and metric_for(text, {row["code"]}) is None:
                    continue
                labels = days if f.BY_CODE[row["code"]].statement == "BALANCE_SHEET" else spans
                if labels:
                    rows.append(dict(row, periods=labels, clarification_id=message_id))
        elif action in ("PROVIDE_DATA", "CORRECT_DATA", "VERIFY_DATA"):
            rows, issues = parse_rows(question, task["units"], message_id)
            if action == "CORRECT_DATA" and not rows and not issues:
                code = metric_for(text, {u["code"] for u in task["units"]})
                days, spans, _ = periods(text)
                options = [(k,v) for k,v in task["facts"].items() if v["code"] == code
                           and v["source"] == "USER_PROVIDED"]
                if len(options) == 1 and code:
                    prior_key, prior = options[0]
                    labels = days if f.BY_CODE[code].statement == "BALANCE_SHEET" else spans
                    if len(labels) == 1 and key(code, labels[0]) not in task["facts"]:
                        rows.append(dict(prior, periods=labels, values=[prior["value"]],
                                         message_id=message_id, page=None))
                        task["revisions"].append(task["facts"].pop(prior_key))
            if not rows and action == "VERIFY_DATA":
                code = metric_for(text, {u["code"] for u in task["units"]})
                page = PAGE.search(text)
                for fact in task["facts"].values():
                    if fact["code"] == code and fact["source"] == "USER_PROVIDED":
                        rows.append(dict(fact, values=[fact["value"]], periods=[fact["period"]],
                                         page=int(page[1]) if page else fact.get("page")))
            if not rows:
                return {"content": " ".join(issues) or "Chưa ghép được dữ liệu với yêu cầu hiện tại. Bạn ghi rõ chỉ tiêu, kỳ và giá trị cần đối chiếu nhé."}
    except (ValueError, ArithmeticError):
        return {"content": "Bạn kiểm tra lại ngày, kỳ và định dạng số của dữ liệu bổ sung nhé."}
    chat["active_task_id"] = task["task_id"]
    transition(task, "RESUMED")
    transition(task, "IN_PROGRESS")
    apply_rows(task, rows, action == "CORRECT_DATA", request, root, sources, issues)
    compute(task)
    finish(task)
    derived_ids = {c.get("unit_id") for c in task["calculations"]}
    task["missing"] = [uid for uid in task["missing"] if uid not in derived_ids]
    units = []
    for u in task["units"]:
        fact = task["facts"].get(key(u["code"], u["period"]))
        source = fact["source"] if fact else "DERIVED" if u["id"] in derived_ids else "MISSING"
        conflict = u["conflict"] or source == "CONFLICTED"
        status = "PARTIAL" if conflict else "FULL" if source == "USER_PROVIDED_VERIFIED" else u["status"]
        units.append(dict(u, source_type=source, conflict=conflict, status=status))
    info = dict(continuation=True, task_id=task["task_id"], action=action, status=task["status"],
                units=units, calculations=task["calculations"], missing=task["missing"],
                conflicts=task["conflicts"], pending=[r["code"] for r in task["pending"]],
                query_provenance=original["retrieval"].get("query_provenance"))
    return dict(content=compose(task, sources, issues, action, text), retrieval=info, sources=sources)
