"""Single configuration source for the end-to-end candidate retrieval pipeline."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

PDF_DIR = PROJECT_ROOT / "data" / "pdf"
METADATA_FILE = PROJECT_ROOT / "data" / "metadata" / "documents.json"
CHUNK_DIR = PROJECT_ROOT / "data" / "chunks"
CHUNK_FILE = CHUNK_DIR / "chunks.jsonl"
QUERY_FILE = PROJECT_ROOT / "data" / "queries" / "queries.jsonl"
OUTPUT_FILE = PROJECT_ROOT / "data" / "output" / "query_candidates.jsonl"
CANDIDATE_LOCK_FILE = PROJECT_ROOT / "data" / "output" / "query_candidates.lock.json"

TOP_N = 20
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True

OCR_DPI = 250
OCR_LANGUAGES = ("vie", "eng")
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TESSDATA_DIR = PROJECT_ROOT / "data" / "tessdata"
