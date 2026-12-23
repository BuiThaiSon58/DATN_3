"""Persist accepted uploads until their index is ready."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import logging
from pathlib import Path
from threading import Lock

from .chunking import ingest_pdf
from .schemas import DocumentUploadResponse

logger = logging.getLogger(__name__)
ACTIVE = {"queued", "processing"}


class PDFQueue:
    def __init__(self, root: Path, store):
        self.root = root
        self.store = store
        self.lock = Lock()
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pdf-index")
        self.inbox = root / "uploads"
        for path in sorted(self.inbox.glob("*/doc_*.pdf"), key=lambda item: item.stat().st_mtime):
            owner = "documents:" + path.parent.name
            record = store.get(owner, path.stem)
            if record and record["status"] in ACTIVE:
                self.worker.submit(self.process, owner, path, record)
            elif record and record["status"] == "ready":
                path.unlink(missing_ok=True)

    def update(self, owner, record, **changes):
        revision = record.get("_revision", 0)
        updated = dict(record, **changes, _revision=revision + 1)
        if not self.store.put(owner, record["document_id"], updated, revision):
            raise RuntimeError("Document changed during indexing")
        return updated

    def enqueue(self, owner, name, content):
        key = "doc_" + hashlib.sha256(content).hexdigest()
        with self.lock:
            existing = self.store.get(owner, key)
            if existing and existing["status"] != "failed":
                return existing
            path = self.inbox / owner.removeprefix("documents:") / f"{key}.pdf"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            record = DocumentUploadResponse(
                document_id=key, title=Path(name).stem, file_name=name, file_type="pdf",
                file_size=len(content), status="queued", chunk_count=0,
                created_at=datetime.now(timezone.utc),
            ).model_dump(mode="json")
            if existing:
                record = self.update(owner, existing, **record)
            elif not self.store.put(owner, key, record):
                return self.store.get(owner, key)
            self.worker.submit(self.process, owner, path, record)
            return record

    def process(self, owner, path, record):
        try:
            record = self.update(owner, record, status="processing")
            try:
                content = path.read_bytes()
                if "doc_" + hashlib.sha256(content).hexdigest() != record["document_id"]:
                    raise ValueError("Incomplete PDF upload")
                result = ingest_pdf(self.root, record["file_name"], content)
            except Exception:
                logger.exception("PDF indexing failed for %s", path.stem)
                self.update(owner, record, status="failed")
            else:
                self.update(owner, record, **result.model_dump(mode="json"))
            path.unlink(missing_ok=True)
        except Exception:
            logger.exception("Could not finalize PDF job %s", path.stem)
