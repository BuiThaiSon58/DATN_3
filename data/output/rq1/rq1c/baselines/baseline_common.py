"""Common, Gold-isolated infrastructure for RQ1c baseline inference."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping


BASELINE_DIR = Path(__file__).resolve().parent


def find_repo_root(start: Path = BASELINE_DIR) -> Path:
    for path in (start, *start.parents):
        if (path / "config.py").is_file() and (path / "src").is_dir():
            return path
    raise RuntimeError("Repository root not found")


REPO_ROOT = find_repo_root()
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.parsing.ocr import ocr_page  # noqa: E402
from src.schemas.models import OCRPageResult, PipelineConfig  # noqa: E402
from src.utils.provenance_matching import period_key  # noqa: E402


@dataclass(frozen=True)
class RestrictedCandidate:
    """Only fields allowed to influence baseline temporal inference."""

    chunk_id: str
    document_id: str
    chunk_type: str
    source_file: str
    source_page: int | None
    source_bbox: dict[str, int] | None
    row_label: str | None
    table_title: str | None
    raw_values: tuple[str, ...]


@dataclass(frozen=True)
class CandidateBundle:
    inference: RestrictedCandidate
    decision_only_extracted_periods: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class OCRPageBundle:
    result: OCRPageResult
    pdf_sha256: str
    config_sha256: str
    cache_hit: bool
    runtime_ms: float


FORBIDDEN_INFERENCE_PARTS = (
    "/data/gold/",
    "rq1c_source_evidence.jsonl",
    "rq1c_final_decisions.jsonl",
    "e2_header_value_period_alignment.jsonl",
)


def normalized_path(path: Path) -> str:
    return "/" + str(path.resolve()).replace("\\", "/").lower().lstrip("/")


def assert_inference_path_allowed(path: Path) -> None:
    normalized = normalized_path(path)
    if any(part in normalized for part in FORBIDDEN_INFERENCE_PARTS):
        raise PermissionError(f"Forbidden during baseline inference: {path}")


def sha256(path: Path) -> str:
    assert_inference_path_allowed(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    assert_inference_path_allowed(path)
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    assert_inference_path_allowed(path)
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    assert_inference_path_allowed(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    assert_inference_path_allowed(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")


def load_config(path: Path | None = None) -> dict[str, Any]:
    return read_json(path or BASELINE_DIR / "baseline_config.json")


def resolve_repo_path(value: str) -> Path:
    path = (REPO_ROOT / value).resolve()
    assert_inference_path_allowed(path)
    return path


def verify_frozen_inputs(config: Mapping[str, Any]) -> dict[str, Any]:
    pool = resolve_repo_path(str(config["frozen_pool"]))
    lock = resolve_repo_path(str(config["frozen_lock"]))
    observed_pool = sha256(pool)
    observed_lock = sha256(lock)
    expected_pool = str(config["expected_pool_sha256"]).lower()
    expected_lock = str(config["expected_lock_sha256"]).lower()
    if observed_pool != expected_pool or observed_lock != expected_lock:
        raise RuntimeError(
            "Frozen integrity mismatch: "
            f"pool={observed_pool} expected={expected_pool}; "
            f"lock={observed_lock} expected={expected_lock}"
        )
    return {
        "pool": {"path": str(pool.relative_to(REPO_ROOT)), "sha256": observed_pool},
        "lock": {"path": str(lock.relative_to(REPO_ROOT)), "sha256": observed_lock},
    }


def _restricted_candidate(raw: Mapping[str, Any]) -> CandidateBundle:
    context = raw.get("context") if isinstance(raw.get("context"), Mapping) else {}
    location = raw.get("source_location") if isinstance(raw.get("source_location"), Mapping) else {}
    bbox = location.get("bbox")
    safe_bbox = None
    if isinstance(bbox, Mapping) and all(key in bbox for key in ("left", "top", "right", "bottom")):
        safe_bbox = {key: int(bbox[key]) for key in ("left", "top", "right", "bottom")}
    values = context.get("values") if isinstance(context.get("values"), list) else []
    raw_values = tuple(
        str(item.get("raw_value") or "")
        for item in values
        if isinstance(item, Mapping)
    )
    periods = context.get("evidence_periods")
    extracted = tuple(dict(item) for item in periods if isinstance(item, Mapping)) \
        if isinstance(periods, list) else ()
    page_value = location.get("page")
    inference = RestrictedCandidate(
        chunk_id=str(raw.get("chunk_id") or ""),
        document_id=str(raw.get("document_id") or ""),
        chunk_type=str(raw.get("chunk_type") or ""),
        source_file=str(raw.get("source_file") or ""),
        source_page=int(page_value) if page_value is not None else None,
        source_bbox=safe_bbox,
        row_label=str(context.get("row_label")) if context.get("row_label") is not None else None,
        table_title=str(context.get("table_title")) if context.get("table_title") is not None else None,
        raw_values=raw_values,
    )
    if not inference.chunk_id:
        raise ValueError("Candidate without chunk_id")
    return CandidateBundle(inference, extracted)


def load_restricted_candidates(pool_path: Path, config: Mapping[str, Any]) -> list[CandidateBundle]:
    rows = read_jsonl(pool_path)
    unique: dict[str, CandidateBundle] = {}
    signatures: dict[str, str] = {}
    for row in rows:
        candidates = row.get("candidates")
        if not isinstance(candidates, list):
            raise ValueError("Frozen pool row has invalid candidates")
        for raw in candidates:
            if not isinstance(raw, Mapping):
                raise ValueError("Frozen pool contains a non-object candidate")
            bundle = _restricted_candidate(raw)
            signature = canonical_json_sha256({
                "inference": asdict(bundle.inference),
                "decision_only_extracted_periods": bundle.decision_only_extracted_periods,
            })
            existing = signatures.get(bundle.inference.chunk_id)
            if existing is not None and existing != signature:
                raise ValueError(f"Conflicting duplicate candidate: {bundle.inference.chunk_id}")
            signatures[bundle.inference.chunk_id] = signature
            unique[bundle.inference.chunk_id] = bundle
    output = [unique[key] for key in sorted(unique)]
    table_count = sum(item.inference.chunk_type == "table_row" for item in output)
    text_count = sum(item.inference.chunk_type == "text" for item in output)
    expected = (
        int(config["expected_unique_candidates"]),
        int(config["expected_table_candidates"]),
        int(config["expected_text_candidates"]),
    )
    actual = (len(output), table_count, text_count)
    if actual != expected:
        raise RuntimeError(f"Frozen candidate counts differ: actual={actual}, expected={expected}")
    return output


def canonical_period_keys(periods: Iterable[Mapping[str, Any]]) -> list[tuple[str, ...]]:
    keys = {
        key for item in periods
        if (key := period_key(item, reporting=False)) is not None
    }
    return sorted(keys)


def json_period_keys(periods: Iterable[Mapping[str, Any]]) -> list[list[str]]:
    return [list(key) for key in canonical_period_keys(periods)]


def build_pipeline_config(config: Mapping[str, Any]) -> PipelineConfig:
    value = config["ocr"]
    tessdata = resolve_repo_path(str(value["tessdata_dir"]))
    return PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=int(value["dpi"]),
        ocr_languages=tuple(value["languages"]),
        tesseract_cmd=str(value["tesseract_cmd"]),
        tessdata_dir=str(tessdata),
        tesseract_psm=int(value["psm"]),
        tesseract_oem=int(value["oem"]),
        ocr_grayscale=bool(value["grayscale"]),
        ocr_autorotate=bool(value["autorotate"]),
        ocr_deskew=bool(value["deskew"]),
        ocr_thresholding=bool(value["thresholding"]),
        ocr_min_word_confidence=float(value["min_word_confidence"]),
    )


def ocr_config_hash(config: Mapping[str, Any]) -> str:
    return canonical_json_sha256(config["ocr"])


def load_ocr_page(
    pdf_path: Path,
    *,
    document_id: str,
    page_number: int,
    pipeline_config: PipelineConfig,
    cache_root: Path,
    config_hash: str,
) -> OCRPageBundle:
    assert_inference_path_allowed(pdf_path)
    assert_inference_path_allowed(cache_root)
    if not pdf_path.is_file():
        raise FileNotFoundError(str(pdf_path))
    pdf_hash = sha256(pdf_path)
    # Keep the Windows path below MAX_PATH while retaining the complete hashes
    # in OCRPageBundle/manifest. Collision-resistant prefixes identify the cache
    # directories; the document folder is hashed for the same reason.
    cache_dir = cache_root / f"pdf-{pdf_hash[:16]}" / f"cfg-{config_hash[:16]}"
    cache_document_id = "doc-" + hashlib.sha256(document_id.encode("utf-8")).hexdigest()[:16]
    assert_inference_path_allowed(cache_dir)
    import pymupdf

    started = time.perf_counter()
    with pymupdf.open(pdf_path) as document:
        if page_number < 1 or page_number > document.page_count:
            raise IndexError(f"Page {page_number} outside 1..{document.page_count}: {pdf_path.name}")
        result = ocr_page(
            document.load_page(page_number - 1),
            document_id=cache_document_id,
            page_number=page_number,
            config=pipeline_config,
            cache_dir=cache_dir,
        )
    return OCRPageBundle(
        result=result.page_result,
        pdf_sha256=pdf_hash,
        config_sha256=config_hash,
        cache_hit=result.from_cache,
        runtime_ms=round((time.perf_counter() - started) * 1000, 3),
    )


def git_head() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None

