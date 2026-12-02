"""Build the PDF-verified page audit for relative temporal headers.

This utility does not create table rows and does not alter benchmark chunks.
It records the manual visual verification of the 71 pages selected by the
relative-header audit.  The output deliberately remains page-level; no
value_index representation is introduced.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT_DIR = ROOT / "audit_temporal_headers"
MANIFEST = AUDIT_DIR / "contact_sheets" / "contact_sheet_manifest.json"
PAGE_AUDIT = AUDIT_DIR / "relative_header_page_audit.jsonl"
OUTPUT = AUDIT_DIR / "page_table_verification.jsonl"
REPORT = AUDIT_DIR / "PAGE_TABLE_VERIFICATION_REPORT.md"


# These three pages contain temporal-looking phrases in narrative notes, not
# column headers.  All other pages in the 71-page contact-sheet manifest were
# visually verified as containing at least one genuine financial table.
NARRATIVE_FALSE_POSITIVES = {
    ("AAM_Baocaotaichinh_6T_2026_Soatxet", 14),
    ("AAM_Baocaotaichinh_Q2_2026", 9),
    ("AAM_Baocaotaichinh_Q4_2025", 9),
}

ROTATED_TABLE_PAGES = {
    ("AAT_Baocaotaichinh_Q2_2025_Hopnhat", 30),
}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    audit_rows = load_jsonl(PAGE_AUDIT)

    audit_by_page: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for row in audit_rows:
        audit_by_page[(row["document_id"], int(row["page"]))].append(row)

    output_rows: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for item in manifest:
        key = (item["document_id"], int(item["page"]))
        if key in seen:
            continue
        seen.add(key)
        candidates = audit_by_page.get(key, [])
        native_text_available = any(bool(row.get("pdf_native_text_available")) for row in candidates)
        source_text_mode = "NATIVE_TEXT" if native_text_available else "OCR_REQUIRED"
        is_false_positive = key in NARRATIVE_FALSE_POSITIVES
        has_true_table = not is_false_positive

        if is_false_positive:
            page_classification = "NARRATIVE_FALSE_POSITIVE"
            root_causes = ["TEMPORAL_PHRASE_IN_NARRATIVE_NOT_TABLE_HEADER"]
            recoverable = "NOT_APPLICABLE"
            next_action = "EXCLUDE_FROM_TABLE_REPARSE"
            note = (
                "PDF verification found the relative temporal phrase in narrative notes; "
                "the page does not supply a table header requiring row reconstruction."
            )
        else:
            page_classification = "TRUE_TABLE"
            root_causes = ["TABLE_ROWS_NOT_EMITTED_ON_PAGE_WITH_RELATIVE_TEMPORAL_HEADER"]
            if not native_text_available:
                root_causes.append("SCANNED_PAGE_REQUIRES_OCR_LAYOUT_RECONSTRUCTION")
            if key in ROTATED_TABLE_PAGES:
                root_causes.append("ROTATED_PAGE_LAYOUT")
            recoverable = "YES_AFTER_TABLE_REPARSE"
            next_action = "TABLE_REPARSE_TO_RQ1C_SCHEMA"
            note = (
                "PDF verification found a genuine financial table with relative temporal "
                "headers. Reparse must emit the existing RQ1c table_row schema before E1/E2."
            )

        output_rows.append(
            {
                "document_id": item["document_id"],
                "source_file": item["source_file"],
                "page": int(item["page"]),
                "pdf_verification_status": "PDF_VERIFIED",
                "page_classification": page_classification,
                "has_true_table": has_true_table,
                "source_text_mode": source_text_mode,
                "observed_candidate_kinds": sorted(
                    {row.get("candidate_kind") for row in candidates if row.get("candidate_kind")}
                ),
                "required_source_scopes": sorted(
                    {row.get("required_source_scope") for row in candidates if row.get("required_source_scope")}
                ),
                "root_causes": root_causes,
                "rq1c_schema_recoverability": recoverable,
                "next_action": next_action,
                "schema_policy": "PRESERVE_EXISTING_RQ1C_TABLE_ROW_FIELDS",
                "value_index_used": False,
                "verification_note": note,
            }
        )

    if len(output_rows) != 71:
        raise RuntimeError(f"Expected 71 unique pages, found {len(output_rows)}")

    OUTPUT.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in output_rows),
        encoding="utf-8",
    )

    class_counts = Counter(row["page_classification"] for row in output_rows)
    doc_counts = Counter(row["document_id"] for row in output_rows)
    doc_true = Counter(row["document_id"] for row in output_rows if row["has_true_table"])
    scope_counts = Counter(
        scope for row in output_rows for scope in row["required_source_scopes"]
    )
    true_table_mode_counts = Counter(
        row["source_text_mode"] for row in output_rows if row["has_true_table"]
    )

    lines = [
        "# PDF verification of 71 pages without structured table rows",
        "",
        "## Scope and method",
        "",
        "- **OBSERVED/PDF_VERIFIED:** all 71 pages in the relative-header contact-sheet manifest were visually inspected.",
        "- This audit does not run chunking, create table rows, modify Gold, or execute SG-STR.",
        "- The intended reconstruction target is the existing RQ1c `table_row` schema. No `value_index` representation is used.",
        "",
        "## Verified result",
        "",
        f"- Pages inspected: **{len(output_rows)}**.",
        f"- Genuine table pages: **{class_counts['TRUE_TABLE']}**.",
        f"- Narrative false positives: **{class_counts['NARRATIVE_FALSE_POSITIVE']}**.",
        f"- Unclear pages: **{class_counts.get('UNCLEAR', 0)}**.",
        f"- Genuine table pages requiring OCR: **{true_table_mode_counts['OCR_REQUIRED']}**.",
        f"- Genuine table pages with native text available: **{true_table_mode_counts['NATIVE_TEXT']}**.",
        "",
        "The 68 genuine pages are not failures of temporal ontology alone. They are upstream representation failures: no structured `table_row` was emitted, so E1/E2 and the SG-STR decision rules have no RQ1c-compatible candidate to process.",
        "",
        "## Counts by document",
        "",
        "| Document | Audited pages | Genuine table pages | False positives |",
        "|---|---:|---:|---:|",
    ]
    for document_id in sorted(doc_counts):
        total = doc_counts[document_id]
        true_count = doc_true[document_id]
        lines.append(f"| `{document_id}` | {total} | {true_count} | {total - true_count} |")

    lines.extend(
        [
            "",
            "## Source-context requirements observed in the pre-audit",
            "",
            "These counts describe audit signals attached to the 71 pages; a page may have more than one signal.",
            "",
            "| Required scope | Pages/signals represented |",
            "|---|---:|",
        ]
    )
    for scope, count in sorted(scope_counts.items()):
        lines.append(f"| `{scope}` | {count} |")

    lines.extend(
        [
            "",
            "## Verified false positives",
            "",
            "| Document | PDF page | Finding |",
            "|---|---:|---|",
        ]
    )
    for row in output_rows:
        if row["page_classification"] == "NARRATIVE_FALSE_POSITIVE":
            lines.append(
                f"| `{row['document_id']}` | {row['page']} | Relative-period wording occurs in narrative notes, not a table header. |"
            )

    lines.extend(
        [
            "",
            "## Consequence for the pipeline",
            "",
            "1. Exclude the 3 narrative false positives from table reparse.",
            "2. Reparse only the 68 PDF-verified table pages and emit records using the unchanged RQ1c fields (`chunk_id`, `source_file`, `source_location`, `context.table_title`, `context.row_label`, `context.values`, `context.column_headers`, `context.evidence_periods`, `statement_type`, plus `header_groups`/`composite_headers` when present).",
            "3. Apply the supplemental relative-header resolver only after valid table geometry/rows exist. The resolver must use source/report context and C7/C8 safeguards; it must not infer from query or Gold.",
            "4. Run schema/integrity checks, then E1, E2, C7/C8, and SG-STR on the reconstructed RQ1c-compatible candidates.",
            "",
            "## Status labels",
            "",
            "- **PDF_VERIFIED:** visual evidence on the source page supports the classification.",
            "- **INFERRED:** the recommended pipeline action follows from the verified absence of structured rows.",
            "- **UNKNOWN:** exact row yield and SG-STR accuracy after reparse remain unknown until implementation and evaluation.",
        ]
    )
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
