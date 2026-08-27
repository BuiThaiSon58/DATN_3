"""Load human-verified document-level metadata from a JSON manifest."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from src.schemas.models import DocumentMetadata
from src.parsing.evidence_period_parser import reporting_period_detail

LOGGER = logging.getLogger(__name__)
VERIFIED_STATUS = "VERIFIED"


@dataclass(frozen=True)
class MetadataCatalog:
    """Verified metadata indexed by both document ID and source filename."""

    by_document_id: dict[str, DocumentMetadata]
    by_source_file: dict[str, DocumentMetadata]

    def find(self, document_id: str, source_file: str) -> DocumentMetadata | None:
        """Find metadata without deriving any value from a filename."""
        return self.by_document_id.get(document_id) or self.by_source_file.get(source_file)


def _load_json_array(path: Path) -> list[dict[str, Any]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid metadata JSON in {path}: {exc}") from exc
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(f"Metadata manifest must be a JSON array of objects: {path}")
    return value


def load_document_metadata(path: Path | None) -> MetadataCatalog:
    """Load only records explicitly marked ``metadata_status=VERIFIED``.

    A missing manifest is treated as an empty catalog so PDF processing can
    continue with null metadata.
    """
    if path is None or not path.exists():
        if path is not None:
            LOGGER.warning("Metadata manifest not found: %s", path)
        return MetadataCatalog({}, {})
    by_id: dict[str, DocumentMetadata] = {}
    by_file: dict[str, DocumentMetadata] = {}
    for index, row in enumerate(_load_json_array(path), 1):
        if row.get("metadata_status") != VERIFIED_STATUS:
            LOGGER.warning("Ignoring unverified metadata record %d in %s", index, path)
            continue
        document_id = str(row.get("document_id") or "").strip()
        source_file = str(row.get("source_file") or "").strip()
        if not document_id or not source_file:
            raise ValueError(f"Verified metadata record {index} needs document_id and source_file")
        if document_id in by_id:
            raise ValueError(f"Duplicate document_id in metadata manifest: {document_id}")
        if source_file in by_file:
            raise ValueError(f"Duplicate source_file in metadata manifest: {source_file}")
        metadata = DocumentMetadata.from_dict(row)
        if metadata.reporting_period and metadata.reporting_period_detail is None:
            detail = reporting_period_detail(metadata.reporting_period)
            metadata = replace(
                metadata,
                reporting_period_detail=detail.to_dict() if detail else None,
            )
        by_id[document_id] = metadata
        by_file[source_file] = metadata
    return MetadataCatalog(by_id, by_file)


def resolve_document_metadata(
    catalog: MetadataCatalog, document_id: str, source_file: str,
) -> DocumentMetadata:
    """Resolve verified metadata or return null fields with an audit warning."""
    metadata = catalog.find(document_id, source_file)
    if metadata is None:
        LOGGER.warning("Missing verified metadata for document_id=%s", document_id)
        return DocumentMetadata()
    return metadata
