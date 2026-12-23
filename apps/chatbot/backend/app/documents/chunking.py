
"""Build an application index with the workspace PDF and SG-STR pipeline."""

from datetime import datetime, timezone
import hashlib
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

import pymupdf

from src.geometry.chunking.pipeline import run_pipeline
from src.geometry.schemas.models import PipelineConfig
from src.parsing.document_metadata import load_document_metadata
from src.retrieval.search import save_index
from src.settings import ocr_settings, profile, repo_path
from src.sgstr.integration import apply_sgstr, load_inference, run_sgstr, sha256, write_json
from src.utils.io import read_jsonl, write_jsonl

from .schemas import DocumentUploadResponse
from .report_info import report_info
from .storage import document_folder, metadata
from .dual_source import DualSource


_ingestion_lock = Lock()


def _parser_bytes(content: bytes) -> bytes:
    """Bound reverse line scanning in PDF readers without moving the xref or any object."""
    end = content.rfind(b"%%EOF")
    whitespace = b" \r\n\t\f"
    if end < 65536 or len(content) - end > 1024 or content[end+5:].strip(whitespace):
        return content
    if content[end-65536:end].strip(whitespace):
        return content
    prefix = content[:end].rstrip(whitespace)
    if not re.search(rb"(?:^|[\r\n])startxref\s+\d{1,20}$", prefix[-96:]):
        return content
    return prefix + b"\n" + content[end:]


def _verified_manifest(pdf: Path, digest: str, size: int | None = None) -> Path | None:
    """Bind verified corpus metadata to an upload only after comparing PDF bytes."""
    paths = profile("paths")
    catalog = load_document_metadata(repo_path(paths["metadata"]))
    corpus = repo_path(paths["pdf_dir"])
    if size is None:
        size = pdf.stat().st_size
    for name, record in catalog.by_source_file.items():
        source = corpus / name
        if source.is_file() and source.stat().st_size == size and sha256(source) == digest:
            manifest = pdf.parent / "verified_metadata.json"
            write_json(manifest, [{**record.to_dict(), "document_id": pdf.stem,
                                   "source_file": pdf.name, "metadata_status": "VERIFIED"}])
            return manifest
    return None


def ingest_pdf(root: Path, file_name: str, content: bytes) -> DocumentUploadResponse:
    digest = hashlib.sha256(content).hexdigest()
    document_id = f"doc_{digest}"
    destination = document_folder(root, document_id)
    with _ingestion_lock:
        if destination.is_dir():
            return metadata(destination)
        parser_content = _parser_bytes(content)
        try:
            with pymupdf.open(stream=parser_content, filetype="pdf") as parsed:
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
            pdf.write_bytes(parser_content)

            chunks_dir = work / "chunks"
            dual = DualSource()
            stats = run_pipeline(pdf, chunks_dir, PipelineConfig(**ocr_settings()), extra_rows=dual,
                                 metadata_path=_verified_manifest(pdf, digest, len(content)))
            if not stats.clean_chunks:
                raise ValueError("Chưa trích xuất được nội dung có thể truy hồi từ PDF")
            chunks_file = chunks_dir / "chunks_clean.jsonl"
            chunks = read_jsonl(chunks_file)
            write_jsonl(chunks_dir / "native_links.jsonl", dual.links(chunks))
            write_json(work / "report_info.json", report_info(file_name, chunks))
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

            if parser_content is not content:
                pdf.write_bytes(content)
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
