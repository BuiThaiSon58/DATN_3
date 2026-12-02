"""Word-level Tesseract OCR with deterministic JSON caching."""

from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from src.parsing.image_preprocessing import deskew_image, grayscale_image, rotate_image, threshold_image
from src.parsing.text_quality import normalize_extracted_text
from src.schemas.models import OCRPageResult, OCRWord, PipelineConfig

LOGGER = logging.getLogger("orientation")
RIGHT_ANGLE_ROTATIONS = (0, 90, 180, 270)
FINANCIAL_KEYWORDS = (
    "tai san", "nguon von", "doanh thu", "loi nhuan", "ma so",
    "thuyet minh", "quy", "nam",
)


@dataclass(frozen=True)
class OcrResult:
    page_result: OCRPageResult
    from_cache: bool

    @property
    def text(self) -> str:
        return self.page_result.text


@dataclass(frozen=True)
class OrientationDecision:
    original_orientation: int | None
    applied_rotation: int
    corrected: bool
    method: str
    confidence: float | None
    candidates: dict[str, float]


def _cache_path(cache_dir: Path, document_id: str, page: int, config: PipelineConfig) -> Path:
    language_key = re.sub(r"[^0-9A-Za-z_-]+", "-", "-".join(config.ocr_languages)).strip("-")
    preprocessing = (
        f"g{int(config.ocr_grayscale)}a{int(config.ocr_autorotate)}"
        f"or2c{config.orientation_osd_min_confidence:g}m{config.orientation_fallback_min_margin:g}"
        f"rp{config.orientation_corrected_page_psm}"
        f"d{int(config.ocr_deskew)}t{int(config.ocr_thresholding)}"
    )
    return cache_dir / document_id / (
        f"p{page:04d}_dpi{config.ocr_dpi}_{language_key}_oem{config.tesseract_oem}_"
        f"psm{config.tesseract_psm}_{preprocessing}.json"
    )


def render_page_image(page: Any, dpi: int) -> Any:
    """Render a PyMuPDF page as an RGB Pillow image at the configured DPI."""
    import pymupdf
    from PIL import Image

    pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def _tesseract_config(config: PipelineConfig, *, include_psm: bool = True) -> str:
    options = [f"--oem {config.tesseract_oem}"]
    if include_psm:
        options.append(f"--psm {config.tesseract_psm}")
    if config.preserve_interword_spaces:
        options.append("-c preserve_interword_spaces=1")
    return " ".join(options)


_MISSING = object()


def _with_tesseract_command(config: PipelineConfig) -> tuple[Any, str, str | object]:
    import pytesseract

    previous = pytesseract.pytesseract.tesseract_cmd
    previous_tessdata: str | object = os.environ.get("TESSDATA_PREFIX", _MISSING)
    if config.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = config.tesseract_cmd
    if config.tessdata_dir:
        os.environ["TESSDATA_PREFIX"] = str(Path(config.tessdata_dir).resolve())
    return pytesseract, previous, previous_tessdata


def _restore_tesseract_command(
    pytesseract: Any, previous: str, previous_tessdata: str | object,
) -> None:
    pytesseract.pytesseract.tesseract_cmd = previous
    if previous_tessdata is _MISSING:
        os.environ.pop("TESSDATA_PREFIX", None)
    else:
        os.environ["TESSDATA_PREFIX"] = str(previous_tessdata)


def _right_angle(value: Any) -> int | None:
    try:
        normalized = int(round(float(value))) % 360
    except (TypeError, ValueError):
        return None
    return normalized if normalized in RIGHT_ANGLE_ROTATIONS else None


def _downscale_for_orientation(image: Any, maximum_dimension: int) -> Any:
    """Return a cheap orientation image without changing the OCR image."""
    if max(image.size) <= maximum_dimension:
        return image
    preview = image.copy()
    preview.thumbnail((maximum_dimension, maximum_dimension))
    return preview


def _fold_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def orientation_score(data: dict[str, list[Any]]) -> float:
    """Score one quick-OCR candidate using auditable OCR/layout signals."""
    tokens: list[tuple[int, str, float, int, int, int, int]] = []
    texts = data.get("text") or []
    for index, raw in enumerate(texts):
        text = normalize_extracted_text(str(raw))
        if not text or not any(character.isalnum() for character in text):
            continue
        try:
            confidence = max(0.0, float(data.get("conf", [0] * len(texts))[index]))
            left = int(data.get("left", [0] * len(texts))[index])
            top = int(data.get("top", [0] * len(texts))[index])
            width = int(data.get("width", [0] * len(texts))[index])
            height = int(data.get("height", [0] * len(texts))[index])
            line_number = int(data.get("line_num", [index] * len(texts))[index])
            block_number = int(data.get("block_num", [0] * len(texts))[index])
            paragraph_number = int(data.get("par_num", [0] * len(texts))[index])
        except (IndexError, TypeError, ValueError):
            continue
        line_key = block_number * 1_000_000 + paragraph_number * 1_000 + line_number
        tokens.append((line_key, text, confidence, left, top, width, height))
    if not tokens:
        return 0.0
    meaningful = sum(len(re.sub(r"[^\wÀ-ỹ]", "", text, flags=re.UNICODE)) >= 2
                     for _, text, *_ in tokens)
    mean_confidence = sum(item[2] for item in tokens) / len(tokens)
    lines: dict[int, list[tuple[int, int, int, int]]] = {}
    for line_key, _, _, left, top, width, height in tokens:
        lines.setdefault(line_key, []).append((left, top, width, height))
    horizontal = 0
    for boxes in lines.values():
        left = min(box[0] for box in boxes)
        top = min(box[1] for box in boxes)
        right = max(box[0] + box[2] for box in boxes)
        bottom = max(box[1] + box[3] for box in boxes)
        horizontal += right - left >= 1.8 * max(1, bottom - top)
    folded = _fold_text(" ".join(item[1] for item in tokens))
    keyword_hits = sum(keyword in folded for keyword in FINANCIAL_KEYWORDS)
    token_score = min(1.0, len(tokens) / 80)
    meaningful_ratio = meaningful / len(tokens)
    line_score = min(1.0, len(lines) / 20)
    confidence_score = min(1.0, mean_confidence / 100)
    keyword_score = min(1.0, keyword_hits / 3)
    horizontal_score = horizontal / len(lines) if lines else 0.0
    return round(
        0.25 * token_score + 0.20 * meaningful_ratio + 0.15 * line_score
        + 0.20 * confidence_score + 0.10 * keyword_score + 0.10 * horizontal_score,
        4,
    )


def choose_fallback_rotation(
    scores: dict[int, float], *, min_score: float, min_margin: float,
) -> tuple[int, float]:
    """Choose a rotation only when it clearly beats both 0° and runner-up."""
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    best_rotation, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    confidence = max(0.0, best_score - second_score)
    if best_rotation == 0:
        return 0, confidence
    if (best_score < min_score
            or best_score - scores.get(0, 0.0) < min_margin
            or confidence < min_margin):
        return 0, confidence
    return best_rotation, confidence


def _fallback_orientation(
    image: Any, pytesseract: Any, config: PipelineConfig, page_number: int,
) -> OrientationDecision:
    preview = _downscale_for_orientation(image, config.orientation_fallback_max_dimension)
    scores: dict[int, float] = {}
    quick_config = f"--oem {config.tesseract_oem} --psm {config.orientation_fallback_psm}"
    for rotation in RIGHT_ANGLE_ROTATIONS:
        try:
            data = pytesseract.image_to_data(
                rotate_image(preview, rotation), lang="+".join(config.ocr_languages),
                config=quick_config, output_type=pytesseract.Output.DICT,
            )
            scores[rotation] = orientation_score(data)
        except Exception as exc:
            LOGGER.debug("page=%d rotation=%d quick OCR failed: %s", page_number, rotation, exc)
            scores[rotation] = 0.0
    selected, confidence = choose_fallback_rotation(
        scores, min_score=config.orientation_fallback_min_score,
        min_margin=config.orientation_fallback_min_margin,
    )
    LOGGER.info(
        "page=%d selected_rotation=%d score=%.4f method=fallback_scoring candidates=%s",
        page_number, selected, scores[selected], scores,
    )
    return OrientationDecision(
        None, selected, selected != 0, "fallback_scoring", round(confidence, 4),
        {str(key): value for key, value in scores.items()},
    )


def normalize_orientation(
    image: Any, config: PipelineConfig, page_number: int = 0,
) -> tuple[Any, OrientationDecision]:
    """Normalize to reading orientation using reliable OSD or conservative fallback."""
    if not config.ocr_autorotate:
        return image, OrientationDecision(None, 0, False, "disabled", None, {})
    pytesseract, previous, previous_tessdata = _with_tesseract_command(config)
    try:
        preview = _downscale_for_orientation(image, config.orientation_fallback_max_dimension)
        try:
            output = pytesseract.image_to_osd(
                preview, config=_tesseract_config(config, include_psm=False),
                output_type=pytesseract.Output.DICT,
            )
            original = _right_angle(output.get("orientation"))
            rotation = _right_angle(output.get("rotate"))
            confidence = float(output.get("orientation_conf", 0) or 0)
            if rotation is not None and confidence >= config.orientation_osd_min_confidence:
                decision = OrientationDecision(
                    original, rotation, rotation != 0, "tesseract_osd", confidence, {},
                )
                LOGGER.info(
                    "page=%d osd_orientation=%s confidence=%.2f applied_rotation=%d method=tesseract_osd",
                    page_number, original, confidence, rotation,
                )
                return rotate_image(image, rotation), decision
            LOGGER.warning(
                "page=%d OSD unreliable (orientation=%s rotation=%s confidence=%.2f); evaluating candidates",
                page_number, original, rotation, confidence,
            )
        except Exception as exc:
            LOGGER.warning("page=%d OSD failed (%s); evaluating candidates", page_number, exc)
        decision = _fallback_orientation(image, pytesseract, config, page_number)
        return rotate_image(image, decision.applied_rotation), decision
    finally:
        _restore_tesseract_command(pytesseract, previous, previous_tessdata)


def preprocess_image(
    image: Any, config: PipelineConfig, page_number: int = 0,
) -> tuple[Any, OrientationDecision]:
    """Apply preprocessing and return orientation audit metadata."""
    result = grayscale_image(image) if config.ocr_grayscale else image
    result, orientation = normalize_orientation(result, config, page_number)
    result = deskew_image(result) if config.ocr_deskew else result
    result = threshold_image(result) if config.ocr_thresholding else result
    return result, orientation


def _words_from_data(data: dict[str, list[Any]], config: PipelineConfig) -> list[OCRWord]:
    words: list[OCRWord] = []
    for index, raw_text in enumerate(data.get("text", [])):
        text = normalize_extracted_text(str(raw_text))
        if not text:
            continue
        try:
            confidence = float(data["conf"][index])
        except (KeyError, TypeError, ValueError):
            confidence = -1.0
        words.append(OCRWord(
            text=text,
            confidence=confidence if config.ocr_keep_confidence else -1.0,
            left=int(data["left"][index]), top=int(data["top"][index]),
            width=int(data["width"][index]), height=int(data["height"][index]),
            block_num=int(data["block_num"][index]), par_num=int(data["par_num"][index]),
            line_num=int(data["line_num"][index]), word_num=int(data["word_num"][index]),
            low_confidence=(config.ocr_keep_confidence and 0 <= confidence < config.ocr_min_word_confidence),
        ))
    return words


def _text_from_words(words: list[OCRWord]) -> str:
    grouped: dict[tuple[int, int, int], list[OCRWord]] = {}
    for word in words:
        grouped.setdefault((word.block_num, word.par_num, word.line_num), []).append(word)
    lines = [" ".join(word.text for word in sorted(line, key=lambda item: item.left))
             for _, line in sorted(grouped.items())]
    return normalize_extracted_text("\n".join(lines))


def run_tesseract(image: Any, config: PipelineConfig) -> OCRPageResult:
    """Return raw text plus every non-empty OCR token and its geometry/confidence."""
    pytesseract, previous, previous_tessdata = _with_tesseract_command(config)
    try:
        data = pytesseract.image_to_data(
            image,
            lang="+".join(config.ocr_languages),
            config=_tesseract_config(config),
            output_type=pytesseract.Output.DICT,
        )
    finally:
        _restore_tesseract_command(pytesseract, previous, previous_tessdata)
    words = _words_from_data(data, config)
    confidences = [word.confidence for word in words if word.confidence >= 0]
    retained_words = words if config.ocr_keep_word_boxes else []
    return OCRPageResult(
        text=_text_from_words(words), words=retained_words,
        width=int(image.width), height=int(image.height), source="ocr",
        mean_confidence=(sum(confidences) / len(confidences) if confidences else None),
    )


def _serialize_result(result: OCRPageResult) -> dict[str, Any]:
    return {
        "text": result.text, "words": [word.to_dict() for word in result.words],
        "width": result.width, "height": result.height, "source": result.source,
        "mean_confidence": result.mean_confidence,
        "original_orientation": result.original_orientation,
        "applied_rotation": result.applied_rotation,
        "orientation_corrected": result.orientation_corrected,
        "orientation_method": result.orientation_method,
        "orientation_confidence": result.orientation_confidence,
        "orientation_candidates": result.orientation_candidates,
    }


def _deserialize_result(value: dict[str, Any], config: PipelineConfig) -> OCRPageResult:
    word_values = []
    for raw_word in value.get("words") or []:
        item = dict(raw_word)
        if "low_confidence" not in item:
            confidence = float(item.get("confidence", -1))
            item["low_confidence"] = config.ocr_keep_confidence and 0 <= confidence < config.ocr_min_word_confidence
        word_values.append(OCRWord.from_dict(item))
    return OCRPageResult(
        text=str(value.get("text") or ""),
        words=word_values,
        width=int(value.get("width") or 0), height=int(value.get("height") or 0),
        source="ocr", mean_confidence=value.get("mean_confidence"),
        original_orientation=value.get("original_orientation"),
        applied_rotation=int(value.get("applied_rotation") or 0),
        orientation_corrected=bool(value.get("orientation_corrected", False)),
        orientation_method=str(value.get("orientation_method") or "legacy_cache"),
        orientation_confidence=value.get("orientation_confidence"),
        orientation_candidates={str(key): float(score) for key, score in
                                (value.get("orientation_candidates") or {}).items()},
    )


def ocr_page(
    page: Any,
    *,
    document_id: str,
    page_number: int,
    config: PipelineConfig | None = None,
    cache_dir: Path | None = None,
    force: bool = False,
    **legacy_options: Any,
) -> OcrResult:
    """OCR one page, caching text, word boxes, geometry and confidence as JSON."""
    if config is None:
        config = PipelineConfig(
            ocr_enabled=True,
            ocr_dpi=int(legacy_options.get("dpi", 300)),
            ocr_languages=tuple(legacy_options.get("languages", ("vie", "eng"))),
            force_ocr=force,
            tesseract_cmd=legacy_options.get("executable"),
            tessdata_dir=legacy_options.get("tessdata_dir"),
        )
    cache_path = _cache_path(cache_dir, document_id, page_number, config) if cache_dir else None
    if cache_path is not None and cache_path.exists() and not (force or config.force_ocr):
        return OcrResult(_deserialize_result(
            json.loads(cache_path.read_text(encoding="utf-8")), config,
        ), True)
    image, orientation = preprocess_image(
        render_page_image(page, config.ocr_dpi), config, page_number,
    )
    ocr_config = replace(config, tesseract_psm=config.orientation_corrected_page_psm) \
        if orientation.corrected else config
    raw_result = run_tesseract(image, ocr_config)
    result = OCRPageResult(
        text=raw_result.text, words=raw_result.words,
        width=raw_result.width, height=raw_result.height,
        source=raw_result.source, mean_confidence=raw_result.mean_confidence,
        original_orientation=orientation.original_orientation,
        applied_rotation=orientation.applied_rotation,
        orientation_corrected=orientation.corrected,
        orientation_method=orientation.method,
        orientation_confidence=orientation.confidence,
        orientation_candidates=orientation.candidates,
    )
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(_serialize_result(result), ensure_ascii=False), encoding="utf-8", newline="\n",
        )
    return OcrResult(result, False)
