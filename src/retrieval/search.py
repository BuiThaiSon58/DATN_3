"""Search a chunk index with provenance derived from the question."""

import json
import os
from pathlib import Path

from src.provenance.query_provenance import extract_query_provenance
from src.settings import profile
from src.sgstr.integration import sha256, write_json
from src.utils.io import read_jsonl

from .hard_filter import run_hard_filtering
from .indexer import BM25Index
from .retriever import retrieve
from .soft_reranker import run_soft_reranking


def save_index(chunks: Path, output: Path) -> Path:
    index = BM25Index(read_jsonl(chunks))
    output.mkdir(parents=True, exist_ok=False)
    path = output / "index.json"
    try:
        chunk_reference = os.path.relpath(chunks.resolve(), output.resolve())
    except ValueError:
        chunk_reference = str(chunks.resolve())
    write_json(path, {"chunks": chunk_reference, "chunks_sha256": sha256(chunks),
                      "term_frequencies": index.term_frequencies, "lengths": index.lengths,
                      "average_length": index.average_length, "idf": index.idf})
    return path


def load_index(path: Path) -> BM25Index:
    data = json.loads(path.read_text(encoding="utf-8"))
    chunks = path.parent / data["chunks"]
    if sha256(chunks) != data["chunks_sha256"]:
        raise ValueError("The indexed chunk file changed")
    return BM25Index.from_statistics(read_jsonl(chunks), data)


def search(index: BM25Index, question: str, method: str = "bm25") -> list[dict]:
    cfg = profile("retrieval")
    candidates = retrieve(index, question, cfg["bm25_depth"])
    if method == "bm25":
        return candidates
    companies = {company for row in index.chunks
                 if (company := (row.get("document_metadata") or {}).get("company"))}
    provenance = extract_query_provenance(question, companies)
    required_fields = [key for key, value in provenance.items() if value]
    if not required_fields:
        return candidates[:cfg["ranking_depth"]]
    queries = [{"query_id": "query", "query": question, "gold_query_provenance": provenance,
                "required_fields": required_fields}]
    pools = [{"query_id": "query", "candidates": candidates}]
    if method == "hard":
        ranking = run_hard_filtering(queries, pools, provenance_mode="extracted")
    else:
        ranking = run_soft_reranking(queries, pools, provenance_mode="extracted",
                                     soft_lambda=cfg["soft_lambda"], field_weights=cfg["field_weights"])
    by_id = {row["chunk_id"]: row for row in candidates}
    return [{**by_id[row["chunk_id"]], **row} for row in ranking[0]["ranking"][:cfg["ranking_depth"]]]
