"""Read page evidence without resolving periods or consulting evaluation data."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pymupdf
from pytesseract import TesseractError, TesseractNotFoundError

from src.parsing.ocr import ocr_page
from src.geometry.parsing.pdf_parser import native_words_from_page
from src.parsing.text_quality import is_text_usable
from src.schemas.models import OCRWord, PipelineConfig


@dataclass
class DocumentSource:
    page_texts: dict[int, str]
    table_pages: dict[int, tuple[dict, str]]
    audit: list[dict]


def add_source_access_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--source-ocr-fallback", action="store_true", help="OCR pages with missing or inadequate source evidence.")
    parser.add_argument("--ignore-source-cache", action="store_true", help="Ignore existing OCR cache and registered page geometry.")


def source_ocr_config(repo_config) -> PipelineConfig:
    executable = Path(repo_config.TESSERACT_CMD)
    return PipelineConfig(
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=os.environ.get("TESSERACT_CMD") or (str(executable) if executable.is_file() else None),
        tessdata_dir=os.environ.get("TESSDATA_PREFIX") or str(repo_config.TESSDATA_DIR),
    )


def _load_geometry(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _native_geometry(page, text: str, dpi: int) -> dict:
    words, width, height = native_words_from_page(page, dpi)
    return {"text": text, "words": [word.to_dict() for word in words], "width": width, "height": height}


def load_native_geometry(pdf_path: Path, page_number: int) -> dict:
    with pymupdf.open(pdf_path) as pdf:
        page = pdf.load_page(page_number - 1)
        return _native_geometry(page, page.get_text("text"), 250)


def read_cached_page(pdf_path: Path, cache_dir: Path, page_number: int, registered: Path | None = None) -> tuple[dict, str]:
    if registered is not None and registered.exists():
        return _load_geometry(registered), "REGISTERED_PAGE_GEOMETRY"
    matches = sorted(cache_dir.glob(f"p{page_number:04d}_*.json"))
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous OCR cache for {cache_dir.name} p{page_number}")
    if matches:
        return _load_geometry(matches[0]), "OCR_CACHE"
    return load_native_geometry(pdf_path, page_number), "NATIVE_PDF_TEXT"


def _usable_geometry(geometry: dict | None) -> bool:
    if not isinstance(geometry, dict):
        return False
    try:
        width, height = geometry["width"], geometry["height"]
        if not all(isinstance(x, int) and x > 0 for x in (width, height)):
            return False
        words = [OCRWord.from_dict(word) for word in geometry.get("words") or []]
        if not all(math.isfinite(box) for word in words for box in (word.left, word.top, word.width, word.height)):
            return False
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
    return any(word.text.strip() and word.width > 0 and word.height > 0
               and word.left < width and word.top < height and word.right > 0 and word.bottom > 0
               for word in words)


def _numeric_targets(candidates: list[dict]) -> dict[str, dict]:
    targets = {}
    for candidate in candidates:
        box = (candidate.get("source_location") or {}).get("bbox")
        values = (candidate.get("context") or {}).get("values") or []
        if box and any(re.search(r"\d", str(value.get("raw_value") or "")) for value in values):
            targets[candidate["chunk_id"]] = box
    return targets


def _covered_targets(geometry: dict, targets: dict[str, dict]) -> set[str]:
    centers = [(word["left"] + word["width"] / 2, word["top"] + word["height"] / 2)
               for word in geometry.get("words") or [] if re.search(r"\d", str(word.get("text") or ""))]
    return {
        key for key, box in targets.items()
        if 0 <= box["left"] < box["right"] <= geometry["width"]
        and 0 <= box["top"] < box["bottom"] <= geometry["height"]
        and any(box["left"] <= x <= box["right"] and box["top"] <= y <= box["bottom"] for x, y in centers)
    }


def _fallback_page(page, text: str, candidates: list[dict], config: PipelineConfig, document_id: str, number: int) -> tuple[dict, str, dict]:
    native = _native_geometry(page, text, config.ocr_dpi)
    targets = _numeric_targets(candidates)
    native_covered = _covered_targets(native, targets)
    native_usable = is_text_usable(text, config) and _usable_geometry(native)
    audit = {"numeric_targets": len(targets), "native_targets_covered": len(native_covered), "ocr_status": "NOT_NEEDED"}
    if native_usable and native_covered == targets.keys():
        return native, "NATIVE_PDF_TEXT", audit

    audit["ocr_reason"] = "NATIVE_TEXT_INADEQUATE" if not native_usable else "NATIVE_TABLE_COVERAGE_INCOMPLETE"
    try:
        result = ocr_page(page, document_id=document_id, page_number=number, config=config).page_result
    except (OSError, RuntimeError, TesseractError, TesseractNotFoundError) as error:
        audit.update(ocr_status="FAILED", ocr_error=type(error).__name__)
    else:
        ocr = {"text": result.text, "words": [word.to_dict() for word in result.words],
               "width": result.width, "height": result.height}
        covered = _covered_targets(ocr, targets)
        audit.update(ocr_targets_covered=len(covered), ocr_rotation=result.applied_rotation,
                     ocr_width=result.width, ocr_height=result.height)
        if (_usable_geometry(ocr) and (not targets or bool(covered))
                and (not native_usable or native_covered < covered)):
            audit["ocr_status"] = "USED"
            return ocr, "OCR_FALLBACK", audit
        audit["ocr_status"] = "INSUFFICIENT_OR_NO_COVERAGE_GAIN"

    if native_usable:
        return native, "NATIVE_PDF_TEXT", audit
    return {**native, "text": "", "words": []}, "SOURCE_UNAVAILABLE", audit


def read_document_source(
    pdf_path: Path,
    document_id: str,
    cache_dir: Path,
    table_candidates: dict[int, list[dict]],
    *,
    registered: dict[int, Path] | None = None,
    ocr_config: PipelineConfig | None = None,
    ignore_saved: bool = False,
) -> DocumentSource:
    """Open each page once and share OCR between localization and document context."""
    cache_paths = defaultdict(list)
    if not ignore_saved:
        for path in sorted(cache_dir.glob("p[0-9][0-9][0-9][0-9]_*.json")):
            cache_paths[int(path.name[1:5])].append(path)
    registered = {} if ignore_saved else (registered or {})
    result = DocumentSource({}, {}, [])
    cached_context_pages = set()
    with pymupdf.open(pdf_path) as pdf:
        invalid_pages = sorted(set(table_candidates) - set(range(1, len(pdf) + 1)))
        if invalid_pages:
            raise ValueError(f"Invalid source pages for {pdf_path}: {invalid_pages}")
        for number, page in enumerate(pdf, 1):
            paths = cache_paths[number]
            candidates = table_candidates.get(number, [])
            registration = registered.get(number)
            if ocr_config is None:
                cached = _load_geometry(paths[-1]) if paths else None
                text = str(cached.get("text") or "") if cached is not None else page.get_text("text")
                if cached is not None:
                    cached_context_pages.add(number)
                if candidates:
                    if registration is not None and registration.exists():
                        result.table_pages[number] = (_load_geometry(registration), "REGISTERED_PAGE_GEOMETRY")
                    elif len(paths) > 1:
                        raise RuntimeError(f"Ambiguous OCR cache for {document_id} p{number}")
                    elif cached is not None:
                        result.table_pages[number] = (cached, "OCR_CACHE")
                    else:
                        result.table_pages[number] = (_native_geometry(page, text, 250), "NATIVE_PDF_TEXT")
                result.page_texts[number] = text
                continue

            saved = []
            if registration is not None and registration.exists():
                saved.append((registration, "REGISTERED_PAGE_GEOMETRY"))
            if len(paths) == 1:
                saved.append((paths[0], "OCR_CACHE"))
            rejected = ["AMBIGUOUS_OCR_CACHE"] if len(paths) > 1 else []
            valid_saved = []
            for path, source in saved:
                try:
                    loaded = _load_geometry(path)
                except (OSError, ValueError):
                    rejected.append(source + "_UNREADABLE")
                    continue
                if _usable_geometry(loaded):
                    valid_saved.append((loaded, source))
                else:
                    rejected.append(source + "_INVALID_GEOMETRY")
            if valid_saved:
                geometry, source = valid_saved[0]
                audit = {"ocr_status": "REUSED_SOURCE"}
                # Preserve the document text contract when registered geometry has no text.
                cached = next((item for item, kind in valid_saved if kind == "OCR_CACHE"), None)
                text = str(cached.get("text") or "") if cached is not None else page.get_text("text")
                if cached is not None:
                    cached_context_pages.add(number)
            else:
                geometry, source, audit = _fallback_page(page, page.get_text("text"), candidates, ocr_config, document_id, number)
                text = geometry["text"]
            result.page_texts[number] = text
            if candidates:
                result.table_pages[number] = (geometry, source)
            result.audit.append({"document_id": document_id, "page": number, "table_rows": len(candidates),
                                 "geometry_source": source, "word_count": len(geometry.get("words") or []),
                                 "rejected_sources": rejected, **audit})
    result.page_texts = dict(sorted(result.page_texts.items(), key=lambda item: (item[0] not in cached_context_pages, item[0])))
    return result
