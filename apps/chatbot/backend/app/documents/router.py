from datetime import datetime, timezone
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from .chunking import ingest_pdf
from .schemas import DocumentUploadResponse
from .storage import document_folder, metadata, storage_root

router = APIRouter(prefix="/api/documents", tags=["Documents"])
logger = logging.getLogger(__name__)

ALLOWED_FILE_TYPES = {"pdf", "docx", "txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Process a PDF or register metadata for another supported document",
)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ")

    safe_name = Path(file.filename.replace("\\", "/")).name
    file_type = Path(safe_name).suffix.lower().lstrip(".")
    if file_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ file PDF, DOCX và TXT")

    content = await file.read(MAX_FILE_SIZE + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="File không được để trống")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Dung lượng file tối đa là 10 MB")

    if file_type == "pdf":
        try:
            return await run_in_threadpool(ingest_pdf, storage_root(), safe_name, content)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            logger.exception("PDF ingestion failed")
            raise HTTPException(status_code=500, detail="Không thể xử lý PDF. Kiểm tra cấu hình OCR và nhật ký backend.") from exc

    return DocumentUploadResponse(
        document_id=f"doc_{uuid4().hex}",
        title=Path(safe_name).stem,
        file_name=safe_name,
        file_type=file_type,
        file_size=len(content),
        status="pending",
        chunk_count=0,
        created_at=datetime.now(timezone.utc),
    )


@router.get("/{document_id}/pdf")
def source_pdf(document_id: str) -> FileResponse:
    try:
        folder = document_folder(storage_root(), document_id)
        record = metadata(folder)
        pdf = folder / f"{document_id}.pdf"
        if not pdf.is_file():
            raise FileNotFoundError(pdf)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Không tìm thấy PDF nguồn") from exc
    return FileResponse(pdf, media_type="application/pdf", filename=record.file_name, content_disposition_type="inline")

