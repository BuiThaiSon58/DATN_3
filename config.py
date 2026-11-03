"""Single configuration source for the end-to-end candidate retrieval pipeline."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

PDF_DIR = PROJECT_ROOT / "data" / "pdf"
METADATA_FILE = PROJECT_ROOT / "data" / "metadata" / "documents.json"
CHUNK_DIR = PROJECT_ROOT / "data" / "chunks"
CHUNK_FILE = CHUNK_DIR / "chunks.jsonl"
QUERY_FILE = PROJECT_ROOT / "data" / "queries" / "queries.jsonl"
RQ1_GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "rq1"
RQ1_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "rq1"
RQ1A_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1a" / "v2"
RQ1B_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1b" / "v2"
OUTPUT_FILE = RQ1_OUTPUT_DIR / "shared" / "v2" / "query_candidates_v2.jsonl"
CANDIDATE_LOCK_FILE = RQ1_OUTPUT_DIR / "shared" / "v2" / "query_candidates_v2.lock.json"
CANDIDATE_ANNOTATIONS_PATH = RQ1_GOLD_DIR / "candidate_annotations.jsonl"
CANDIDATE_PROVENANCE_PATH = RQ1_GOLD_DIR / "candidate_provenance.jsonl"
CANDIDATE_PROVENANCE_BATCH_DIR = PROJECT_ROOT / "data" / "gold" / "candidate_provenance_batches_temp"
UNIQUE_CANDIDATES_PATH = RQ1_OUTPUT_DIR / "shared" / "unique_candidates_for_provenance.jsonl"
GOLD_EVIDENCE_FILE = RQ1_GOLD_DIR / "gold_evidence.jsonl"
EVALUATION_OUTPUT_DIR = RQ1A_OUTPUT_DIR / "evaluation"

HARD_GOLD_OUTPUT = RQ1A_OUTPUT_DIR / "hard_filtering_gold.jsonl"
HARD_EXTRACTED_OUTPUT = RQ1B_OUTPUT_DIR / "hard_filtering_extracted.jsonl"
SOFT_GOLD_OUTPUT = RQ1A_OUTPUT_DIR / "soft_reranking_gold.jsonl"
SOFT_EXTRACTED_OUTPUT = RQ1B_OUTPUT_DIR / "soft_reranking_extracted.jsonl"

TOP_N = 30
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True
FINAL_QUERY_SET_PENDING = False

RUN_FROZEN_PROVENANCE_STAGES_ONLY = True
FROZEN_POOL_SHA256 = "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678"
FROZEN_LOCK_SHA256 = "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a"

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
