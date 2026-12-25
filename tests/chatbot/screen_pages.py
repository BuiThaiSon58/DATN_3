"""Fixed first five pages of ten additional consolidated reports, extraction only."""
import json
import shutil
import sys
from pathlib import Path
from subprocess import SubprocessError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from apps.chatbot.backend.app.documents.grid_facts import scan, extract

target = ROOT/"results/chatbot/revision/screen.json"
pdfs = sorted(p for p in (ROOT/"chunk/benchmark/data/final_test/pdf").glob("*Hopnhat.pdf")
              if not p.name.startswith(("DBC_", "LBM_", "VTD_")))[:10]
exe = shutil.which("tesseract") or "C:/Program Files/Tesseract-OCR/tesseract.exe"
results = []
for pdf in pdfs:
    for page in range(1, 6):
        row = dict(pdf=pdf.name, page=page)
        try:
            text, currency = scan(pdf, pdf.stat().st_mtime_ns, page, exe, "grid-v1")
            row["facts"] = list(extract(text, currency))
        except (ValueError, IndexError, SubprocessError, OSError) as exc:
            row["error"] = str(exc)
        results.append(row)
        target.write_text(json.dumps(results, ensure_ascii=False, indent=2), "utf8")
