
"""Locate durable document artifacts in local application storage."""

import json
import os
from pathlib import Path
import re

from src.settings import profile, repo_path

from .schemas import DocumentUploadResponse


def storage_root() -> Path:
    return repo_path(os.getenv("SGSTR_APP_STORAGE") or profile("chatbot")["storage"])


def document_folder(root: Path, document_id: str) -> Path:
    if re.fullmatch(r"doc_[a-f0-9]{64}", document_id) is None:
        raise FileNotFoundError(document_id)
    return root / "documents" / document_id


def metadata(folder: Path) -> DocumentUploadResponse:
    return DocumentUploadResponse.model_validate(json.loads((folder / "document.json").read_text(encoding="utf-8")))
