"""Run from repo root with python tests/chatbot/run_questions.py."""
import argparse
import asyncio
import hashlib
from collections import Counter
from statistics import mean
from datetime import datetime
import json
import re
import sys
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from apps.chatbot.backend.app import chat_service
from apps.chatbot.backend.app.documents import search
from apps.chatbot.backend.app.schemas import ChatRequest, RetrievalOptions
from src.retrieval.indexer import BM25Index

MODEL = "qwen3:4b-q4_K_M"
CORPUS = ROOT / "results/rq1_rq2/bm100-hard-soft-20261220_173711/chunks_sgstr_on.jsonl"


def read(path):
    with path.open(encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def loader(rows):
    # Bypass upload/storage only. No labels in the index or query.
    index = BM25Index(rows)
    names = {r["document_id"]: r["source_file"] for r in rows}
    return patch.object(search, "_load_documents", return_value=(index, names, {}, set()))


async def live(rows, output, opts):
    assert chat_service.get_settings().ollama_base_url.rstrip("/") in (
        "http://localhost:11434", "http://127.0.0.1:11434")
    with (output / "answers.jsonl").open("x", encoding="utf8") as out:
        for key, report, question, page, *expected in json.loads((HERE / "questions.json").read_text("utf8")):
            subset = [r for r in rows if r["document_id"].startswith("FPT_Baocaotaichinh_" + report)]
            assert len({r["document_id"] for r in subset}) == 1
            request = ChatRequest(provider="ollama", model=MODEL, temperature=0, web_search="off",
                                  **opts.model_dump(), messages=[{"role":"user","content":question}])
            start = time.monotonic()
            events = []
            first = None
            with loader(subset):
                try:
                    async for event in chat_service.answer(request):
                        if first is None and event["type"] == "chunk":
                            first = round(time.monotonic()-start, 3)
                        events.append(event)
                except Exception as exc:
                    events.append(dict(type="error", content=type(exc).__name__))
            text = "".join(e["content"] for e in events if e["type"] == "chunk")
            info = next((e for e in events if e["type"] == "retrieval"), {})
            citations = [s for e in events if e["type"] == "citations" for s in e["items"]]
            pages = {str(s["number"]): s["page"] for s in citations}
            result = dict(id=key, question=question, document=subset[0]["source_file"], page=page,
                          ttft=first, expected=expected, answer=text, sources=pages,
                          method="rules" if info.get("units") or info.get("notice") else MODEL,
                          seconds=round(time.monotonic()-start,2))
            if events[-1]["type"] == "error":
                result["check"] = events[-1]["content"]
            elif not expected:
                result["check"] = "refused" if info.get("notice") and not citations else "review"
            else:
                values = [v.replace("(", "-").replace(")", "").replace(".", "").replace(",", "")
                          for v in re.findall(r"\(?-?\d+(?:[.,]\d{3})*\)?", text)]
                cited = any(pages.get(n) == page for n in re.findall(r"\[(\d+)\]", text))
                result["check"] = "numbers_and_page" if set(expected) <= set(values) and cited else "review"
            print(key, result["check"], result["seconds"], flush=True)
            out.write(json.dumps(result, ensure_ascii=False)+"\n")
            out.flush()



def benchmark(rows, output, opts):
    gold = ROOT / "data/gold/rq2"
    supports = {(x["query_id"], x["unit_id"]): x["human_support_sets"]
                for x in read(gold / "support_annotation/unit_support_draft.jsonl")}
    counts = {}
    with loader(rows), (output / "evidence.jsonl").open("x", encoding="utf8") as out:
        for item in read(gold / "query_requirements.jsonl"):
            qid, question = item["query_id"], item["query_text"]
            start = time.monotonic()
            result = search.search_documents(ROOT, question, opts)
            ids = [e["chunk_id"] for e in result["evidence"] if not e.get("location_only")]
            unit_checks = {}
            audit = {}
            for unit in item["required_evidence_units"]:
                uid = unit["unit_id"]
                groups = supports[qid, uid]
                unit_checks[uid] = any(g and set(g) <= set(ids) for g in groups) if groups else None
                if unit_checks[uid] is False:
                    audit[uid] = {k: result.get("retrieval_ranks", {}).get(k)
                                  for group in groups for k in group if k not in ids}
            status = ("unscored" if None in unit_checks.values() else
                      "covered" if all(unit_checks.values()) else "missing")
            counts[status] = counts.get(status, 0) + 1
            out.write(json.dumps(dict(id=qid, category=item["query_type"], question=question,
                                      selected=ids, missing_ranks=audit, seconds=round(time.monotonic()-start, 4),
                                      ranks={e["chunk_id"]: e["rank"] for e in result["evidence"]},
                                      units=unit_checks, status=status), ensure_ascii=False)+"\n")
    print(counts)


def summarize(output):
    evidence = read(output / "evidence.jsonl")
    units = [v for row in evidence for v in row["units"].values()]
    report = dict(questions=Counter(row["status"] for row in evidence),
                  units=dict(covered=units.count(True), missing=units.count(False), unscored=units.count(None)),
                  mean_sources=round(mean(len(row["selected"]) for row in evidence), 2),
                  mean_retrieval_ms=round(mean(row["seconds"] for row in evidence)*1000, 1),
                  missing=[row["id"] for row in evidence if row["status"] == "missing"])
    if (output / "answers.jsonl").exists():
        answers = read(output / "answers.jsonl")
        times = [row["ttft"] for row in answers if row["ttft"] is not None]
        report.update(answer_checks=Counter(row["check"] for row in answers),
                      first_content_ms=round(mean(times)*1000, 1) if times else None,
                      mean_answer_ms=round(mean(row["seconds"] for row in answers)*1000, 1))
    (output / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "runs" / datetime.now().strftime("%Y%m%d_%H%M%S"))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--off", action="store_true", help="Use original corpus before SG-STR")
    parser.add_argument("--top-k", type=int)
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()
    MODEL = args.model
    opts = RetrievalOptions(document_ids=["doc_" + "a"*64], ranking="soft", sgstr=not args.off, top_k=args.top_k)
    rows = read(CORPUS)
    if args.off:
        original = read(ROOT / "data/chunks/chunks.jsonl")
        if [(r["chunk_id"], r["text"]) for r in original] != [(r["chunk_id"], r["text"]) for r in rows]:
            raise ValueError("Corpus or order changed")
        rows = original
    args.output.mkdir(parents=True, exist_ok=False)
    inputs = [ROOT / "data/chunks/chunks.jsonl" if args.off else CORPUS, HERE / "questions.json",
              ROOT / "data/gold/rq2/query_requirements.jsonl",
              ROOT / "data/gold/rq2/support_annotation/unit_support_draft.jsonl"]
    versions = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    (args.output / "config.json").write_text(json.dumps(dict(model=MODEL, live=args.live,
        sgstr=opts.sgstr, top_k=opts.top_k, temperature=0, web="off", sha256=versions)), encoding="utf8")
    benchmark(rows, args.output, opts)
    if args.live:
        asyncio.run(live(rows, args.output, opts))
    summarize(args.output)
