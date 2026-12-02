"""Preview or execute frozen Final configurations."""

import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path
from uuid import uuid4


BENCH = Path(__file__).resolve().parents[1]
ROOT = BENCH.parents[1]
FREEZE = BENCH / "results/method_freeze"
RESULTS = BENCH / "results"
DATASETS = {
    "final_v1": ("final_test", "FINAL_GOLD_V1_FREEZE_MANIFEST.json", "input_sha256"),
    "final_v2": ("final_test_v2", "FINAL_V2_FREEZE_MANIFEST.json", "locked_input_sha256"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(path, expected):
    if digest(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")


def load_configuration():
    lock = read(FREEZE / "METHOD_FREEZE_MANIFEST.json")
    for name in ("FINAL_EVALUATION_CONFIG_MANIFEST.json", "FINAL_EVALUATION_PROTOCOL.md"):
        verify(FREEZE / name, lock["outputs_sha256"][name])
    config = read(FREEZE / "FINAL_EVALUATION_CONFIG_MANIFEST.json")
    matrix_path = config["authoritative_configuration_matrix"]["path"]
    verify(ROOT / matrix_path, lock["locked_references_sha256"][matrix_path])
    matrix = read(ROOT / matrix_path)
    methods = {entry["id"]: entry for entry in matrix["configurations"]}
    if list(methods) != config["method_ids"]:
        raise ValueError("Method IDs differ between the frozen configuration and matrix")
    return lock, config, matrix, methods


def snapshot_for(lock, matrix, method):
    version = method["source_snapshot"].replace(".", "_")
    snapshot = lock["source_snapshots"][version]
    if matrix["source_archive_sha256"][version] != snapshot["sha256"]:
        raise ValueError(f"Snapshot disagreement for {version}")
    path = ROOT / snapshot["path"]
    verify(path, snapshot["sha256"])
    return path, snapshot["sha256"]


def verify_inputs(data, hashes, pdf_hashes):
    for path, expected in hashes.items():
        verify(ROOT / path, expected)
    ocr = data / "chunks/ocr_cache"
    actual = {path.relative_to(ROOT).as_posix() for path in ocr.rglob("*") if path.is_file()}
    recorded = {path for path in hashes if "/ocr_cache/" in path}
    if actual != recorded:
        raise ValueError("OCR cache inventory does not match the frozen dataset")
    pdf_dir = data / "pdf"
    if {path.name for path in pdf_dir.glob("*.pdf")} != set(pdf_hashes):
        raise ValueError("PDF inventory does not match the frozen dataset")
    for name, expected in pdf_hashes.items():
        verify(pdf_dir / name, expected)


def verify_completed_run(folder, expected_run, method):
    if read(folder / "manual_run.json") != expected_run:
        raise ValueError("Run provenance does not match the selected dataset and snapshot")
    manifest = read(folder / "manifest.json")
    if (manifest.get("status") != "INFERENCE_COMPLETE_NO_GOLD_ACCESS"
            or manifest.get("gold_accessed") is not False
            or manifest.get("query_accessed") is not False):
        raise ValueError("Inference manifest does not attest completed Gold-blind inference")
    for key in ("e2_change_level", "semantic_publication_gate", "c8_contract"):
        if manifest.get(key) != method[key]:
            raise ValueError(f"Inference configuration mismatch: {key}")
    for key, path in (
        ("decisions_sha256", folder / "decisions.jsonl"),
        ("source_evidence_sha256", folder / "source_evidence.jsonl"),
    ):
        verify(path, manifest[key])
    if manifest.get("chunks_sha256") != expected_run["chunks_sha256"]:
        raise ValueError("Inference chunks do not match the selected dataset")


def run_directory(parser, args):
    if args.run_dir is None and args.action == "evaluate":
        parser.error("--run-dir must name the completed inference run")
    results = RESULTS.resolve()
    if args.run_dir is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return results / f"{args.dataset}_{args.method}_{timestamp}_{uuid4().hex[:8]}"
    folder = args.run_dir.resolve()
    if folder == results or not folder.is_relative_to(results):
        raise ValueError("--run-dir must be a subdirectory of benchmark/results")
    return folder


def infer_all(parser, args, methods):
    folder = run_directory(parser, args)
    print(f"Batch directory: {folder}", flush=True)
    if args.execute:
        folder.mkdir(parents=True, exist_ok=False)
    for method_id, method in methods.items():
        if method["evaluation_only"]:
            print(f"{method_id}: scored during evaluation", flush=True)
            continue
        command = [sys.executable, "-B", str(Path(__file__).resolve()), "infer",
                   "--dataset", args.dataset, "--method", method_id,
                   "--run-dir", str(folder / method_id)]
        if args.execute:
            command.append("--execute")
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            print(f"Batch stopped at {method_id}. Batch directory: {folder}", file=sys.stderr)
            return result.returncode
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "infer", "evaluate"))
    parser.add_argument("--dataset", choices=DATASETS, default="final_v1")
    parser.add_argument("--method", default="sgstr_v1_1",
                        help="Frozen method ID, or all to infer every runnable method.")
    parser.add_argument("--run-dir", type=Path,
                        help="Optional inference output under benchmark/results. Required for evaluate.")
    parser.add_argument("--execute", action="store_true", help="Execute. The default only prints the command.")
    args = parser.parse_args()
    try:
        lock, config, matrix, methods = load_configuration()
        if args.action == "list":
            for key, method in methods.items():
                print(f"{key:14} {method['source_snapshot'] or 'evaluation only'}")
            return 0
        if args.method == "all":
            if args.action != "infer":
                parser.error("--method all is supported with infer; evaluate one method directory at a time")
            return infer_all(parser, args, methods)
        method = methods.get(args.method)
        if method is None:
            parser.error(f"Unknown method: {args.method}. Run list to see the six configurations.")
        if method["evaluation_only"]:
            print("Extracted is scored through original period metrics in a completed run's evaluation.")
            return 0
        folder = run_directory(parser, args)
        print(f"Run directory: {folder}", flush=True)
        dataset, freeze_name, hash_key = DATASETS[args.dataset]
        data = BENCH / "data" / dataset
        freeze = read(data / "freeze" / freeze_name)
        required_status = "FINAL_GOLD_V1_FROZEN" if args.dataset == "final_v1" else "FINAL_GOLD_V2_FROZEN"
        if freeze["status"] != required_status:
            raise ValueError("The selected dataset is not frozen")
        hashes = freeze[hash_key]
        chunks = data / "chunks"
        if args.dataset == "final_v1":
            chunk_manifest = chunks / "manifest.json"
            verify(chunk_manifest, freeze["reference_sha256"][chunk_manifest.relative_to(ROOT).as_posix()])
            pdf_hashes = read(chunk_manifest)["pdf_sha256"]
            if any(pdf_hashes[name] != entry["sha256"] for name, entry in freeze["pdf_sha256"].items()):
                raise ValueError("PDF checksums differ between the frozen Final v1 references")
        else:
            pdf_hashes = {Path(path).name: value for path, value in hashes.items() if "/pdf/" in path}
        snapshot, snapshot_hash = snapshot_for(lock, matrix, method)
        provenance = {
            "dataset": args.dataset, "method": args.method, "snapshot_sha256": snapshot_hash,
            "chunks_sha256": hashes[(chunks / "chunks_clean.jsonl").relative_to(ROOT).as_posix()],
        }
        python = [sys.executable, "-B", "-X", "utf8"]

        if args.action == "evaluate":
            gold = ROOT / freeze["gold"]["path"]
            evaluator = ROOT / config["evaluator"]
            if gold.name != "value_period_gold.jsonl":
                raise ValueError("Frozen Gold must be named value_period_gold.jsonl for the evaluator")
            argv = [*python, str(evaluator), "--benchmark-root", str(gold.parent),
                    "--chunking-root", str(chunks), "--independent-pdf-root", str(data / "pdf"),
                    "--run-dir", str(folder)]
            print(subprocess.list2cmdline(argv), flush=True)
            if not args.execute:
                return 0
            verify_inputs(data, hashes, pdf_hashes)
            verify(gold, freeze["gold"]["sha256"])
            verify(evaluator, lock["locked_references_sha256"][config["evaluator"]])
            verify_completed_run(folder, provenance, method)
            if any((folder / name).exists() for name in
                   ("evaluation", "gold_evaluation_records.jsonl", "gold_evaluation_summary.json")):
                raise ValueError("This run already has evaluation output")
            return subprocess.run(argv, cwd=ROOT, check=False).returncode

        flags = ["--deferred-root", str(data / "pdf"), "--chunking-root", str(chunks),
                 "--output-dir", str(folder), "--e2-change-level", method["e2_change_level"],
                 "--c8-contract", method["c8_contract"]]
        if method["semantic_publication_gate"]:
            flags.append("--semantic-publication-gate")
        entry = matrix["common_inference_entry"]
        print(f"Snapshot: {snapshot}", flush=True)
        print(subprocess.list2cmdline([*python, f"<extracted-snapshot>/{entry}", *flags]), flush=True)
        if not args.execute:
            return 0
        verify_inputs(data, hashes, pdf_hashes)
        folder.mkdir(parents=True, exist_ok=False)
        with tempfile.TemporaryDirectory(prefix="sgstr-final-") as staging:
            with tarfile.open(snapshot) as archive:
                archive.extractall(staging, filter="data")
            run = subprocess.run([*python, str(Path(staging) / entry), *flags], cwd=staging, check=False)
        if run.returncode == 0:
            with (folder / "manual_run.json").open("x", encoding="utf-8") as stream:
                json.dump(provenance, stream, indent=2)
                stream.write("\n")
        return run.returncode
    except (OSError, KeyError, ValueError, tarfile.TarError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
