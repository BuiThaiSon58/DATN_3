"""Exchange parsed pages between the parse and chunk commands."""

from dataclasses import asdict
import json
from pathlib import Path

from src.geometry.chunking.pipeline import _document_identifiers, pdf_inputs, run_pipeline
from src.geometry.parsing.pdf_parser import parse_pdf_with_processing
from src.geometry.schemas.models import OCRWord, PageData, PageProcessingRecord, ParsedTable, ProcessingError
from src.sgstr.integration import sha256, write_json


def parse_to_directory(source: Path, output: Path, config) -> None:
    root, pdfs = pdf_inputs(source)
    if not pdfs:
        raise ValueError(f"No PDFs found at {source}")
    output.mkdir(parents=True, exist_ok=False)
    entries = {}
    for path, document_id in _document_identifiers(pdfs, root).items():
        name = path.relative_to(root).as_posix()
        pages, errors, processing = parse_pdf_with_processing(
            path, document_id, source_file=name, config=config, ocr_cache_dir=output / "ocr_cache",
        )
        artifact = output / f"{document_id}.json"
        write_json(artifact, {"pages": [asdict(page) for page in pages],
                              "errors": [e.to_dict() for e in errors],
                              "processing": [row.to_dict() for row in processing]})
        entries[name] = {"pdf_sha256": sha256(path), "file": artifact.name, "sha256": sha256(artifact)}
    write_json(output / "parse_manifest.json", {"source": str(source), "documents": entries})


def chunk_parsed(manifest_file: Path, output: Path, config, metadata: Path | None) -> None:
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    source = Path(manifest["source"])
    root, current = pdf_inputs(source)
    entries = manifest["documents"]
    if {path.relative_to(root).as_posix() for path in current} != set(entries):
        raise ValueError("PDF population changed since parsing")

    def load_pages(path, document_id, *, source_file, **_):
        entry = entries[source_file]
        artifact = manifest_file.parent / entry["file"]
        if sha256(path) != entry["pdf_sha256"] or sha256(artifact) != entry["sha256"]:
            raise ValueError(f"Parsed input changed for {source_file}")
        item = json.loads(artifact.read_text(encoding="utf-8"))
        pages = []
        for page in item["pages"]:
            if page["document_id"] != document_id:
                raise ValueError(f"Parsed document ID mismatch for {source_file}")
            page["source_words"] = tuple(OCRWord(**word) for word in page["source_words"])
            page["tables"] = tuple(ParsedTable(**table) for table in page["tables"])
            pages.append(PageData(**page))
        errors = [ProcessingError(**error) for error in item["errors"]]
        processing = [PageProcessingRecord(**row) for row in item["processing"]]
        return pages, errors, processing

    output.mkdir(parents=True, exist_ok=False)
    run_pipeline(source, output, config, metadata, page_loader=load_pages)
    write_json(output / "chunk_manifest.json", {"parse_manifest": str(manifest_file),
                                               "parse_manifest_sha256": sha256(manifest_file)})
