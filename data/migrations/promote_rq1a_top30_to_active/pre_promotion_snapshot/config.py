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
CANDIDATE_PROVENANCE_PATH = PROJECT_ROOT / "data" / "gold" / "candidate_provenance.jsonl"
UNIQUE_CANDIDATES_PATH = PROJECT_ROOT / "data" / "output" / "unique_candidates_for_provenance.jsonl"
GOLD_EVIDENCE_FILE = PROJECT_ROOT / "data" / "gold" / "gold_evidence.jsonl"
EVALUATION_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "evaluation"

HARD_GOLD_OUTPUT = PROJECT_ROOT / "data" / "output" / "hard_filtering_gold.jsonl"
HARD_EXTRACTED_OUTPUT = PROJECT_ROOT / "data" / "output" / "hard_filtering_extracted.jsonl"
SOFT_GOLD_OUTPUT = PROJECT_ROOT / "data" / "output" / "soft_reranking_gold.jsonl"
SOFT_EXTRACTED_OUTPUT = PROJECT_ROOT / "data" / "output" / "soft_reranking_extracted.jsonl"

TOP_N = 20
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True
FINAL_QUERY_SET_PENDING = True

RUN_FROZEN_PROVENANCE_STAGES_ONLY = False
FROZEN_POOL_SHA256 = "3e809a6ae05ed78f185f521f060de883ff04ae4ffe461a2677b900a3d983891f"
FROZEN_LOCK_SHA256 = "b8f3f18b353333111fe570ce773ddc0c648b3927c758e2c5a6c7301296e9ad5b"

PREPARE_CANDIDATE_PROVENANCE = False
RUN_HARD_FILTERING = False
RUN_SOFT_RERANKING = False
RERANK_PROVENANCE_MODES = ("gold",)
RUN_EVALUATION = False
SOFT_LAMBDA = 0.5
PROVENANCE_FIELD_WEIGHTS = {
    "company": 1.0,
    "reporting_period": 1.0,
    "evidence_periods": 1.0,
    "scope": 1.0,
    "statement_type": 1.0,
}

OCR_DPI = 250
OCR_LANGUAGES = ("vie", "eng")
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TESSDATA_DIR = PROJECT_ROOT / "data" / "tessdata"
