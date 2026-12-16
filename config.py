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
RQ1A_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1a" / "top100"
RQ1B_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1b" / "top100"
OUTPUT_FILE = RQ1_GOLD_DIR / "query_candidates_top100.jsonl"
CANDIDATE_LOCK_FILE = RQ1_GOLD_DIR / "query_candidates_top100.lock.json"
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

TOP_N = 100
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True
FINAL_QUERY_SET_PENDING = False

RUN_FROZEN_PROVENANCE_STAGES_ONLY = True
FROZEN_POOL_SHA256 = "b400039ea55ad3d94f42af4b109588b90edcefaccf518649ef5a00b8bf68b36a"
FROZEN_LOCK_SHA256 = "57fb8e7261efb486ca7844c6d16e7e098023354cb76d9d6a371d3bcc6bcf14b4"

PREPARE_CANDIDATE_PROVENANCE = False
PREPARE_CANDIDATE_PROVENANCE_BATCHES = False
BUILD_GOLD_EVIDENCE = False
RUN_HARD_FILTERING = True
RUN_SOFT_RERANKING = True
RERANK_PROVENANCE_MODES = ("extracted",)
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
