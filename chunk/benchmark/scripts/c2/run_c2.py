#!/usr/bin/env python3
"""Run the leakage-controlled FINSTRUCT-inspired Qwen3-4B C2 baseline."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


C2_DIR = Path(__file__).resolve().parent
BENCHMARK_DIR = C2_DIR.parents[1]
PROJECT_ROOT = C2_DIR.parents[3]
if str(C2_DIR) not in sys.path:
    sys.path.insert(0, str(C2_DIR))

from c2_core import (  # noqa: E402
    STAGE1_RESPONSE_SCHEMA,
    aggregate_record_output,
    append_jsonl,
    config_fingerprint,
    failed_record_output,
    normalize_stage1_response,
    normalize_stage2_response,
    read_json,
    read_jsonl,
    render_stage1_prompt,
    render_stage2_prompt,
    sha256_file,
    sha256_text,
    stage2_response_schema_for,
    validate_final_output,
    vote_stage2_samples,
    write_json,
    write_jsonl,
)
from ollama_client import OllamaClient, OllamaError  # noqa: E402


def git_head() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=PROJECT_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def split_of(record: dict[str, Any]) -> str:
    status = str(record.get("benchmark_status", ""))
    if status.startswith("DEVELOPMENT"):
        return "dev"
    if status.startswith("HELD_OUT_TEST"):
        return "test"
    raise ValueError(f"{record.get('record_id')}: unknown benchmark_status={status!r}")


def select_stage1_records(
    records: list[dict[str, Any]], split: str, record_ids: set[str], limit: int | None
) -> list[dict[str, Any]]:
    selected = [
        record
        for record in records
        if (split == "all" or split_of(record) == split)
        and (not record_ids or record["record_id"] in record_ids)
    ]
    selected.sort(key=lambda item: item["record_id"])
    if record_ids:
        found = {record["record_id"] for record in selected}
        missing = sorted(record_ids - found)
        if missing:
            raise ValueError(f"record IDs absent from selected split: {missing}")
    if limit is not None:
        selected = selected[:limit]
    return selected


def join_stage2_records(
    stage1_records: list[dict[str, Any]], stage2_records: list[dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    wanted = {record["record_id"] for record in stage1_records}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen: set[tuple[str, int]] = set()
    for record in stage2_records:
        record_id = record["record_id"]
        if record_id not in wanted:
            continue
        key = (record_id, record["target_value_index"])
        if key in seen:
            raise ValueError(f"duplicate Stage 2 key: {key}")
        seen.add(key)
        grouped[record_id].append(record)
    for stage1 in stage1_records:
        record_id = stage1["record_id"]
        expected = {
            value["value_index"]
            for value in stage1["candidate_anchor"]["ordered_values"]
        }
        actual = {record["target_value_index"] for record in grouped[record_id]}
        if expected != actual:
            raise ValueError(
                f"{record_id}: Stage 2 coverage mismatch: expected={expected}, actual={actual}"
            )
        grouped[record_id].sort(key=lambda item: item["target_value_index"])
    return grouped


def ollama_options(stage_config: dict[str, Any], seed: int) -> dict[str, Any]:
    return {
        "temperature": stage_config["temperature"],
        "top_p": stage_config["top_p"],
        "top_k": stage_config["top_k"],
        "repeat_penalty": stage_config["repeat_penalty"],
        "num_predict": stage_config["num_predict"],
        "num_ctx": stage_config["num_ctx"],
        "seed": seed,
    }


def generation_audit_entry(
    raw_response: dict[str, Any],
    *,
    stage: str,
    record_id: str,
    target_value_index: int | None = None,
    sample_index: int | None = None,
) -> dict[str, Any]:
    metrics = raw_response.get("ollama_metrics", {})
    return {
        "stage": stage,
        "record_id": record_id,
        "target_value_index": target_value_index,
        "sample_index": sample_index,
        "prompt_eval_count": metrics.get("prompt_eval_count"),
        "eval_count": metrics.get("eval_count"),
        "done": metrics.get("done"),
        "done_reason": metrics.get("done_reason"),
        "thinking_present": bool(raw_response.get("thinking")),
        "request_parameters": raw_response.get("request_parameters"),
    }


def summarize_generation_audit(entries: list[dict[str, Any]]) -> dict[str, Any]:
    prompt_counts = [item["prompt_eval_count"] for item in entries if isinstance(item["prompt_eval_count"], int)]
    eval_counts = [item["eval_count"] for item in entries if isinstance(item["eval_count"], int)]
    done_reasons = Counter(str(item["done_reason"]) for item in entries if item["done_reason"] is not None)
    return {
        "request_count": len(entries),
        "prompt_eval_count": {
            "min": min(prompt_counts) if prompt_counts else None,
            "max": max(prompt_counts) if prompt_counts else None,
            "total": sum(prompt_counts),
        },
        "eval_count": {
            "min": min(eval_counts) if eval_counts else None,
            "max": max(eval_counts) if eval_counts else None,
            "total": sum(eval_counts),
        },
        "done_reason_counts": dict(done_reasons),
        "length_limited_requests": sum(item["done_reason"] == "length" for item in entries),
        "thinking_present_requests": sum(item["thinking_present"] for item in entries),
    }


def create_run_id(fingerprint: str, dry_run: bool) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    mode = "dry" if dry_run else "run"
    return f"{stamp}_{mode}_{fingerprint[:10]}"


def build_manifest(
    *,
    run_id: str,
    args: argparse.Namespace,
    config: dict[str, Any],
    fingerprint: str,
    stage1_input: Path,
    stage2_input: Path,
    stage1_prompt: str,
    stage2_prompt: str,
    selected_records: list[dict[str, Any]],
    selected_stage2_count: int,
) -> dict[str, Any]:
    return {
        "schema_version": "c2_run_manifest_v1",
        "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "DRY_RUN_STARTED" if args.dry_run else "INFERENCE_STARTED",
        "mode": "DRY_RUN" if args.dry_run else "ACTUAL_LOCAL_INFERENCE",
        "split": args.split,
        "record_count": len(selected_records),
        "value_count": selected_stage2_count,
        "model": args.model,
        "config_fingerprint": fingerprint,
        "config": config,
        "git_commit": git_head(),
        "inputs": {
            "stage1_path": stage1_input.relative_to(PROJECT_ROOT).as_posix(),
            "stage1_sha256": sha256_file(stage1_input),
            "stage2_path": stage2_input.relative_to(PROJECT_ROOT).as_posix(),
            "stage2_sha256": sha256_file(stage2_input),
        },
        "prompts": {
            "stage1_sha256": sha256_text(stage1_prompt),
            "stage2_sha256": sha256_text(stage2_prompt),
            "version": config["prompt_version"],
        },
        "source_sha256": {
            "run_c2.py": sha256_file(Path(__file__).resolve()),
            "c2_core.py": sha256_file(C2_DIR / "c2_core.py"),
            "ollama_client.py": sha256_file(C2_DIR / "ollama_client.py"),
        },
        "access_policy": {
            "qwen_stage_inputs_only": True,
            "common_input_opened": False,
            "reference_labels_opened": False,
            "initial_parser_provenance_opened": False,
            "sgstr_output_opened": False,
        },
    }


def sampling_metadata(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "stage1": config["stage1"],
        "stage2": config["stage2"],
        "vote_policy": "MAJORITY_ON_COLUMN_AND_CANONICAL_PERIOD_V1",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage1-input",
        type=Path,
        default=BENCHMARK_DIR / "inputs" / "qwen_stage1_input.jsonl",
    )
    parser.add_argument(
        "--stage2-input",
        type=Path,
        default=BENCHMARK_DIR / "inputs" / "qwen_stage2_input.jsonl",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=BENCHMARK_DIR / "configs" / "c2_default.json",
    )
    parser.add_argument("--model")
    parser.add_argument("--split", choices=("dev", "test", "all"), default="dev")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--record-id", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-held-out", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.limit is not None and args.limit < 1:
        raise ValueError("--limit must be positive")
    if args.split in {"test", "all"} and not args.allow_held_out:
        raise PermissionError("Held-out execution requires --allow-held-out")

    config = read_json(args.config)
    if len(config["stage2"]["sample_seeds"]) != config["stage2"]["sample_count"]:
        raise ValueError("stage2.sample_seeds count must equal stage2.sample_count")
    args.model = args.model or config["model"]
    stage1_prompt_path = BENCHMARK_DIR / "configs/prompts/c2/stage1.txt"
    stage2_prompt_path = BENCHMARK_DIR / "configs/prompts/c2/stage2.txt"
    stage1_prompt_template = stage1_prompt_path.read_text(encoding="utf-8")
    stage2_prompt_template = stage2_prompt_path.read_text(encoding="utf-8")
    fingerprint = config_fingerprint(config, stage1_prompt_template, stage2_prompt_template)
    run_id = create_run_id(fingerprint, args.dry_run)
    output_dir = (args.output_dir or BENCHMARK_DIR / "logs" / "c2" / run_id).resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    stage1_input = args.stage1_input.resolve()
    stage2_input = args.stage2_input.resolve()
    stage1_records_all = read_jsonl(stage1_input)
    stage2_records_all = read_jsonl(stage2_input)
    stage1_records = select_stage1_records(
        stage1_records_all, args.split, set(args.record_id), args.limit
    )
    if not stage1_records:
        raise ValueError("No records selected")
    stage2_by_id = join_stage2_records(stage1_records, stage2_records_all)
    selected_stage2_count = sum(len(values) for values in stage2_by_id.values())

    manifest = build_manifest(
        run_id=run_id,
        args=args,
        config=config,
        fingerprint=fingerprint,
        stage1_input=stage1_input,
        stage2_input=stage2_input,
        stage1_prompt=stage1_prompt_template,
        stage2_prompt=stage2_prompt_template,
        selected_records=stage1_records,
        selected_stage2_count=selected_stage2_count,
    )
    manifest_path = output_dir / "run_manifest.json"
    write_json(manifest_path, manifest)

    prompt_stats = []
    for stage1_record in stage1_records:
        stage1_prompt = render_stage1_prompt(stage1_prompt_template, stage1_record)
        stage2_lengths = []
        placeholder_stage1 = {
            "status": "ABSTAIN",
            "statement_type": "UNKNOWN",
            "evidence_token_ids": [],
            "reason_code": "DRY_RUN_PLACEHOLDER",
        }
        for stage2_record in stage2_by_id[stage1_record["record_id"]]:
            stage2_lengths.append(
                len(render_stage2_prompt(stage2_prompt_template, stage2_record, placeholder_stage1))
            )
        prompt_stats.append({
            "record_id": stage1_record["record_id"],
            "stage1_characters": len(stage1_prompt),
            "stage2_character_counts": stage2_lengths,
        })

    if args.dry_run:
        write_jsonl(output_dir / "prompt_stats.jsonl", prompt_stats)
        manifest.update({
            "status": "DRY_RUN_COMPLETE",
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "prompt_statistics": {
                "stage1_max_characters": max(item["stage1_characters"] for item in prompt_stats),
                "stage2_max_characters": max(
                    length
                    for item in prompt_stats
                    for length in item["stage2_character_counts"]
                ),
            },
            "ollama_called": False,
        })
        write_json(manifest_path, manifest)
        print(
            f"DRY RUN PASSED: records={len(stage1_records)}; "
            f"values={selected_stage2_count}; output={output_dir}"
        )
        return 0

    client = OllamaClient(
        config["ollama_base_url"],
        timeout_seconds=config["request_timeout_seconds"],
        max_transport_retries=config["max_transport_retries"],
    )
    ollama_version = client.version()
    model_info = client.require_model(args.model)
    model_show = client.show_model(args.model)
    manifest["runtime"] = {
        "ollama_version": ollama_version,
        "model_info": model_info,
        "model_capabilities": model_show.get("capabilities"),
        "thinking_configuration": model_show.get("thinking"),
    }
    write_json(manifest_path, manifest)

    stage1_log = output_dir / "stage1_results.jsonl"
    raw_stage2_log = output_dir / "raw_stage2_generations.jsonl"
    error_log = output_dir / "errors.jsonl"
    output_path = output_dir / "normalized_output.jsonl"
    outputs: list[dict[str, Any]] = []
    generation_audit: list[dict[str, Any]] = []
    run_started = time.perf_counter()
    decision_counts: Counter[str] = Counter()

    for stage1_record in stage1_records:
        record_started = time.perf_counter()
        record_id = stage1_record["record_id"]
        stage1_prompt = render_stage1_prompt(stage1_prompt_template, stage1_record)
        try:
            stage1_raw = client.chat_json(
                model=args.model,
                prompt=stage1_prompt,
                response_schema=STAGE1_RESPONSE_SCHEMA,
                options=ollama_options(config["stage1"], config["stage1"]["seed"]),
                think=config["stage1"]["think"],
                keep_alive=config["keep_alive"],
            )
            stage1_result = normalize_stage1_response(stage1_raw["content"], stage1_record)
            generation_audit.append(generation_audit_entry(
                stage1_raw, stage="stage1", record_id=record_id
            ))
            append_jsonl(stage1_log, {
                "record_id": record_id,
                "raw_response": stage1_raw,
                "normalized_result": stage1_result,
            })
        except OllamaError as exc:
            stage1_result = {
                "status": "FAILED",
                "reason_code": "MODEL_API_FAILURE",
                "errors": [str(exc)],
            }
            append_jsonl(error_log, {
                "record_id": record_id,
                "stage": "stage1",
                "error_type": "MODEL_API_FAILURE",
                "message": str(exc),
            })

        base_generation = {
            "run_id": run_id,
            "model_tag": args.model,
            "model_digest": model_info.get("digest"),
            "model_runtime": "Ollama",
            "ollama_version": ollama_version,
            "prompt_version": config["prompt_version"],
            "prompt_fingerprint": fingerprint,
        }
        sampling = sampling_metadata(config)

        if stage1_result["status"] == "FAILED":
            output = failed_record_output(
                stage1_record,
                stage1_result,
                {**base_generation, "record_runtime_seconds": time.perf_counter() - record_started},
                sampling,
            )
        else:
            value_runs = []
            for stage2_record in stage2_by_id[record_id]:
                target_index = stage2_record["target_value_index"]
                prompt = render_stage2_prompt(stage2_prompt_template, stage2_record, stage1_result)
                samples = []
                for sample_index, seed in enumerate(config["stage2"]["sample_seeds"]):
                    try:
                        raw = client.chat_json(
                            model=args.model,
                            prompt=prompt,
                            response_schema=stage2_response_schema_for(stage2_record),
                            options=ollama_options(config["stage2"], seed),
                            think=config["stage2"]["think"],
                            keep_alive=config["keep_alive"],
                        )
                        normalized = normalize_stage2_response(
                            raw["content"], stage2_record, sample_index
                        )
                        generation_audit.append(generation_audit_entry(
                            raw,
                            stage="stage2",
                            record_id=record_id,
                            target_value_index=target_index,
                            sample_index=sample_index,
                        ))
                        append_jsonl(raw_stage2_log, {
                            "record_id": record_id,
                            "target_value_index": target_index,
                            "sample_index": sample_index,
                            "seed": seed,
                            "raw_response": raw,
                            "normalized_sample": {
                                key: value
                                for key, value in normalized.items()
                                if key != "raw_response"
                            },
                        })
                    except OllamaError as exc:
                        normalized = {
                            "sample_index": sample_index,
                            "raw_response": "",
                            "valid": False,
                            "decision": "INVALID",
                            "reason_code": "MODEL_API_FAILURE",
                            "invalid_kind": "TECHNICAL",
                            "errors": [str(exc)],
                        }
                        append_jsonl(error_log, {
                            "record_id": record_id,
                            "target_value_index": target_index,
                            "sample_index": sample_index,
                            "stage": "stage2",
                            "error_type": "MODEL_API_FAILURE",
                            "message": str(exc),
                        })
                    samples.append(normalized)
                vote = vote_stage2_samples(samples)
                value_runs.append({
                    "target_value_index": target_index,
                    "input_record": stage2_record,
                    "samples": samples,
                    "vote": vote,
                })
            output = aggregate_record_output(
                stage1_record,
                stage1_result,
                value_runs,
                {**base_generation, "record_runtime_seconds": time.perf_counter() - record_started},
                sampling,
            )

        schema_errors = validate_final_output(
            output, BENCHMARK_DIR / "schemas" / "temporal_recovery_output.schema.json"
        )
        if schema_errors:
            append_jsonl(error_log, {
                "record_id": record_id,
                "stage": "output",
                "error_type": "FINAL_SCHEMA_ERROR",
                "errors": schema_errors,
            })
            raise ValueError(f"{record_id}: final output violates schema: {schema_errors}")
        outputs.append(output)
        decision_counts[output["source_reconstruction"]["status"]] += 1

    write_jsonl(output_path, outputs)
    write_jsonl(output_dir / "generation_audit.jsonl", generation_audit)
    manifest["runtime"]["running_models_after_inference"] = client.running_models()
    manifest.update({
        "status": "INFERENCE_COMPLETE",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": time.perf_counter() - run_started,
        "generation_summary": summarize_generation_audit(generation_audit),
        "output": {
            "path": output_path.relative_to(PROJECT_ROOT).as_posix(),
            "sha256": sha256_file(output_path),
            "records": len(outputs),
            "decision_counts": dict(decision_counts),
        },
        "marker": "INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS",
    })
    write_json(manifest_path, manifest)
    print(
        f"C2 inference complete: records={len(outputs)}; "
        f"decisions={dict(decision_counts)}; output={output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
