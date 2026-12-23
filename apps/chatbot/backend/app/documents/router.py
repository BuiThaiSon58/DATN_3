from datetime import datetime, timezone
import hashlib
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from src.settings import profile, repo_path

from ..repository import browser_id, repository, require_record
from .chunking import ingest_pdf
from .jobs import ACTIVE
from .schemas import DocumentUploadResponse
from .search import compare_periods
from .storage import document_folder, metadata, storage_root

router = APIRouter(prefix="/api/documents", tags=["Documents"])
logger = logging.getLogger(__name__)

ALLOWED_FILE_TYPES = {"pdf", "docx", "txt"}
MAX_PDF_SIZE_MB = 50
MAX_OTHER_FILE_SIZE_MB = 10
MAX_PDF_SIZE = MAX_PDF_SIZE_MB * 1024 * 1024
SAMPLE_NAME = "FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf"
SAMPLE_SHA256 = "1e3aeef55b5fc49097197dc7a4f4dbf1398ee5fbedc0e7a1f8a36cbde13721bf"


def library(owner: str = Depends(browser_id)) -> str:
    return f"documents:{owner}"


def process_pdf(name: str, content: bytes) -> DocumentUploadResponse:
    try:
        return ingest_pdf(storage_root(), name, content)
    except ValueError as exc:
        logger.warning("PDF ingestion rejected: %s", exc)
        raise HTTPException(422, "Không thể lập chỉ mục. Kiểm tra định dạng, mật khẩu và nội dung PDF.") from exc
    except (OSError, RuntimeError) as exc:
        logger.exception("PDF ingestion failed")
        raise HTTPException(500, "Không thể xử lý PDF. Kiểm tra cấu hình OCR và nhật ký backend.") from exc


@router.post("/sample/fpt", response_model=DocumentUploadResponse)
def load_sample(owner: str = Depends(library), store=Depends(repository)):
    path = repo_path(profile("paths")["pdf_dir"]) / SAMPLE_NAME
    content = path.read_bytes() if path.is_file() and path.stat().st_size <= MAX_PDF_SIZE else b""
    if hashlib.sha256(content).hexdigest() != SAMPLE_SHA256:
        raise HTTPException(404, "Thiếu bản PDF mẫu FPT quý II/2026. Bạn có thể tải PDF khác ở thanh bên.")
    record = process_pdf(SAMPLE_NAME, content)
    store.put(owner, record.document_id, record.model_dump(mode="json"))
    return record


@router.get("/{document_id}/sgstr")
def document_periods(document_id: str) -> list[dict]:
    try:
        return compare_periods(document_folder(storage_root(), document_id))
    except FileNotFoundError as exc:
        raise HTTPException(404, "Thiếu dữ liệu đối chiếu. Hãy kiểm tra lại PDF đã tải.") from exc
    except (ValueError, KeyError, OSError) as exc:
        logger.exception("Invalid SG-STR comparison")
        raise HTTPException(409, "Không thể xác minh hai phiên bản của bảng.") from exc


@router.get("", response_model=list[DocumentUploadResponse])
def list_documents(owner: str = Depends(library), store=Depends(repository)):
    return sorted(store.list(owner), key=lambda row: row["created_at"], reverse=True)


@router.get("/{document_id}", response_model=DocumentUploadResponse)
def get_document(document_id: str, owner: str = Depends(library), store=Depends(repository)):
    return require_record(store, owner, document_id)


@router.delete("/{document_id}", status_code=204, summary="Remove a reference from this browser's library")
def remove_document(document_id: str, owner: str = Depends(library), store=Depends(repository)) -> None:
    if require_record(store, owner, document_id)["status"] in ACTIVE:
        raise HTTPException(409, "Tài liệu đang được xử lý.")
    if not store.delete(owner, document_id):
        raise HTTPException(404, "Không tìm thấy tài liệu trong thư viện.")


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Process a PDF or register metadata for another supported document",
)
async def upload_document(request: Request, response: Response, background: bool = False,
                          file: UploadFile = File(...), owner: str = Depends(library),
                          store=Depends(repository)) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ")

    safe_name = Path(file.filename.replace("\\", "/")).name
    file_type = Path(safe_name).suffix.lower().lstrip(".")
    if file_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ file PDF, DOCX và TXT")

    max_size_mb = MAX_PDF_SIZE_MB if file_type == "pdf" else MAX_OTHER_FILE_SIZE_MB
    max_size = max_size_mb * 1024 * 1024
    content = await file.read(max_size + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="File không được để trống")
    if len(content) > max_size:
        raise HTTPException(status_code=413, detail=f"Dung lượng file tối đa là {max_size_mb} MB")

    if file_type == "pdf":
        if background:
            job = await run_in_threadpool(request.app.state.pdf_queue.enqueue, owner, safe_name, content)
            if job["status"] in ACTIVE:
                response.status_code = 202
            return DocumentUploadResponse.model_validate(job)
        record = await run_in_threadpool(process_pdf, safe_name, content)
    else:
        record = DocumentUploadResponse(
            document_id=f"doc_{uuid4().hex}",
            title=Path(safe_name).stem,
            file_name=safe_name,
            file_type=file_type,
            file_size=len(content),
            status="pending",
            chunk_count=0,
            created_at=datetime.now(timezone.utc),
        )
    await run_in_threadpool(store.put, owner, record.document_id, record.model_dump(mode="json"))
    return record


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

