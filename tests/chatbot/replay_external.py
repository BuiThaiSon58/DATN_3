"""Replay indexed external PDFs with real service, without changing original uploads."""
import asyncio
import json
from unittest.mock import patch
from run_acceptance import OUT, ChatRequest, chat_service


async def replay():
    results = []
    for file in sorted(OUT.glob("external-*.json")):
        case = json.loads(file.read_text("utf8"))
        doc = case["record"]["document_id"]
        folder = next(OUT.glob(f"qa-*/documents/{doc}"))
        with patch.object(chat_service, "storage_root", return_value=folder.parents[1]):
            for on in (False, True):
                request = ChatRequest(provider="demo", sgstr=on, web_search="off", document_ids=[doc],
                                      messages=[{"role": "user", "content": case["question"]}])
                events = [e async for e in chat_service.answer(request)]
                answer = "".join(e["content"] for e in events if e["type"] == "chunk")
                citations = [c for e in events if e["type"] == "citations" for c in e["items"]]
                ok = case["expected_value"] in answer.replace(".", "").replace(",", "") and any(
                    c["page"] == case["expected_page"] and c["document_id"] == doc for c in citations)
                print(case["case_id"], on, ok, answer[:130])
                results.append(dict(company=case["case_id"], on=on, ok=ok, events=events))
    (OUT.parent/"revision/external.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), "utf8")


if __name__ == "__main__":
    asyncio.run(replay())
