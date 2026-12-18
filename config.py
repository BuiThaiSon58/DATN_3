"""Single configuration source for the end-to-end candidate retrieval pipeline."""

from src.settings import ROOT as PROJECT_ROOT, ocr_settings, profile, repo_path


_PATHS = profile("paths")
_RQ1 = profile("experiments/rq1")
_RETRIEVAL = profile("retrieval")
_OCR = ocr_settings()

PDF_DIR = repo_path(_PATHS["pdf_dir"])
METADATA_FILE = repo_path(_PATHS["metadata"])
CHUNK_FILE = repo_path(_PATHS["chunks"])
CHUNK_DIR = CHUNK_FILE.parent
QUERY_FILE = repo_path(_PATHS["queries"])
RQ1_GOLD_DIR = repo_path(_PATHS["rq1_gold"])
RQ1_OUTPUT_DIR = repo_path(_PATHS["legacy_rq1_output"])
RQ1A_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1a" / "top100"
RQ1B_OUTPUT_DIR = RQ1_OUTPUT_DIR / "rq1b" / "top100"
OUTPUT_FILE = repo_path(_RQ1["pool"])
CANDIDATE_LOCK_FILE = repo_path(_RQ1["lock"])
CANDIDATE_ANNOTATIONS_PATH = repo_path(_RQ1["candidate_annotations"])
CANDIDATE_PROVENANCE_PATH = repo_path(_RQ1["candidate_provenance"])
CANDIDATE_PROVENANCE_BATCH_DIR = PROJECT_ROOT / "data" / "gold" / "candidate_provenance_batches_temp"
UNIQUE_CANDIDATES_PATH = RQ1_OUTPUT_DIR / "shared" / "unique_candidates_for_provenance.jsonl"
GOLD_EVIDENCE_FILE = RQ1_GOLD_DIR / "gold_evidence.jsonl"
EVALUATION_OUTPUT_DIR = RQ1A_OUTPUT_DIR / "evaluation"

HARD_GOLD_OUTPUT = RQ1A_OUTPUT_DIR / "hard_filtering_gold.jsonl"
HARD_EXTRACTED_OUTPUT = RQ1B_OUTPUT_DIR / "hard_filtering_extracted.jsonl"
SOFT_GOLD_OUTPUT = RQ1A_OUTPUT_DIR / "soft_reranking_gold.jsonl"
SOFT_EXTRACTED_OUTPUT = RQ1B_OUTPUT_DIR / "soft_reranking_extracted.jsonl"

TOP_N = _RETRIEVAL["bm25_depth"]
REBUILD_CHUNKS = False
CANDIDATE_POOL_BUILD_ONCE = True
FINAL_QUERY_SET_PENDING = False

RUN_FROZEN_PROVENANCE_STAGES_ONLY = True
FROZEN_POOL_SHA256 = _RQ1["frozen_pool_sha256"]
FROZEN_LOCK_SHA256 = _RQ1["frozen_lock_sha256"]

PREPARE_CANDIDATE_PROVENANCE = False
PREPARE_CANDIDATE_PROVENANCE_BATCHES = False
BUILD_GOLD_EVIDENCE = False
RUN_HARD_FILTERING = True
RUN_SOFT_RERANKING = True
RERANK_PROVENANCE_MODES = tuple(_RQ1["provenance_modes"])
RUN_EVALUATION = True
SOFT_LAMBDA = _RETRIEVAL["soft_lambda"]
PROVENANCE_FIELD_WEIGHTS = _RETRIEVAL["field_weights"]

OCR_DPI = _OCR["ocr_dpi"]
OCR_LANGUAGES = _OCR["ocr_languages"]
TESSERACT_CMD = _OCR["tesseract_cmd"]
TESSDATA_DIR = repo_path(_OCR["tessdata_dir"])
