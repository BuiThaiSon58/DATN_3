"""Local-only model smoke test. Compare alias interpretation and open-ended generation."""
import asyncio
import json
import sys
import time
from pathlib import Path
from run_questions import CORPUS, read, loader, chat_service, ChatRequest


async def main(output):
    assert chat_service.get_settings().ollama_base_url.rstrip("/") in (
        "http://localhost:11434", "http://127.0.0.1:11434")
    rows = [r for r in read(CORPUS) if r["document_id"].startswith("FPT_Baocaotaichinh_Q1_2026")]
    with output.open("x", encoding="utf8") as out, loader(rows):
        for model in ["qwen3:4b-q4_K_M", "qwen2.5:7b-instruct-q5_K_M"]:
            for question in ["Lãi gộp FPT hợp nhất quý 1/2026 là bao nhiêu?",
                             "Phải thu ngắn hạn của khách hàng FPT hợp nhất ngày 31/03/2026 là bao nhiêu VND?"]:
                req = ChatRequest(provider="ollama", model=model, temperature=0, web_search="off",
                                  document_ids=["doc_" + "a"*64], messages=[{"role":"user","content":question}])
                result = dict(model=model, question=question, answer="", steps=[])
                start = time.monotonic()
                try:
                    async with asyncio.timeout(80):
                        async for e in chat_service.answer(req):
                            if e["type"] == "chunk":
                                result.setdefault("ttft", round(time.monotonic()-start, 3))
                                result["answer"] += e["content"]
                            if e["type"] == "trace":
                                result["steps"].append(e["stage"])
                except Exception as exc:
                    result["error"] = type(exc).__name__
                result["seconds"] = round(time.monotonic()-start, 3)
                out.write(json.dumps(result, ensure_ascii=False)+"\n")
                out.flush()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
