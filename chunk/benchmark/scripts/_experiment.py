"""Resolve benchmark configuration without opening dataset contents."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from _input_paths import result_input_path

BENCHMARK = Path(__file__).resolve().parents[1]
METHODS = BENCHMARK / "configs/methods"
DATASETS = BENCHMARK / "configs/datasets"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    path = result_input_path(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def launch(entrypoint, arguments):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(BENCHMARK / entrypoint), *map(str, arguments)],
        cwd=BENCHMARK.parents[1],
        check=False,
    ).returncode


def run(evaluate=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", required=True, choices=sorted(p.stem for p in METHODS.glob("*.json")))
    parser.add_argument("--dataset", required=True, choices=sorted(p.stem for p in DATASETS.glob("*.json")))
    parser.add_argument("--run-dir", type=Path, help="Override the default output directory.")
    args = parser.parse_args()
    method = load(METHODS / (args.method + ".json"))
    dataset = load(DATASETS / (args.dataset + ".json"))
    if method.get("evaluation_only"):
        parser.error("Extracted is scored from original periods in the comparison of completed runs.")
    folder = args.run_dir.resolve() if args.run_dir else BENCHMARK / dataset["results"] / args.method
    if evaluate:
        if (folder / "evaluation").exists() or any(
            result_input_path(folder / filename).exists() for filename in (
                "gold_evaluation_records.jsonl", "gold_evaluation_summary.json",
            )
        ):
            parser.error(f"Evaluation already exists in {folder}. Select a fresh run directory.")
    elif folder.exists() and any(folder.iterdir()):
        parser.error(f"Output directory is not empty: {folder}")
    method_args = ["--e2-change-level", method["e2_change_level"], "--c8-contract", method["c8_contract"]]
    if method["semantic_publication_gate"]:
        method_args.append("--semantic-publication-gate")
    if dataset["runner"] == "registered":
        if evaluate:
            return launch("scripts/sgstr_exact/evaluate_exact_sgstr.py",
                          ["--inference-dir", folder, "--output-dir", folder / "evaluation"])
        return launch("src/sgstr/temporal_pipeline.py", ["--output-dir", folder, *method_args])

    pdf = BENCHMARK / dataset["pdf_root"]
    chunks = BENCHMARK / dataset["chunking_root"]
    split = ["--include-pdf-manifest", BENCHMARK / dataset["split"]] if "split" in dataset else []
    if not evaluate:
        return launch("src/sgstr/pipeline.py", [
            "--deferred-root", pdf, "--chunking-root", chunks, "--output-dir", folder,
            *split, *method_args,
        ])
    if not (folder / "manifest.json").is_file():
        parser.error(f"No completed run manifest in {folder}")
    manifest = load(folder / "manifest.json")
    if (manifest.get("status") != "INFERENCE_COMPLETE_NO_GOLD_ACCESS"
            or manifest.get("gold_accessed") is not False
            or manifest.get("query_accessed") is not False):
        parser.error("The manifest must certify completed Gold-blind inference.")
    if any(manifest.get(key) != method[key] for key in (
        "e2_change_level", "semantic_publication_gate", "c8_contract",
    )):
        parser.error("The run manifest does not match the selected method.")
    for key, path in (
        ("chunks_sha256", chunks / "chunks_clean.jsonl"),
        ("decisions_sha256", folder / "decisions.jsonl"),
        ("source_evidence_sha256", folder / "source_evidence.jsonl"),
    ):
        if not result_input_path(path).is_file() or manifest.get(key) != sha256(path):
            parser.error(f"Missing or changed inference artifact: {path}")
    pdf_args = ["--independent-pdf-root", pdf] if dataset.get("independent") else []
    return launch("src/evaluation/evaluator.py", [
        "--benchmark-root", BENCHMARK / dataset["gold_root"], "--chunking-root", chunks,
        "--run-dir", folder, *split, *pdf_args,
    ])
