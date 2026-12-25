"""Generate the same answer, provenance and citations for JSON and SSE clients."""

from collections.abc import AsyncIterator
import logging
import re
import asyncio
import httpx
import json

from starlette.concurrency import run_in_threadpool
from src.sgstr.integration import canonical_key

from .config import get_settings
from .conversation import rewrite, validate_plan
from .verification import guarded
from .documents.finance import amount, plain, requested, period_text
from .web_search import lookup, route
from .documents.search import grounded_prompt, search_documents
from .documents.storage import storage_root
from .providers import ProviderError, stream_demo, stream_gemini, stream_ollama, stream_openai
from .schemas import ChatMessage, ChatRequest

logger = logging.getLogger(__name__)


async def suggest_followup(request):
    """Classify only short ambiguous references. The model cannot submit a fact or edit."""
    settings = get_settings()
    provider = request.provider or settings.default_provider
    question = request.messages[-1].content
    if (provider == "demo" or len(question) > 160 or re.search(r"\d", question)
            or not re.search(r"\b(?:o tren|vua roi|ban truoc|doan truoc|luc nay)\b", plain(question))):
        return None
    prompt = ("Phân loại câu sau. Chỉ trả JSON có một trường action với REVISE_ANSWER nếu cần diễn đạt lại, "
              "CONTINUE_TASK nếu muốn tiếp tục, NEW_QUERY nếu khác hoặc chưa rõ. Câu hỏi: " + question)
    generate = {"ollama": stream_ollama, "gemini": stream_gemini, "openai": stream_openai}[provider]
    model = request.model or getattr(settings, provider+"_model")
    try:
        async with asyncio.timeout(5):
            response = ""
            async for piece in generate(settings, [ChatMessage(role="user", content=prompt)], model, 0):
                response += piece
                if len(response) > 200:
                    return None
        plan = json.loads(response)
        if plan in ({"action":"REVISE_ANSWER"}, {"action":"CONTINUE_TASK"}):
            return plan["action"]
    except (ValueError, TimeoutError, ProviderError, httpx.HTTPError):
        return None
    return None


def trace(stage: str, title: str, detail: str, source: str) -> dict:
    return dict(type="trace", stage=stage, status="complete", title=title, detail=detail, source=source)


def demo_evidence(evidence: list[dict], requested: list[dict]) -> str:
    if not evidence:
        return "Chưa tìm thấy bằng chứng phù hợp trong các PDF đã chọn."
    first = evidence[0]
    if not first["values"]:
        return f"**Trích đoạn phù hợp nhất** [1]\n\n{first['excerpt']}"
    keys = {canonical_key(period) for period in requested}
    values = [v for v in first["values"] if canonical_key(v["period"]) in keys]
    label = first["row_label"] or first["excerpt"].split("|")[0].strip()
    lines = [f"**{label}** [1]"]
    if keys and len({canonical_key(v["period"]) for v in values}) < len(keys):
        lines.append("Chưa thể xác định đủ các kỳ bạn hỏi từ dòng này. Bảng ghi nhận các giá trị sau.")
        values = first["values"]
    for value in values or first["values"]:
        period = value["period"]
        dates = period.get("date") or f"{period['start']} – {period['end']}"
        lines.append(f"- {dates} · **{value['raw_value']} {first['unit'] or ''}**")
    return "\n\n".join(lines)


async def answer(request: ChatRequest) -> AsyncIterator[dict]:
    settings = get_settings()
    provider = request.provider or settings.default_provider
    question = request.messages[-1].content
    web, hybrid = route(question, request.web_search, request.document_ids)
    if not web or provider not in ("openai", "gemini"):
        if request.web_search == "on" and provider not in ("openai", "gemini"):
            raise ProviderError("Chọn Gemini hoặc GPT để tìm trên web.")
        if request.document_ids and not hybrid:
            request = request.model_copy(update={"document_ids": [], "messages": request.messages[-1:]})
        async for event in _standard_answer(request):
            yield event
        return
    model = request.model or getattr(settings, f"{provider}_model")
    if not getattr(settings, f"{provider}_api_key"):
        raise ProviderError("Chưa cấu hình API key cho nhà cung cấp đã chọn.")
    if hybrid:
        async for event in _standard_answer(request):
            yield event
        yield dict(type="chunk", content="\n\n**Bối cảnh từ web**\n\n")
    else:
        yield dict(type="meta", provider=provider, model=model)
    yield trace("web_search", "Đang tra cứu web", "Chỉ gửi câu hỏi hiện tại để tìm nguồn.", provider)
    try:
        text, items, suggestions = await lookup(settings, provider, model, question, hybrid)
    except (ProviderError, httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
        note = str(exc) if isinstance(exc, ProviderError) else "Không thể xác minh phản hồi tra cứu web."
        yield trace("web_search", "Tra cứu web chưa thành công", note, provider)
        if not hybrid and request.web_search == "auto" and not route(question, "off", [True])[1]:
            yield dict(type="chunk", content="Mình chưa tra cứu được Web ở lượt này.\n\n")
            fallback = request.model_copy(update={"document_ids": [], "messages": request.messages[-1:]})
            try:
                async for event in _standard_answer(fallback):
                    if event["type"] != "meta":
                        yield event
            except (ProviderError, httpx.HTTPError):
                yield dict(type="chunk", content="Model hiện cũng chưa phản hồi được. Bạn có thể thử lại sau hoặc chọn model khác.")
            return
        yield dict(type="chunk", content=note)
        return
    yield dict(type="web_sources", items=items, suggestions=suggestions)
    yield dict(type="chunk", content=text)
    yield trace("web_search", "Đã tra cứu web", f"{len(items)} trích dẫn web.", provider)


async def _standard_answer(request: ChatRequest) -> AsyncIterator[dict]:
    settings = get_settings()
    provider = request.provider or settings.default_provider
    model = request.model or {
        "ollama": settings.ollama_model, "gemini": settings.gemini_model,
        "openai": settings.openai_model, "demo": "demo",
    }[provider]
    temperature = request.temperature if request.temperature is not None else settings.llm_temperature
    messages = request.messages[-(2 * settings.history_turns + 1):]
    question = " ".join(messages[-1].content.split())
    if request.document_ids:
        question = rewrite(messages)
        if question != messages[-1].content.strip():
            yield trace("follow_up", "Câu hỏi sau khi bổ sung ngữ cảnh", question[:1000], "Các lượt hỏi cùng bộ PDF")
        # Only consult the chosen provider for unresolved synonyms. No PDF or history in this call.
        if (provider != "demo" and not requested(plain(question)) and
                re.search(r"\b(lai rong|loi nhuan rong|doanh so thuan|lai gop|ton kho|gia von)\b", plain(question))):
            prompt = ("Chỉ trả JSON với intent SINGLE_FACT, DERIVED, COMPARISON, ENUMERATION, SYNTHESIS "
                      "hoặc NARRATIVE và terms ánh xạ cụm nguyên văn sang mã chuỗi. "
                      "Ví dụ {\"intent\":\"SINGLE_FACT\",\"terms\":{\"lãi gộp\":\"20\"}}. "
                      "Lãi ròng 60, doanh số thuần 10, tồn kho 140, giá vốn 11. Câu hỏi: " + question)
            provider_fn = {"ollama": stream_ollama, "gemini": stream_gemini, "openai": stream_openai}[provider]
            try:
                async with asyncio.timeout(15):
                    raw = ""
                    async for part in provider_fn(settings, [ChatMessage(role="user", content=prompt)], model, 0):
                        raw += part
                        if len(raw) > 1500:
                            break
                proposal = validate_plan(raw, question)
                if proposal:
                    question, intent = proposal
                    yield trace("interpret", "Chuẩn hóa chỉ tiêu", question, intent)
                elif re.search(r"\b(doanh so thuan|gia von)\b", plain(question)):
                    yield trace("interpret", "Chưa xác nhận cách gọi", "Dùng từ điển chỉ tiêu.", provider)
            except (TimeoutError, ProviderError, httpx.HTTPError, ValueError):
                yield trace("interpret", "Dùng quy tắc phân tích", "Chưa nhận được đề xuất hợp lệ.", provider)
            question = re.sub(r"\bdoanh số thuần\b", "doanh thu thuần", question, flags=re.I)
    yield trace("extract_query", "Câu hỏi hiện tại", question[:1000], "Người dùng")
    yield dict(type="meta", provider=provider, model=model)
    yield trace("context", "Ngữ cảnh hội thoại", f"Sử dụng {len(messages)-1} tin nhắn trước.", "Lịch sử chat")
    if provider in {"ollama", "openai"} and not any(item.role == "system" for item in messages):
        messages = [ChatMessage(role="system", content=settings.system_prompt), *messages]

    if request.document_ids:
        try:
            result = await run_in_threadpool(search_documents, storage_root(), question, request)
        except FileNotFoundError as exc:
            raise ProviderError("Không tìm thấy chỉ mục của PDF đã chọn. Hãy tải lại PDF.") from exc
        except (ValueError, KeyError, OSError) as exc:
            logger.exception("Invalid PDF index")
            raise ProviderError("Không thể xác minh dữ liệu truy hồi của PDF.") from exc
        evidence = result.pop("evidence")
        result.pop("retrieval_ranks", None)  # full ranking is for offline diagnostics
        units = result.get("units", [])
        yield trace("constraints", "Ràng buộc truy xuất",
                    " · ".join(str(result["query_provenance"].get(k) or "Chưa xác định")
                               for k in ("company", "scope", "statement_type")),
                    "Doanh nghiệp · Phạm vi · Loại báo cáo")
        yield trace("plan", "Yêu cầu bằng chứng", f"{result.get('intent')} · {len(units)} chỉ tiêu theo kỳ · "
                    f"{len(result.get('documents', []))} PDF phù hợp", "Phân tích câu hỏi")
        for unit in units:
            yield trace("unit", f"{unit['id']} · {unit['label']}", period_text(unit["period"]) +
                        " · " + ("Xung đột" if unit["conflict"] else unit["status"]), "Kiểm tra bằng chứng")
            if unit.get("relation"):
                operands = unit["relation"]["operands"]
                yield trace("relation", "Đối chiếu dòng tổng và dòng thành phần",
                            " · ".join(f"Mã {code} = {amount}" for code, amount in operands.items()),
                            "Khớp" if unit["relation"]["matches"] else "Chênh lệch")
        for src in evidence:
            origin = {"unit": "Tìm theo chỉ tiêu", "table": "Cùng bảng", "page": "Dự đoán trang",
                      "context": "Ngữ cảnh bổ sung",
                      "query": "Câu hỏi gốc"}.get(src.get("origin"), "PDF")
            yield trace("source", f"[{src['number']}] {origin}", f"{src['file_name']} · trang {src['page']}",
                        f"Hạng {src['rank']}" if src.get("rank") else origin)
        mode = "bật" if request.sgstr else "tắt"
        depths = " → ".join(map(str, result.get("checked_depths", [])))
        yield trace("retrieval", "Truy hồi bằng chứng PDF",
                    f"Chọn {len(evidence)} đoạn từ {result['pool_size']} ứng viên BM25."
                    + (f" Đã xét Top {depths}." if depths else ""),
                    f"{result['ranking']} · SG-STR {mode}")
        check = result["period_check"]
        if check["coverage"] is not None:
            yield trace("period_check", "Đối chiếu kỳ của số liệu bảng",
                        f"Độ phủ kỳ {check['coverage']:.0%}. Còn thiếu {len(check['missing_periods'])} kỳ.",
                        "Ánh xạ giá trị và kỳ trong các nguồn được chọn")
        yield dict(type="retrieval", **result)
        yield dict(type="citations", items=evidence)
        if result.get("notice"):
            yield dict(type="chunk", content=result["notice"])
            return
        if result.get("units"):
            by_chunk = {source["chunk_id"]: source for source in evidence}
            overview = result.get("intent") == "SYNTHESIS"
            sections = {
                "INCOME_STATEMENT": "Kết quả kinh doanh",
                "BALANCE_SHEET": "Tài sản và nguồn vốn",
                "CASH_FLOW": "Dòng tiền",
            }
            shown = set()
            missing = []
            verified = [u for u in units if u["value"] is not None]
            if overview and verified:
                profits = [u for u in verified if u["code"] == "60"
                           and (amount(u["value"], u["unit"]) or 0) > 0]
                if len(profits) == 1:
                    profit = profits[0]
                    ref = by_chunk[profit["chunk_id"]]["number"]
                    yield dict(type="chunk", content=f"Doanh nghiệp ghi nhận lợi nhuận sau thuế dương "
                               f"trong {period_text(profit['period'])} [{ref}]."
                               + (" Một số chỉ tiêu còn thiếu căn cứ để đánh giá đầy đủ." if len(verified) < len(units) else "")
                               + "\n\n")
            for index, unit in enumerate(result["units"]):
                source = by_chunk.get(unit["chunk_id"])
                label = unit["label"]
                period = period_text(unit["period"])
                code = str(source.get("code") or "").strip() if source else ""
                if unit["value"] is None and re.fullmatch(r"\d{2,3}[a-zA-Z]?", code):
                    label = f"{label} (mã số {code})"
                line = f"**{label}** ({period})"
                if unit["value"] is not None:
                    origin = " theo giải trình quý" if unit.get("commentary") else ""
                    line += f" là **{unit['value']} {unit['unit']}**{origin} [{source['number']}]"
                    if unit.get("joint_source"):
                        line += f" [{by_chunk[unit['joint_source']]['number']}]"
                    if re.search("trang nao|o dau", plain(question)):
                        line += f" · trang thứ {source['page']} trong tệp PDF {source['file_name']}"
                elif source:
                    reason = "Các giá trị cho cùng kỳ chưa khớp nhau." if unit.get("conflict") else (
                        "Chưa xác nhận được giá trị." if "period" in unit.get("provided_information", []) else
                        "Chưa đủ căn cứ để xác nhận giá trị cho kỳ này.")
                    line += f". {reason}"
                    page = f"trang thứ {source['page']} trong tệp PDF {source['file_name']}"
                    if unit.get("location") == "direct":
                        line += f" Mình tìm thấy dòng chỉ tiêu ở {page} [{source['number']}]."
                    else:
                        line += f" Bạn có thể xem {page} [{source['number']}] để đối chiếu."
                else:
                    line += ". Chưa tìm được bằng chứng phù hợp cho chỉ tiêu này."
                if overview:
                    if unit["value"] is None:
                        missing.append(line)
                        continue
                    section = sections.get(unit.get("statement_type"), "Số liệu khác")
                    if section not in shown:
                        yield dict(type="chunk", content=("\n\n" if shown else "") + f"### {section}\n\n")
                        shown.add(section)
                    yield dict(type="chunk", content="- " + line + "\n")
                else:
                    yield dict(type="chunk", content=("\n\n" if index else "") + line)
            for calc in result.get("calculations", []):
                refs = " ".join(f"[{by_chunk[key]['number']}]" for key in dict.fromkeys(calc["sources"]))
                value = calc["value"] or "Không tính tỷ lệ vì mẫu số không dương."
                yield trace("calculation", calc["label"], value, "Decimal · " + refs)
                explanation = ""
                if calc["operation"] == "margin" and calc["value"]:
                    numerator = "Lợi nhuận gộp" if "gộp" in calc["label"] else "Lợi nhuận sau thuế"
                    explanation = f" {numerator} chia cho doanh thu thuần. Bình quân mỗi 100 đồng doanh thu thuần tạo ra {value.removesuffix('%')} đồng {numerator.lower()}."
                yield dict(type="chunk", content=f"\n\n**{calc['label']}** (tính từ PDF) đạt {value} {refs}.{explanation}")
            if missing:
                yield dict(type="chunk", content=("\n\n" if shown else "") +
                           "### Phần chưa đủ căn cứ\n\n" + "\n".join("- " + line for line in missing))
                missing_statements = {u["statement_type"] for u in units if u["value"] is None}
                if "CASH_FLOW" in missing_statements:
                    yield dict(type="chunk", content="\n\nCác số liệu hiện có chưa đủ để đánh giá dòng tiền từ hoạt động kinh doanh trong kỳ hỏi.")
            if result.get("intent") == "DERIVED" and not result.get("calculations"):
                yield dict(type="chunk", content="\n\nMình cần thêm số liệu đã xác nhận để tính chỉ tiêu bạn hỏi.")
            if len(verified) < len(units) or (
                    result.get("intent") == "DERIVED" and not result.get("calculations")):
                yield dict(type="chunk", content="\n\nNếu bạn gửi thêm số liệu hoặc trang báo cáo liên quan, "
                           "mình có thể đối chiếu và giúp bạn phân tích hoặc tính toán phần còn thiếu.")
            return
        if not evidence or provider == "demo":
            yield dict(type="chunk", content=demo_evidence(evidence, result["query_provenance"]["evidence_periods"]))
            return
        messages = [ChatMessage(role="system", content=settings.system_prompt), messages[-1].model_copy(update={
            "content": grounded_prompt(question, {**result, "evidence": evidence, "compact": provider == "ollama"}),
        })]

    if provider == "demo":
        iterator = stream_demo(messages)
    else:
        generate = {"ollama": stream_ollama, "gemini": stream_gemini, "openai": stream_openai}[provider]
        iterator = generate(settings, messages, model, min(temperature, 0.2) if request.document_ids else temperature)
        if request.document_ids:
            yield trace("verify", "Kiểm tra trước khi hiển thị", "Đối chiếu số và trích dẫn theo từng đoạn.",
                        f"{provider} · temperature {min(temperature, 0.2):g}")
            iterator = guarded(iterator, evidence)
            if provider == "ollama":
                try:
                    async with asyncio.timeout(15):
                        async for part in iterator:
                            yield dict(type="chunk", content=part)
                except (TimeoutError, httpx.TimeoutException, ProviderError) as exc:
                    if isinstance(exc, ProviderError) and not isinstance(exc.__cause__, httpx.TimeoutException):
                        raise
                    yield trace("fallback", "Dừng diễn giải", type(exc).__name__, "PDF")
                    verified_text = "Chưa hoàn tất diễn giải. " + demo_evidence(
                        evidence, result["query_provenance"]["evidence_periods"])
                    yield dict(type="chunk", content=verified_text)
                return
    async for chunk in iterator:
        yield dict(type="chunk", content=chunk)
