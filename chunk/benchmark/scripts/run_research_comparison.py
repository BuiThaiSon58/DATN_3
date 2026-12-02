"""Run the frozen configurations on Development and Adaptation only."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run_manual import BENCH, ROOT, digest, load_configuration, read, snapshot_for, verify


STUDY = BENCH / "results/begin_period_v1_1"
REVISION = STUDY / "gold_opening_date_revision_124_20261128"
DATA = BENCH / "data"
DEV_INPUTS = {"source": "source", "chunks": "chunking", "pdf": "pdf"}


def link_tree(source, target):
    for path in source.rglob("*"):
        if path.is_file():
            dest = target / path.relative_to(source)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dest)


def invoke(stage, entry, flags, log):
    src = stage / "chunk/benchmark/src"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (stage, src, src / "sgstr")))}
    with log.open("xb") as stream:
        command = [sys.executable, "-B", "-X", "utf8", str(entry), *map(str, flags)]
        stream.write((json.dumps(command, ensure_ascii=False) + "\n").encode("utf-8"))
        stream.flush()
        result = subprocess.run(command,
                                cwd=stage, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"Exit {result.returncode}. See {log}")


def infer(job):
    dataset, split, method, stage, dest = job
    if (dest / "manifest.json").is_file():
        validate_inference(dataset, method, dest)
        print(dataset, split, method["id"], "inference reused", flush=True)
        return
    dest.mkdir(parents=True, exist_ok=False)
    entry = stage / "chunk/benchmark/src/sgstr"
    flags = ["--output-dir", dest, "--e2-change-level", method["e2_change_level"],
             "--c8-contract", method["c8_contract"]]
    if method["semantic_publication_gate"]:
        flags.append("--semantic-publication-gate")
    if dataset == "development":
        entry /= "temporal_pipeline.py"
    else:
        entry /= "pipeline.py"
        inputs = DATA / dataset
        flags.extend(["--deferred-root", inputs / "pdf", "--chunking-root", inputs / "chunks",
                      "--include-pdf-manifest", inputs / f"splits/{split}/pdf_manifest.jsonl"])
    invoke(stage, entry, flags, dest.with_suffix(".inference.log"))
    validate_inference(dataset, method, dest)
    print(dataset, split, method["id"], "inference complete", flush=True)


def validate_inference(dataset, method, dest):
    manifest = read(dest / "manifest.json")
    expected = ("INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS" if dataset == "development"
                else "INFERENCE_COMPLETE_NO_GOLD_ACCESS")
    if manifest["status"] != expected or manifest.get("gold_accessed") or manifest.get("query_accessed"):
        raise ValueError(f"Invalid inference status in {dest}")
    for key in ("e2_change_level", "semantic_publication_gate", "c8_contract"):
        if key == "semantic_publication_gate" and dataset == "development" and key not in manifest:
            # The archived Development entry point does not include this CLI flag in its manifest.
            continue
        if manifest[key] != method[key]:
            raise ValueError(f"Configuration mismatch for {key} in {dest}")
    for name in ("decisions", "source_evidence"):
        verify(dest / f"{name}.jsonl", manifest[f"{name}_sha256"])


def score(job, evaluator):
    dataset, split, method, stage, dest = job
    if dataset == "development":
        entry = stage / "chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py"
        flags = ["--inference-dir", dest, "--output-dir", dest / "evaluation"]
    else:
        entry = evaluator
        inputs = DATA / dataset
        flags = ["--benchmark-root", REVISION, "--chunking-root", inputs / "chunks", "--run-dir", dest,
                 "--include-pdf-manifest", inputs / f"splits/{split}/pdf_manifest.jsonl"]
    summary = (dest / "evaluation/evaluation_summary.json" if dataset == "development"
               else dest / "gold_evaluation_summary.json")
    if summary.is_file():
        print(dataset, split, method["id"], "score reused", flush=True)
        return
    invoke(stage, entry, flags, dest.with_suffix(".evaluation.log"))
    print(dataset, split, method["id"], "scored", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", help="Resume the named comparison_ run under each dataset.")
    args = parser.parse_args()
    lock, config, matrix, methods = load_configuration()
    evaluator = ROOT / config["evaluator"]
    verify(evaluator, lock["locked_references_sha256"][config["evaluator"]])
    rescore = read(STUDY / "adaptation_gold124_rescore_20261128/RESCORE_MANIFEST.json")
    if args.resume and (Path(args.resume).name != args.resume or not args.resume.startswith("comparison_")):
        parser.error("--resume requires a comparison_ directory name")
    name = args.resume or ("comparison_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8])
    stages = {}
    snapshots = {}
    jobs = []
    outputs = {}
    with tempfile.TemporaryDirectory(prefix="sgstr-research-", dir=BENCH / "results") as temp:
        for method in methods.values():
            if method["evaluation_only"]:
                continue
            version = method["source_snapshot"]
            if version not in stages:
                snapshot, snapshots[version] = snapshot_for(lock, matrix, method)
                stage = Path(temp) / version
                with tarfile.open(snapshot) as archive:
                    if any("/data/" in member.name and "/benchmark/" in member.name for member in archive.getmembers()):
                        raise ValueError("Unexpected benchmark data in source archive")
                    archive.extractall(stage, filter="data")
                for source, target in DEV_INPUTS.items():
                    link_tree(DATA / "development" / source, stage / "chunk/benchmark" / target)
                stages[version] = stage
            for dataset, split in (("development", "all"), ("adaptation", "dev"), ("adaptation", "test")):
                batch = BENCH / "results" / dataset / name
                outputs[dataset] = batch
                jobs.append((dataset, split, method, stages[version], batch / split / method["id"]))
        verify(DATA / "adaptation/chunks/chunks_clean.jsonl", rescore["clean_chunks_sha256"])
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(infer, jobs))
            verify(REVISION / "value_period_gold.jsonl", rescore["revised_gold_sha256"])
            for stage in stages.values():
                sealed = stage / "chunk/benchmark/sealed"
                link_tree(DATA / "development/extracted", sealed)
                link_tree(DATA / "development/gold", sealed)
            list(pool.map(lambda job: score(job, evaluator), jobs))
        for dataset, batch in outputs.items():
            files = {path.relative_to(batch).as_posix(): digest(path) for path in sorted(batch.rglob("*"))
                     if path.is_file()}
            gold = (DATA / "development/gold" if dataset == "development" else REVISION) / "value_period_gold.jsonl"
            manifest = {"dataset": dataset, "gold_path": gold.relative_to(ROOT).as_posix(),
                        "gold_sha256": digest(gold),
                        "method_ids": list(methods), "snapshots_sha256": snapshots,
                        "configurations": list(methods.values()),
                        "chunks_sha256": digest(DATA / dataset / "chunks/chunks_clean.jsonl"),
                        "evaluator_sha256": digest(stages["v1.0"] / "chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py"
                                                   if dataset == "development" else evaluator),
                        "final_inference_run": False, "outputs_sha256": files}
            with (batch / "run_manifest.json").open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(manifest, indent=2) + "\n")
            print(batch, flush=True)


if __name__ == "__main__":
    main()
