"""Verify the SG-STR Final v1 artifact and replay only the frozen evaluator."""

import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EVALUATOR = ROOT / "chunk/benchmark/src/evaluation/evaluator.py"
ISSUED = {"KEEP_VERIFIED", "RECONCILE"}
METRIC_FIELDS = {
    "PS-EM": ("original_chunk_exact", "final_chunk_exact"),
    "VPM-EM": ("original_value_exact", "final_value_exact"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def jsonl(path):
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique_index(rows):
    indexed = {}
    for row in rows:
        key = row["chunk_id"]
        require(key not in indexed, f"Duplicate chunk ID: {key}")
        indexed[key] = row
    return indexed


def period_consistency(chunks, gold, methods):
    spec = importlib.util.spec_from_file_location("frozen_evaluator", EVALUATOR)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    value_keys = {
        cid: [evaluator.period_key(value.get("period")) for value in row["context"]["values"]]
        for cid, row in chunks.items()
    }
    report = {}
    for method in methods:
        decisions = unique_index(jsonl(ROOT / "frozen" / method / "decisions.jsonl"))
        require(decisions.keys() == chunks.keys(), f"Decision cohort: {method}")
        counts = defaultdict(Counter)
        mismatches = []
        for cid, decision in decisions.items():
            original = {evaluator.normalize_emitted_key(key) for key in decision["original_period_keys"]}
            value_set = {key for key in value_keys[cid] if key is not None}
            counts[gold[cid]["annotation_status"]]["equal" if original == value_set else "unequal"] += 1
            if original != value_set:
                mismatches.append(cid)
        report[method] = {
            "by_annotation_status": {
                status: {"equal": counter["equal"], "unequal": counter["unequal"]}
                for status, counter in sorted(counts.items())
            },
            "mismatch_ids": sorted(mismatches),
        }
    return report


def aggregate(rows, metric, extracted=False):
    original_field, final_field = METRIC_FIELDS[metric]
    by_pdf = defaultdict(list)
    counts = Counter()
    for row in rows:
        original = row[original_field]
        final = original if extracted else row[final_field]
        issued = not extracted and row["decision"] in ISSUED
        counts.update({
            "n": 1,
            "exact": int(final),
            "initial_mismatch": int(not original),
            "initial_correct": int(original),
            "corrected": int(not original and final),
            "false_corrections": int(original and not final),
            "net_error_reduction": int(final) - int(original),
            "issued": int(issued),
            "correct_issued": int(issued and final),
            "wrong_issued": int(issued and not final),
        })
        by_pdf[row["source_file"]].append(final)
    counts["pdfs"] = len(by_pdf)
    return {
        **counts,
        "micro_pct": 100 * counts["exact"] / counts["n"],
        "macro_pdf_pct": 100 * sum(sum(v) / len(v) for v in by_pdf.values()) / len(by_pdf),
        "precision_pct": 100 * counts["correct_issued"] / counts["issued"] if counts["issued"] else None,
        "coverage_pct": 100 * counts["issued"] / counts["n"],
    }


def bootstrap(scored):
    import numpy as np

    reports = {}
    for metric, (_, field) in METRIC_FIELDS.items():
        groups = defaultdict(lambda: [0, 0, 0])
        newer = unique_index(scored["sgstr_v1_1"])
        for row in scored["sgstr_v1_0"]:
            other = newer[row["chunk_id"]]
            require(row["source_file"] == other["source_file"], "PDF changed for matched ID")
            counts = groups[row["source_file"]]
            counts[0] += 1
            counts[1] += row[field]
            counts[2] += other[field]
        matrix = np.array([groups[pdf] for pdf in sorted(groups)])
        n_pdfs = len(matrix)
        draws = np.random.Generator(np.random.PCG64(20261207)).integers(
            0, n_pdfs, size=(20000, n_pdfs)
        )
        sampled = matrix[draws].sum(axis=1)
        old = 100 * sampled[:, 1] / sampled[:, 0]
        new = 100 * sampled[:, 2] / sampled[:, 0]
        reports[metric] = {
            key: np.percentile(values, [2.5, 97.5]).tolist()
            for key, values in (("v1_0_pct", old), ("v1_1_pct", new), ("paired_pp", new - old))
        }
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New directory for replay outputs")
    parser.add_argument("--bootstrap", action="store_true", help="Reproduce the paired PDF intervals (NumPy)")
    args = parser.parse_args()
    out = args.out.resolve()
    require(out != ROOT and not out.is_relative_to(ROOT / "frozen"), "Use a separate replay directory")
    manifest = read(ROOT / "MANIFEST.json")
    for path, digest in manifest["package_files_sha256"].items():
        require(file_hash(ROOT / path) == digest, f"Hash mismatch: {path}")
    gold = unique_index(jsonl(ROOT / "inputs/gold/value_period_gold.jsonl"))
    chunks = unique_index(
        row for row in jsonl(ROOT / "inputs/chunks/chunks_clean.jsonl") if row["chunk_type"] == "table_row"
    )
    cohort = read(ROOT / "audit/FINAL_GOLD_V1_SCORING_COHORT.json")
    approved = {cid for cid, row in gold.items() if row["annotation_status"] == "HUMAN_APPROVED"}
    excluded = {cid for cid, row in gold.items() if row["annotation_status"] == "EXCLUDED"}
    require(gold.keys() == chunks.keys() == approved | excluded, "Gold/chunk cohort mismatch")
    require(approved == set(cohort["approved_chunk_ids"]), "Approved ID mismatch")
    require(excluded == {row["chunk_id"] for row in cohort["excluded"]}, "Excluded ID mismatch")
    out.mkdir(parents=True, exist_ok=False)
    methods = manifest["runnable_methods"]
    invariant = period_consistency(chunks, gold, methods)
    require(invariant == read(ROOT / "audit/PERIOD_REPRESENTATION_INVARIANT.json")["methods"], "Invariant results differ")
    scored = {}
    for method in methods:
        run = out / method
        run.mkdir()
        for name in ("decisions.jsonl", "source_evidence.jsonl", "manifest.json"):
            shutil.copyfile(ROOT / "frozen" / method / name, run / name)
        command = [
            sys.executable, "-B", "-X", "utf8", str(EVALUATOR),
            "--benchmark-root", str(ROOT / "inputs/gold"),
            "--chunking-root", str(ROOT / "inputs/chunks"),
            "--include-pdf-manifest", str(ROOT / "inputs/SOURCE_PDF_MANIFEST.jsonl"),
            "--run-dir", str(run),
        ]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        scored[method] = list(jsonl(run / "gold_evaluation_records.jsonl"))
        reference = list(jsonl(ROOT / "frozen" / method / "gold_evaluation_records.jsonl"))
        require(scored[method] == reference, f"Scored row objects differ: {method}")
        require(len(scored[method]) == len(approved), f"Incorrect score count: {method}")
        actual = read(run / "gold_evaluation_summary.json")
        expected = read(ROOT / "frozen" / method / "gold_evaluation_summary.json")
        for section in ("population", "decision_counts_on_approved_gold", "chunk_level", "value_mapping_level"):
            require(actual[section] == expected[section], f"Evaluator summary difference: {method}/{section}")
        print(f"{method}: {len(reference)} scored rows identical")
    tables = []
    for expected in read(ROOT / "frozen/metrics.json")["records"]:
        if expected["cohort"] != "all":
            continue
        method, metric = expected["method"], expected["metric"]
        extracted = method == "extracted"
        counts = aggregate(scored[methods[0] if extracted else method], metric, extracted=extracted)
        for key, value in counts.items():
            frozen = expected[key]
            equal = math.isclose(frozen, value, abs_tol=1e-10) if isinstance(value, float) else value == frozen
            require(equal, f"Final aggregate mismatch: {method}/{metric}/{key}")
        tables.append({"method": method, "metric": metric, **counts})
    require(len(tables) == 12, "Expected six methods by two metrics")
    result = {"status": "LOCAL_SCORING_REPLAY_MATCH", "methods": methods, "aggregate_metrics": tables}
    if args.bootstrap:
        result["bootstrap"] = bootstrap(scored)
        expected = read(ROOT / "audit/BOOTSTRAP_EXPECTED_ROUNDED.json")
        rounded = {
            metric: {key: [round(value, 2) for value in values] for key, values in groups.items()}
            for metric, groups in result["bootstrap"].items()
        }
        require(rounded == expected, "Paired bootstrap intervals differ")
    (out / "REPLAY_VALIDATION.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("LOCAL_SCORING_REPLAY_MATCH")


if __name__ == "__main__":
    main()
