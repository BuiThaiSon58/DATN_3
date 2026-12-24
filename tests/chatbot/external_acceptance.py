"""Full-PDF upload acceptance on three external-to-RQ reports from held-out benchmark Final."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
import pymupdf

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
from apps.chatbot.backend.app import main
from apps.chatbot.backend.app.config import Settings
from apps.chatbot.backend.app.documents import chunking

OUT=ROOT/"results/chatbot/final_acceptance"
CASES={
 "LBM":("20260425___lbm___cbtt_bao_cao_tai_chinh_hop_nhat_quy_1_2026.pdf","LBM hợp nhất ngày 31/03/2026 có tổng tài sản bao nhiêu VND?",2,"993421896758"),
 "DBC":("DBC_Baocaotaichinh_Q1_2026_Hopnhat.pdf","DBC hợp nhất ngày 31/03/2026 có tiền và các khoản tương đương tiền bao nhiêu VND?",2,"394003156136"),
 "VTD":("2_vtd_2026_10_27_1fcdd02_vi_bao_cao_tai_chinh_hop_nhat_quy_3_nam_2026.pdf","VTD hợp nhất ngày 30/09/2026 có hàng tồn kho bao nhiêu VND?",5,"11463932152"),
}
def main_run(code):
    name,q,page,value=CASES[code]
    path=ROOT/"chunk/benchmark/data/final_test/pdf"/name
    raw=path.read_bytes()
    with pymupdf.open(path) as pdf:
        result=dict(case_id=code,source_pdf=name,sha256=hashlib.sha256(raw).hexdigest(),pages=len(pdf),
                    pages_with_text=sum(len(p.get_text().strip())>100 for p in pdf),
                    expected_value=value,expected_page=page,expected_company=code,expected_unit="VND",
                    expected_scope="CONSOLIDATED",expected_period="2026-09-30" if code=="VTD" else "2026-03-31",
                    question=q,source_verification="PDF_VISUAL_CHECK",split="outside_RQ_corpus_Final_benchmark")
    dest=OUT/("external-"+code+".json")
    def save():dest.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    result["status"]="RUNNING";save()
    def timed(fn,key):
        def wrapper(*args,**kw):
            t=time.perf_counter()
            try:return fn(*args,**kw)
            finally:result[key]=(time.perf_counter()-t)*1000;save()
        return wrapper
    try:
        with tempfile.TemporaryDirectory(prefix="qa-upload-",dir=OUT) as tmp, patch.dict(os.environ,SGSTR_APP_STORAGE=tmp), patch.object(main,"settings",Settings(mongodb_uri="")), patch.object(chunking,"run_pipeline",timed(chunking.run_pipeline,"extract_and_ocr_ms")), patch.object(chunking,"run_sgstr",timed(chunking.run_sgstr,"sgstr_ms")), patch.object(chunking,"save_index",timed(chunking.save_index,"index_ms")), TestClient(main.app) as client:
            t=time.perf_counter()
            response=client.post("/api/documents/upload",files={"file":(name,raw,"application/pdf")})
            result["upload_cold_ms"]=(time.perf_counter()-t)*1000;result["upload_http"]=response.status_code
            response.raise_for_status()
            record=response.json();result["record"]=record;save()
            t=time.perf_counter()
            second=client.post("/api/documents/upload",files={"file":(name,raw,"application/pdf")})
            result["upload_warm_ms"]=(time.perf_counter()-t)*1000;result["dedup"]=second.json()["document_id"]==record["document_id"]
            result["turns"]=[]
            for on in (False,True,False,True):
                t=time.perf_counter()
                response=client.post("/api/chat/stream",json=dict(provider="demo",document_ids=[record["document_id"]],sgstr=on,web_search="off",messages=[{"role":"user","content":q}]))
                events=[json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
                content="".join(e["content"] for e in events if e["type"]=="chunk")
                cites=[c for e in events if e["type"]=="citations" for c in e["items"]]
                result["turns"].append(dict(sgstr=on,latency_ms=(time.perf_counter()-t)*1000,answer=content,events=events,value_present=value in content.replace(".","").replace(",",""),page_present=any(c["page"]==page for c in cites)))
                save()
            result["pdf_roundtrip"]=client.get(f"/api/documents/{record['document_id']}/pdf").content==raw
        result["status"]="COMPLETED"
    except Exception as exc:
        result.update(status="ERROR",error=repr(exc))
    save()
    print(code,result["status"],flush=True)
if __name__=="__main__":
    main_run(sys.argv[1])
