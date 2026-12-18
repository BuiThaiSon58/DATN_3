
"""Build an application index with the workspace PDF and SG-STR pipeline."""

from datetime import datetime, timezone
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

import pymupdf

from src.geometry.chunking.pipeline import run_pipeline
from src.retrieval.search import save_index
from src.schemas.models import PipelineConfig
from src.settings import ocr_settings
from src.sgstr.integration import apply_sgstr, load_inference, run_sgstr, sha256, write_json
from src.utils.io import read_jsonl, write_jsonl

from .schemas import DocumentUploadResponse
from .storage import document_folder, metadata


_ingestion_lock = Lock()


def ingest_pdf(root: Path, file_name: str, content: bytes) -> DocumentUploadResponse:
    document_id = f"doc_{hashlib.sha256(content).hexdigest()}"
    destination = document_folder(root, document_id)
    with _ingestion_lock:
        if destination.is_dir():
            return metadata(destination)
        try:
            with pymupdf.open(stream=content, filetype="pdf") as parsed:
                if not parsed.is_pdf:
                    raise ValueError("Tệp tải lên cần có định dạng PDF")
                if parsed.needs_pass:
                    raise ValueError("PDF được khóa bằng mật khẩu")
        except pymupdf.FileDataError as exc:
            raise ValueError("Tệp PDF không đọc được") from exc
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="building-", dir=destination.parent) as temporary:
            work = Path(temporary) / "doc"
            work.mkdir()
            pdf = work / f"{document_id}.pdf"
            pdf.write_bytes(content)

            chunks_dir = work / "chunks"
            stats = run_pipeline(pdf, chunks_dir, PipelineConfig(**ocr_settings()))
            if not stats.clean_chunks:
                raise ValueError("Chưa trích xuất được nội dung có thể truy hồi từ PDF")
            chunks_file = chunks_dir / "chunks_clean.jsonl"
            chunks = read_jsonl(chunks_file)
            reconciled = 0
            if any(row["chunk_type"] == "table_row" for row in chunks):
                inference = work / "sgstr"
                run_sgstr(chunks_dir, work, inference, jobs=1)
                decisions, evidence = load_inference(inference, sha256(chunks_file))
                corrected, audit = apply_sgstr(chunks, decisions, evidence)
                reconciled = sum(row["applied"] for row in audit)
                if reconciled:
                    chunks_file = chunks_dir / "chunks_sgstr_on.jsonl"
                    write_jsonl(chunks_file, corrected)
                write_jsonl(work / "sgstr_overlay_audit.jsonl", audit)

            save_index(chunks_file, work / "index")
            result = DocumentUploadResponse(
                document_id=document_id, title=Path(file_name).stem, file_name=file_name,
                file_type="pdf", file_size=len(content), status="ready", chunk_count=len(chunks),
                created_at=datetime.now(timezone.utc), reconciled_rows=reconciled,
            )
            write_json(work / "document.json", result.model_dump(mode="json"))
            try:
                work.rename(destination)
            except OSError:
                if destination.is_dir():
                    return metadata(destination)
                raise
            return result
