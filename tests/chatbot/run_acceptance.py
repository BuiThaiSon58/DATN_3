"""Run frozen answer requirements through the real chat service with prebuilt corpus."""
import asyncio
import hashlib
import json
import re
import statistics
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from run_questions import ROOT, CORPUS, read, loader, ChatRequest, chat_service

OUT=ROOT/"results/chatbot/final_acceptance"
cases=json.loads((OUT/"benchmark_questions.json").read_text(encoding="utf8"))
def number(value):
    return str(value).replace(".","").replace(",","").replace("(","-").replace(")","").strip()
def check(case,events):
    answer="".join(e["content"] for e in events if e["type"]=="chunk")
    ret=next((e for e in events if e["type"]=="retrieval"),{})
    citations=next((e["items"] for e in events if e["type"]=="citations"),[])
    units=ret.get("units",[])
    refs={c["number"]:c for c in citations}
    checks={k:[] for k in ("numerical","temporal","unit","scope","citation")}
    if case.get("expected_abstention"):
        good=bool(ret.get("notice")) and not citations and not any(u.get("value") for u in units)
        return {"answer":answer,"retrieval":ret,"citations":citations,"abstention":good,
                "strict":good,"classification":"correct_abstention" if good else "incorrect_response"}
    if case["category"]=="policy":
        return {"answer":answer,"retrieval":ret,"citations":citations,"strict":None,"classification":"semantic_review_pending"}
    if "expected_values" in case:
        values=[number(u["value"]) for u in units if u.get("value") is not None]
        checks={"numerical":[v in values for v in case["expected_values"]]}
        return {"answer":answer,"retrieval":ret,"citations":citations,"checks":checks,"strict":None,
                "classification":"historical_numbers_present" if all(checks["numerical"]) else "historical_incomplete"}
    for f in case["expected_facts"]:
        matching=[u for u in units if u.get("code")==f["code"] and (u["period"].get("date") or u["period"].get("end"))==f["end"] and u["period"].get("start")==f["start"]]
        u=next((u for u in matching if u.get("value") is not None),None)
        numeric=bool(u and number(u["value"])==f["value"] and not u.get("conflict"))
        lines=[line for line in answer.splitlines() if u and u["label"] in line and number(u["value"]) in number(line)]
        checks["numerical"].append(numeric and bool(lines))
        checks["temporal"].append(bool(u and lines))
        checks["unit"].append(bool(u and u.get("unit")==f["unit"] and any("VND" in line for line in lines)))
        checks["scope"].append(bool(u and u.get("company")==case["expected_company"] and u.get("scope")==case["expected_reporting_scope"]))
        checks["citation"].append(bool(u and any(
            (c:=refs.get(int(n))) and c.get("chunk_id")==u.get("chunk_id") and c.get("file_name")==case["source_pdf"]
            and c.get("page")==f["page"] and not c.get("location_only")
            for line in lines for n in re.findall(r"\[(\d+)\]",line))))
    calc=case.get("expected_calculation")
    calculation=None if not calc else any(c["operation"]==calc["operation"] and c.get("value")==calc["value"] and calc["value"] in answer for c in ret.get("calculations",[]))
    completeness=all(checks["numerical"]) and calculation is not False
    strict=all(all(x) for x in checks.values()) and completeness
    classification="complete" if strict else "partial" if any(checks["numerical"]) else "incorrect_or_missing"
    if ret.get("notice"):classification="inappropriate_abstention"
    return dict(answer=answer,retrieval=ret,citations=citations,checks=checks,calculation=calculation,
                completeness=completeness,strict=strict,classification=classification)

async def run(provider,on,subset_cases,suffix="", timeout_seconds=18):
    corpus=read(CORPUS if on else ROOT/"data/chunks/chunks.jsonl")
    label=f"{provider}-{'on' if on else 'off'}"
    file=OUT/(label+suffix+".jsonl")
    with file.open("x",encoding="utf8") as f:
        for case in subset_cases:
            subset=[r for r in corpus if r["source_file"]==case["source_pdf"]]
            assert subset
            req=ChatRequest(provider=provider,model="qwen3:4b-q4_K_M" if provider=="ollama" else None,
                            temperature=0,web_search="off",sgstr=on,document_ids=["doc_"+"a"*64],
                            messages=[{"role":"user","content":case["question"]}])
            events=[];first=None;started=time.perf_counter();error=None
            with loader(subset),patch.object(chat_service,"stream_ollama",wraps=chat_service.stream_ollama) as model:
                try:
                    async with asyncio.timeout(timeout_seconds):
                        async for e in chat_service.answer(req):
                            if e["type"]=="chunk" and first is None:first=time.perf_counter()-started
                            events.append(e)
                except Exception as exc:error=f"{type(exc).__name__}: {str(exc)[:200]}"
                calls=model.call_count
            result=check(case,events)
            result.update(case_id=case["case_id"],category=case["category"],split=case["split"],provider=provider,sgstr=on,
                          model_calls=calls,stages=[e.get("stage") for e in events if e["type"]=="trace"],error=error,
                          latency_ms=1000*(time.perf_counter()-started),first_content_ms=None if first is None else 1000*first)
            if error:result.update(strict=None,classification="execution_error")
            f.write(json.dumps(result,ensure_ascii=False)+"\n");f.flush()
    print(label,len(subset_cases),flush=True)

async def main():
    assert chat_service.get_settings().ollama_base_url.rstrip("/") in ("http://localhost:11434","http://127.0.0.1:11434")
    for on in (False,True):await run("demo",on,cases)
    # Actual production routing with fixed local model; policy cases exercise text generation.
    subset=[c for c in cases if c["category"]=="policy" or c["case_id"] in ("A04","A06","A07","A09")]
    for on in (False,True):await run("ollama",on,subset)

if __name__=="__main__":asyncio.run(main())
