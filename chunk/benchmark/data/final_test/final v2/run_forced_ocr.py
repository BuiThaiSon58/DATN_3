import csv
import hashlib
import json
import logging
import os
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent
FINAL = OUT.parent
ROOT = FINAL.parents[3]
CHUNKS = FINAL / "chunks"
sys.path.insert(0, str(ROOT / "chunk/pipeline_v2"))

from src.chunking.pipeline import run_pipeline
from src.schemas.models import PipelineConfig

def records(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]

def table_counts(path):
    return Counter(row["source_file"] for row in records(path) if row["chunk_type"] == "table_row")

def digest(path):
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()

def run_one(name):
    pdf = FINAL / "pdf" / name
    dest = OUT / "runs" / pdf.stem
    dest.mkdir(parents=True, exist_ok=True)
    config = PipelineConfig(
        ocr_enabled=True, ocr_dpi=250, ocr_languages=("vie", "eng"),
        tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        tessdata_dir=ROOT / "data" / "tessdata",
        native_min_chars=1_000_000_000,
    )
    run_pipeline(pdf, dest, config, FINAL / "independent_metadata.json")

def main():
    original = [CHUNKS / f for f in ("chunks_raw.jsonl", "chunks_clean.jsonl", "page_processing.jsonl", "manifest.json")]
    before = {p.name: digest(p) for p in original}
    raw, clean = (table_counts(p) for p in original[:2])
    pages = defaultdict(list)
    for row in records(original[2]):
        pages[row["source_file"]].append(row)
    selected = sorted(name for name, rows in pages.items() if raw[name] < 20 and all(r["selected_text_source"] == "native" for r in rows))
    pdf_hashes = json.loads(original[-1].read_text(encoding="utf-8-sig"))["pdf_sha256"]
    for name in selected:
        assert digest(FINAL / "pdf" / name) == pdf_hashes[name], name
    environment = dict(os.environ, OMP_THREAD_LIMIT="1")
    print("Selected:", [(n, len(pages[n]), raw[n], clean[n]) for n in selected], flush=True)
    def execute(name):
        subprocess.run([sys.executable, str(Path(__file__).resolve()), name], check=True, env=environment)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(execute, selected))
    report = []
    by_page = []
    for name in selected:
        dest = OUT / "runs" / Path(name).stem
        new_pages = records(dest / "page_processing.jsonl")
        assert sorted(r["page"] for r in new_pages) == sorted(r["page"] for r in pages[name]), name
        assert all(r["used_ocr"] for r in new_pages), name
        new_raw = table_counts(dest / "chunks_raw.jsonl")[name]
        new_clean = table_counts(dest / "chunks_clean.jsonl")[name]
        for r in new_pages:
            assert r["source_file"] == name
        report.append(dict(pdf=name, pages=len(new_pages), ocr_selected_pages=sum(r["selected_text_source"] == "ocr" for r in new_pages),
                           processing_errors=len(records(dest / "processing_errors.jsonl")),
                           raw_v1=raw[name], raw_ocr=new_raw, raw_delta=new_raw-raw[name],
                           clean_v1=clean[name], clean_ocr=new_clean, clean_delta=new_clean-clean[name]))
        for label, folder in (("v1", CHUNKS), ("ocr", dest)):
            for kind in ("raw", "clean"):
                counts = Counter(r["page"] for r in records(folder / f"chunks_{kind}.jsonl")
                                 if r["source_file"] == name and r["chunk_type"] == "table_row")
                by_page.extend(dict(pdf=name, version=label, stage=kind, page=p, table_rows=n) for p, n in sorted(counts.items()))
    assert before == {p.name: digest(p) for p in original}
    assert all(digest(FINAL / "pdf" / name) == pdf_hashes[name] for name in selected)
    for filename, rows in (("table_row_comparison.csv", report), ("table_rows_by_page.csv", by_page)):
        with (OUT / filename).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    payload = dict(selection="fewer than 20 raw table rows and native text selected on every page",
                   ocr=dict(dpi=250, languages=["vie", "eng"], native_min_chars=1_000_000_000, threads_per_process=1),
                   original_chunk_artifact_sha256=before, source_pdf_sha256={n:pdf_hashes[n] for n in selected}, pdfs=report)
    (OUT / "comparison.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) == 2:
        run_one(sys.argv[1])
    else:
        main()
