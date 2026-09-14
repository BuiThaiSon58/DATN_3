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
CANDIDATE_ANNOTATIONS_PATH = PROJECT_ROOT / "data" / "gold" / "candidate_annotations.jsonl"
CANDIDATE_PROVENANCE_PATH = PROJECT_ROOT / "data" / "gold" / "candidate_provenance.jsonl"
CANDIDATE_PROVENANCE_BATCH_DIR = PROJECT_ROOT / "data" / "gold" / "candidate_provenance_batches_temp"
UNIQUE_CANDIDATES_PATH = PROJECT_ROOT / "data" / "output" / "unique_candidates_for_provenance.jsonl"
GOLD_EVIDENCE_FILE = PROJECT_ROOT / "data" / "gold" / "gold_evidence.jsonl"
EVALUATION_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "evaluation"

HARD_GOLD_OUTPUT = PROJECT_ROOT / "data" / "output" / "hard_filtering_gold.jsonl"
HARD_EXTRACTED_OUTPUT = PROJECT_ROOT / "data" / "output" / "hard_filtering_extracted.jsonl"
SOFT_GOLD_OUTPUT = PROJECT_ROOT / "data" / "output" / "soft_reranking_gold.jsonl"
SOFT_EXTRACTED_OUTPUT = PROJECT_ROOT / "data" / "output" / "soft_reranking_extracted.jsonl"

TOP_N = 30
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True
FINAL_QUERY_SET_PENDING = False

RUN_FROZEN_PROVENANCE_STAGES_ONLY = True
FROZEN_POOL_SHA256 = "2b26508cbbdfc5510e82042c685a4b0d0bdfbfc1826ad004c9a5f13ce8cb8ca5"
FROZEN_LOCK_SHA256 = "d809c9cd7c9f60a21f3fbeacfed08d1146e634a823a6d395e95ba5217f938e5c"

PREPARE_CANDIDATE_PROVENANCE = False
PREPARE_CANDIDATE_PROVENANCE_BATCHES = False
BUILD_GOLD_EVIDENCE = False
RUN_HARD_FILTERING = True
RUN_SOFT_RERANKING = True
RERANK_PROVENANCE_MODES = ("gold",)
RUN_EVALUATION = True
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
