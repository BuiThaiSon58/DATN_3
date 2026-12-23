"""Run from the repository root. Read only the local FPT index, write sessions to a temporary DB."""
import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from apps.chatbot.backend.app import chat_service, main
from apps.chatbot.backend.app.config import Settings
from apps.chatbot.backend.app.documents import search

QUERY = ("Hãy đánh giá tình hình tài chính của FPT hợp nhất trong quý III/2026 dựa trên kết quả kinh doanh, "
         "tài sản, nợ phải trả, vốn chủ sở hữu và dòng tiền hoạt động kinh doanh. "
         "Chỉ rõ những nội dung chưa đủ bằng chứng để kết luận.")
DATA = """Tổng tài sản 280 75.329.492.718.303 88.141.991.634.625 4 (trang in 3)
Nợ phải trả 300 31.290.111.378.462 44.393.950.887.086 5 (trang in 4)
Vốn chủ sở hữu 400 44.039.381.339.841 43.748.040.747.539 6 (trang in 5)
Lưu chuyển tiền thuần từ hoạt động kinh doanh 20 951.977.889.614 6.027.593.339.108 10 (trang in 9)
các giá trị lần lượt tại 2 thời điểm là 30/9/2026 và 31/12/2025"""
CLARIFY = "Hai số dòng tiền là lũy kế 9 tháng đầu năm 2026 và 2025."
QUESTIONS = [QUERY, DATA, CLARIFY, "Trình bày lại dưới dạng bảng."]


def benchmark(count=20):
    root = ROOT / "storage/chatbot"
    doc = next((root / "documents").glob("doc_e32a*")).name
    samples = [[] for _ in QUESTIONS]
    cfg = Settings(mongodb_uri="")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, SGSTR_APP_STORAGE=tmp), \
            patch.object(main, "settings", cfg), patch.object(chat_service, "storage_root", return_value=root), \
            patch.object(search, "retrieve", wraps=search.retrieve) as calls, TestClient(main.app) as client:
        for i in range(count+1):
            url = "/api/v1/chats/" + client.post("/api/v1/chats/new").json()["id"]
            for j, q in enumerate(QUESTIONS):
                calls.reset_mock()
                t = time.perf_counter()
                response = client.post(url + "/message/stream", json=dict(
                    provider="demo", message=q, document_ids=[doc], sgstr=True))
                elapsed = (time.perf_counter()-t)*1000
                events = [json.loads(s[6:]) for s in response.text.splitlines() if s.startswith("data: ")]
                assert events[-1]["type"] == "done", events[-1]
                result = next(e for e in events if e["type"] == "retrieval")
                content = "".join(e["content"] for e in events if e["type"] == "chunk")
                if j == 0:
                    assert len(result["units"]) == 8
                    assert sum(u["status"] == "FULL" for u in result["units"]) == 4
                else:
                    assert calls.call_count == 0
                    assert "41,54%" in content and "50,37%" in content and "19,84%" in content
                    assert "13.754.159.003.395" in content and "2.729.313.537.249" in content
                    assert result["pending"] == (["C20"] if j == 1 else [])
                    assert ("-84,21%" in content) == (j > 1)
                    assert result["status"] == "WAITING_FOR_DATA" and len(result["missing"]) == 1
                    assert sum(u["source_type"] == "PDF_VERIFIED" for u in result["units"]) == 4
                    assert sum(u["source_type"] == "USER_PROVIDED" for u in result["units"]) == 3
                if i:
                    samples[j].append((elapsed, events[-1]["timing"]["first_content_ms"], calls.call_count))
                else:
                    print(j, result.get("action", result.get("intent")), result.get("pending"))
    for j, sample in enumerate(samples):
        print(j, [(round(statistics.median(v), 2), round(sorted(v)[-2], 2)) for v in zip(*sample)])


if __name__ == "__main__":
    benchmark()
