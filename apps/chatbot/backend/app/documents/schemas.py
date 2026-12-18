from datetime import datetime

from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    document_id: str
    title: str
    file_name: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    created_at: datetime
    reconciled_rows: int = 0

