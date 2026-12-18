"""Run SG-STR independently and adapt issued periods to the retrieval corpus."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

from src.settings import profile
from src.utils.io import read_jsonl, write_jsonl
from src.utils.provenance_matching import normalize_period, period_key


ROOT = Path(__file__).resolve().parents[2]
RUNNER = Path(__file__).with_name("pipeline.py")
INTERVAL_TYPES = {"RANGE", "QUARTER", "HALF_YEAR", "YEAR"}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def evidence_period(value):
    period = normalize_period(value)
    if period and period["type"] in INTERVAL_TYPES and period.get("start") and period.get("end"):
        period["type"] = "RANGE"
    return period


def canonical_key(value):
    return period_key(evidence_period(value))


def run_sgstr(chunking_root: Path, pdf_root: Path, destination: Path, *, jobs: int = 4,
              chunk_file: Path | None = None, allow_ocr: bool = True, cache_root: Path | None = None) -> None:
    """Process each source document once, without passing any query or Gold input."""
    if jobs < 1:
        raise ValueError("jobs must be positive")
    chunk_file = (chunk_file or chunking_root / "chunks_clean.jsonl").resolve()
    documents = sorted({r["source_file"] for r in read_jsonl(chunk_file)
                        if r["chunk_type"] == "table_row"})
    if not documents:
        raise ValueError("No table documents for SG-STR")
    owner = pdf_root.resolve()
    if any(not (owner / file).resolve().is_relative_to(owner) for file in documents):
        raise ValueError("A chunk refers to a PDF outside the source directory")
    missing = [file for file in documents if not (owner / file).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing source PDFs: {missing}")
    destination.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "OMP_THREAD_LIMIT": os.environ.get("OMP_THREAD_LIMIT", "1")}
    settings = profile("sgstr")
    flags = ["--e2-change-level", settings["e2_change_level"], "--c8-contract", settings["hsv_contract"]]
    if settings["publication_gate"]:
        flags.append("--semantic-publication-gate")
    if allow_ocr and settings["source_ocr_fallback"]:
        flags.append("--source-ocr-fallback")
    if cache_root is not None:
        flags.extend(("--source-cache-root", str(cache_root.resolve())))
    write_json(destination / "input_manifest.json", {
        "chunks": str(chunk_file),
        "chunks_sha256": sha256(chunk_file),
        "pdf_sha256": {file: sha256(pdf_root / file) for file in documents},
        "runner_sha256": sha256(RUNNER),
        "source_access_sha256": sha256(RUNNER.with_name("source_access.py")),
        "begin_period_sha256": sha256(RUNNER.with_name("begin_period.py")),
        "flags": flags, "ocr_threads_per_process": env["OMP_THREAD_LIMIT"],
    })

    def infer(job):
        number, file = job
        tag = f"document_{number:02d}"
        subset = destination / f"{tag}.jsonl"
        write_jsonl(subset, [{"source_file": file}])
        print(f"SG-STR OCR {tag} {file}", flush=True)
        log = destination / f"{tag}.log"
        with log.open("wb") as stream:
            process = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", "-m", "src.sgstr.pipeline",
                 "--deferred-root", str(pdf_root.resolve()), "--chunking-root", str(chunking_root.resolve()),
                 "--chunks-file", str(chunk_file),
                 "--output-dir", str((destination / tag).resolve()), "--include-pdf-manifest", str(subset.resolve()),
                 *flags], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False,
            )
        if process.returncode:
            raise RuntimeError(f"SG-STR failed for {file}. See {log}")
        print(f"SG-STR done {tag}", flush=True)

    with ThreadPoolExecutor(max_workers=min(jobs, len(documents))) as executor:
        list(executor.map(infer, enumerate(documents, 1)))


def load_inference(root: Path, chunks_sha256: str) -> tuple[dict, dict]:
    folders = [root] if (root / "manifest.json").is_file() else sorted(root.glob("document_*"))
    folders = [folder for folder in folders if folder.is_dir()]
    if not folders:
        raise ValueError(f"No completed SG-STR run folders under {root}")
    decisions, evidence = {}, {}
    for folder in folders:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        expected = {"status": "INFERENCE_COMPLETE_NO_GOLD_ACCESS", "gold_accessed": False, "query_accessed": False,
                    "semantic_publication_gate": True, "c8_contract": "verified_membership", "e2_change_level": "SEMANTIC_V3",
                    "chunks_sha256": chunks_sha256}
        if any(manifest.get(key) != value for key, value in expected.items()):
            raise ValueError(f"SG-STR configuration or chunk hash mismatch in {folder}")
        for stem, target in (("decisions", decisions), ("source_evidence", evidence)):
            path = folder / f"{stem}.jsonl"
            if sha256(path) != manifest[f"{stem}_sha256"]:
                raise ValueError(f"SG-STR output hash mismatch in {path}")
            count = 0
            with path.open(encoding="utf-8-sig") as stream:
                for line in stream:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    chunk_id = row["chunk_id"]
                    if chunk_id in target:
                        raise ValueError(f"Duplicate SG-STR row {chunk_id}")
                    if stem == "source_evidence":
                        e2 = row.get("e2") or {}
                        row = {"e2": {"status": e2.get("status"), "alignment_evidence": [
                            {k: item.get(k) for k in ("value_index", "raw_value", "published_period")}
                            for item in e2.get("alignment_evidence") or []
                        ]}}
                    target[chunk_id] = row
                    count += 1
            if count != manifest["records"]:
                raise ValueError(f"SG-STR row count mismatch in {path}")
    return decisions, evidence


def _reconciled_periods(chunk: dict, decision: dict, evidence: dict) -> list[dict] | None:
    values = chunk["context"]["values"]
    e2 = evidence.get("e2") or {}
    if e2.get("status") != "PASS":
        return None
    indexed = {}
    for item in e2.get("alignment_evidence") or []:
        index = item.get("value_index")
        published = item.get("published_period") or {}
        if not isinstance(published, dict):
            return None
        has_dates = published.get("date") or (published.get("start") and published.get("end"))
        period = evidence_period(published) if has_dates else None
        if (type(index) is not int or index in indexed or not 0 <= index < len(values)
                or item.get("raw_value") != values[index].get("raw_value") or canonical_key(period) is None):
            return None
        indexed[index] = period
    expected = {canonical_key({"type": key[0], "date": key[1]}) if len(key) == 2
                else canonical_key({"type": key[0], "start": key[1], "end": key[2]})
                for key in decision.get("final_period_keys", []) if len(key) in (2, 3)}
    if not values or len(indexed) != len(values) or expected != {canonical_key(p) for p in indexed.values()}:
        return None
    return [indexed[index] for index in range(len(values))]


def apply_sgstr(chunks: list[dict], decisions: dict, evidence: dict) -> tuple[list[dict], list[dict]]:
    """Use complete RECONCILE publications, keeping original values and chunk IDs."""
    table_ids = {r["chunk_id"] for r in chunks if r["chunk_type"] == "table_row"}
    if decisions.keys() != table_ids or evidence.keys() != table_ids:
        raise ValueError(f"Incomplete SG-STR population. Expected {len(table_ids)} table rows, got {len(decisions)} decisions and {len(evidence)} traces")
    updated, audit = [], []
    for chunk in chunks:
        k = chunk["chunk_id"]
        if k not in decisions:
            updated.append(chunk)
            continue
        decision = decisions[k]
        if (decision.get("source_file"), decision.get("source_page")) != (chunk["source_file"], chunk["page"]):
            raise ValueError(f"SG-STR source identity mismatch for {k}")
        item = {"chunk_id": k, "decision": decision["decision"], "reason": decision.get("reason"), "applied": False}
        if decision["decision"] == "RECONCILE":
            periods = _reconciled_periods(chunk, decision, evidence[k])
            if periods is None:
                item["adapter_rejection"] = "INCOMPLETE_OR_INCONSISTENT_PUBLICATION"
            else:
                chunk = deepcopy(chunk)
                ctx = chunk["context"]
                by_key = {}
                for value, period in zip(ctx["values"], periods, strict=True):
                    value["period"] = period
                    value["period_label"] = period.get("label") or period.get("date") or f"{period['start']}/{period['end']}"
                    by_key.setdefault(canonical_key(period), period)
                ctx["evidence_periods"] = list(by_key.values())
                item["applied"] = True
        audit.append(item)
        updated.append(chunk)
    return updated, audit
