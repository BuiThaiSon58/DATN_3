"""Run financial PDF processing and research experiments."""

import argparse
from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from uuid import uuid4

from src.settings import ocr_settings, profile, repo_path


def result_directory(experiment: str) -> Path:
    name = f"{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    return repo_path(profile("paths")["research_results"]) / experiment / name


def check(args) -> int:
    from src.sgstr.integration import sha256

    paths = profile("paths")
    ocr = ocr_settings()
    checks = {"Python 3.11+": sys.version_info >= (3, 11)}
    for name in ("yaml", "pymupdf", "pdfplumber", "cv2", "pytesseract"):
        checks[name] = importlib.util.find_spec(name) is not None
    chatbot = args.target == "chatbot"
    if chatbot:
        for name in ("fastapi", "uvicorn", "httpx", "dotenv", "multipart", "pydantic_settings", "pymongo"):
            checks[name] = importlib.util.find_spec(name) is not None
    if chatbot or args.rebuild_chunks:
        checks["Tesseract"] = shutil.which(ocr["tesseract_cmd"]) is not None
        for language in ocr["ocr_languages"]:
            checks[f"OCR {language}"] = (Path(ocr["tessdata_dir"]) / f"{language}.traineddata").is_file()
    output = (os.getenv("SGSTR_APP_STORAGE") or profile("chatbot")["storage"]) if chatbot else paths["research_results"]
    root = repo_path(output)
    parent = next(path for path in (root, *root.parents) if path.is_dir())
    checks[f"Output {root}"] = os.access(parent, os.W_OK)
    if chatbot:
        return print_checks(checks)
    if args.profile in {"rq1", "rq1_rq2"}:
        rq1 = profile("experiments/rq1")
        for name in ("pool", "lock"):
            path = repo_path(rq1[name])
            checks[f"Frozen candidate {name}"] = path.is_file() and sha256(path) == rq1[f"frozen_{name}_sha256"]
        checks["RQ1 annotations"] = repo_path(rq1["candidate_annotations"]).is_file()
        checks["Queries"] = repo_path(paths["queries"]).is_file()
    if args.profile in {"rq2", "rq1_rq2"}:
        rq2 = profile("experiments/rq2")
        gold = repo_path(paths["rq2_gold"])
        for key in ("requirements", "support", "source_eligibility", "manifest"):
            checks[f"RQ2 {key}"] = (gold / rq2[key]).is_file()
        if checks["RQ2 manifest"]:
            manifest = json.loads((gold / rq2["manifest"]).read_text(encoding="utf-8-sig"))
            official = all(manifest.get(key) for key in ("support_mapping_final", "evaluation_ready", "whole_RQ2_gold_final"))
            print(f"RQ2: {'official Gold available' if official else 'diagnostic evaluation'}")
    if args.saved_run:
        checks["Saved run manifest"] = (args.saved_run / "manifest.json").is_file()
    elif args.profile == "rq1_rq2":
        checks["Chunk corpus"] = repo_path(paths["chunks"]).is_file() or args.rebuild_chunks
        checks["PDF source directory"] = repo_path(paths["pdf_dir"]).is_dir()
    return print_checks(checks)


def print_checks(checks: dict[str, bool]) -> int:
    for label, ok in checks.items():
        print(f"[{'OK' if ok else 'MISSING'}] {label}")
    return int(not all(checks.values()))


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="command")
    verify = cmds.add_parser("check", help="Verify dependencies and inputs for a chosen profile")
    verify.add_argument("--target", choices=("research", "chatbot"), default="research")
    verify.add_argument("--profile", choices=("rq1", "rq2", "rq1_rq2"), default="rq1_rq2")
    verify.add_argument("--rebuild-chunks", action="store_true")
    verify.add_argument("--saved-run", type=Path)
    for command in ("parse", "chunk"):
        stage = cmds.add_parser(command, help=f"{command.capitalize()} a financial report")
        stage.add_argument("--input", type=Path, required=True)
        stage.add_argument("--output-dir", type=Path, required=True)
        stage.add_argument("--no-ocr", action="store_true")
        if command == "chunk":
            stage.add_argument("--metadata", type=Path)
    sgstr = cmds.add_parser("sgstr", help="Verify source periods and write corrected chunks")
    sgstr.add_argument("--chunks", type=Path, required=True)
    sgstr.add_argument("--pdf-dir", type=Path, required=True)
    sgstr.add_argument("--output-dir", type=Path, required=True)
    sgstr.add_argument("--jobs", type=int, default=4)
    index = cmds.add_parser("index", help="Build a BM25 index from existing chunks")
    index.add_argument("--chunks", type=Path, required=True)
    index.add_argument("--output-dir", type=Path, required=True)
    retrieve = cmds.add_parser("retrieve", help="Retrieve evidence from a saved index")
    retrieve.add_argument("--index", type=Path, required=True)
    retrieve.add_argument("--query", required=True)
    retrieve.add_argument("--method", choices=("bm25", "hard", "soft"), default="bm25")
    rq1 = cmds.add_parser("rq1", help="Run RQ1 on the frozen candidate pool")
    rq1.add_argument("--output-dir", type=Path)
    rq2 = cmds.add_parser("rq2", help="Evaluate RQ2 on saved rankings")
    rq2.add_argument("--run-dir", type=Path, required=True)
    rq2.add_argument("--output-dir", type=Path)
    rq2.add_argument("--official", action="store_true", help="Verify frozen releases and use official scoring")
    rq2.add_argument("--current-gold", action="store_true", help="Rescore with the current research labels")
    cmds.add_parser("rq1-rq2", help="Compare SG-STR off/on on one shared BM25 pool")
    evaluate = cmds.add_parser("evaluate", help="Re-evaluate a saved research run")
    source = evaluate.add_mutually_exclusive_group(required=True)
    source.add_argument("--run-id")
    source.add_argument("--run-dir", type=Path)
    evaluate.add_argument("--experiment", choices=("rq1", "rq2", "rq1_rq2"))
    evaluate.add_argument("--output-dir", type=Path)
    evaluate.add_argument("--official", action="store_true", help="Verify frozen releases and use official scoring")
    evaluate.add_argument("--current-gold", action="store_true", help="Rescore with the current research labels")
    chat = cmds.add_parser("chatbot", help="Start UI DATN and the financial PDF API")
    chat.add_argument("--host")
    chat.add_argument("--port", type=int)
    return p


def dispatch(args) -> int:
    command = args.command or "rq1"
    if command == "check":
        return check(args)
    if command in ("parse", "chunk"):
        from src.geometry.chunking.pipeline import pdf_inputs, run_pipeline
        from src.geometry.parsing.artifacts import chunk_parsed, parse_to_directory
        from src.schemas.models import PipelineConfig

        cfg = PipelineConfig(ocr_enabled=not args.no_ocr, **ocr_settings())
        source, output = args.input.resolve(), args.output_dir.resolve()
        if command == "parse":
            parse_to_directory(source, output, cfg)
        elif source.is_file() and source.suffix.casefold() == ".json":
            chunk_parsed(source, output, cfg, args.metadata)
        else:
            if not pdf_inputs(source)[1]:
                raise ValueError(f"No PDFs found at {source}")
            output.mkdir(parents=True, exist_ok=False)
            run_pipeline(source, output, cfg, args.metadata)
        print(output)
    elif command == "sgstr":
        from src.sgstr.integration import apply_sgstr, load_inference, run_sgstr, sha256
        from src.utils.io import read_jsonl, write_jsonl

        chunks, output = args.chunks.resolve(), args.output_dir.resolve()
        pdf_root = args.pdf_dir.resolve()
        parsed_link = chunks.parent / "chunk_manifest.json"
        source_cache = None
        if parsed_link.is_file():
            info = json.loads(parsed_link.read_text(encoding="utf-8"))
            parsed = Path(info["parse_manifest"])
            if parsed.is_file() and sha256(parsed) == info["parse_manifest_sha256"]:
                documents = json.loads(parsed.read_text(encoding="utf-8"))["documents"]
                if all((pdf_root / name).resolve().is_relative_to(pdf_root) and (pdf_root / name).is_file()
                       and sha256(pdf_root / name) == record["pdf_sha256"] for name, record in documents.items()):
                    source_cache = parsed.parent / "ocr_cache"
        run_sgstr(chunks.parent, pdf_root, output, jobs=args.jobs, chunk_file=chunks, cache_root=source_cache)
        decisions, evidence = load_inference(output, sha256(chunks))
        corrected, audit = apply_sgstr(read_jsonl(chunks), decisions, evidence)
        write_jsonl(output / "chunks_sgstr_on.jsonl", corrected)
        write_jsonl(output / "sgstr_overlay_audit.jsonl", audit)
        print(output)
    elif command in ("index", "retrieve"):
        from src.retrieval.search import load_index, save_index, search

        if command == "index":
            print(save_index(args.chunks, args.output_dir.resolve()))
        else:
            index_file = args.index / "index.json" if args.index.is_dir() else args.index
            print(json.dumps(search(load_index(index_file), args.query, args.method), ensure_ascii=False, indent=2))
    elif command == "rq1":
        from experiments.rq1.run import run_frozen

        run_frozen((getattr(args, "output_dir", None) or result_directory("rq1")).resolve())
    elif command in ("rq2", "evaluate"):
        from experiments.rq2.run import run

        source = args.run_dir
        if source is None:
            if Path(args.run_id).name != args.run_id or args.run_id in (".", ".."):
                raise ValueError("Use --run-dir for a filesystem path")
            groups = (args.experiment,) if args.experiment else ("rq1", "rq2", "rq1_rq2")
            parent = repo_path(profile("paths")["research_results"])
            matches = [parent / group / args.run_id for group in groups if (parent / group / args.run_id).is_dir()]
            if len(matches) != 1:
                raise ValueError("Select an existing, unique run using --experiment or --run-dir")
            source = matches[0]
        source = source.resolve()
        manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8-sig"))
        if command == "evaluate" and manifest.get("experiment") == "rq1":
            from experiments.rq1.run import replay

            replay(source, (args.output_dir or result_directory("rq1")).resolve(), current_gold=args.current_gold)
        else:
            if manifest.get("experiment") == "rq2" and manifest.get("source_run"):
                source = Path(manifest["source_run"])
            run(source, (args.output_dir or result_directory("rq2")).resolve(),
                include_rq1=command == "evaluate", current_gold=args.current_gold, official=args.official)
    elif command == "chatbot":
        from apps.chatbot.backend.run import serve

        serve(args.host, args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = parser()
    try:
        if args[:1] in (["rq1-rq2"], ["--sgstr-ablation"]):
            from experiments.rq1_rq2.run import main as paired

            paired(args[1:])
            return 0
        return dispatch(root.parse_args(args))
    except (OSError, RuntimeError, ValueError) as exc:
        root.error(str(exc))
    except KeyboardInterrupt:
        return 130
