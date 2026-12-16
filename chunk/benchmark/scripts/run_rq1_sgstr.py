"""Run the frozen SG-STR v1.1 snapshot on the RQ1 corpus."""

import argparse
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

BENCH = Path(__file__).resolve().parents[1]
ROOT = BENCH.parents[1]
sys.path[:0] = [str(ROOT), str(BENCH / "src")]

import pymupdf

import config
from run_manual import load_configuration, snapshot_for
from src.parsing.ocr import ocr_page
from src.schemas.models import PipelineConfig
from src.utils.io import read_jsonl


def prepare_ocr_cache(documents, ocr_table_pages, cache_root):
    ocr_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=config.OCR_DPI,
        ocr_languages=config.OCR_LANGUAGES,
        tesseract_cmd=config.TESSERACT_CMD,
        tessdata_dir=str(config.TESSDATA_DIR),
    )
    for index, (document_id, pdf_path) in enumerate(sorted(documents.items()), 1):
        print(f"Preparing OCR [{index}/{len(documents)}] {pdf_path.name}", flush=True)
        with pymupdf.open(pdf_path) as pdf:
            for page_number, page in enumerate(pdf, 1):
                if (document_id, page_number) not in ocr_table_pages and page.get_text("words"):
                    continue
                ocr_page(
                    page,
                    document_id=document_id,
                    page_number=page_number,
                    config=ocr_config,
                    cache_dir=cache_root,
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Show inputs and configuration without OCR or inference.")
    args = parser.parse_args()

    lock, _, matrix, methods = load_configuration()
    method = methods["sgstr_v1_1"]
    snapshot, _ = snapshot_for(lock, matrix, method)
    rows = [row for row in read_jsonl(config.CHUNK_FILE) if row["chunk_type"] == "table_row"]
    if not rows:
        parser.error(f"No table rows in {config.CHUNK_FILE}")
    documents = {row["document_id"]: config.PDF_DIR / row["source_file"] for row in rows}
    missing = [str(path) for path in documents.values() if not path.is_file()]
    if missing:
        parser.error("Missing source PDFs:\n" + "\n".join(missing))

    output = BENCH / "results/rq1" / f"sgstr_v1_1_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    method_flags = ["--e2-change-level", method["e2_change_level"], "--c8-contract", method["c8_contract"]]
    if method["semantic_publication_gate"]:
        method_flags.append("--semantic-publication-gate")

    print(f"Input: {len(rows)} table rows across {len(documents)} PDFs ({config.CHUNK_FILE})", flush=True)
    print(f"Snapshot: {snapshot}", flush=True)
    print(f"Method flags: {' '.join(method_flags)}", flush=True)
    print(f"Run directory: {output}", flush=True)
    if args.dry_run:
        return 0

    ocr_table_pages = {(row["document_id"], row["page"]) for row in rows if row.get("text_source") == "ocr"}
    with TemporaryDirectory(prefix="sgstr-rq1-") as temp:
        work = Path(temp)
        inputs = work / "inputs"
        inputs.mkdir()
        shutil.copyfile(config.CHUNK_FILE, inputs / "chunks_clean.jsonl")
        prepare_ocr_cache(documents, ocr_table_pages, inputs / "ocr_cache")

        source = work / "snapshot"
        with tarfile.open(snapshot) as archive:
            archive.extractall(source, filter="data")
        result = subprocess.run(
            [
                sys.executable, "-B", "-X", "utf8", str(source / matrix["common_inference_entry"]),
                "--deferred-root", str(config.PDF_DIR), "--chunking-root", str(inputs),
                "--output-dir", str(output), *method_flags,
            ],
            cwd=source,
            check=False,
        )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
