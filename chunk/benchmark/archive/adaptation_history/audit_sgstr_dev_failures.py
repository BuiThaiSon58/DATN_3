import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _input_paths import result_input_path


ROOT = Path(__file__).resolve().parent
DEV = ROOT.parents[1] / "results/adaptation/dev"
INPUTS = ROOT.parents[1] / "data/adaptation/splits/dev"
RUN = DEV / "sgstr_semantic"
OUT_CSV = RUN / "failure_audit.csv"
OUT_JSON = RUN / "failure_audit_summary.json"


def load_jsonl(path):
    path = result_input_path(path)
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or "")).lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def period_type_counts(mappings):
    return Counter((item.get("canonical_period") or {}).get("type") or "NULL" for item in mappings)


def stage_for(reason):
    if reason in {"E1_NOT_SUCCESSFUL", "NO_UNIQUE_ROW_MATCH"}:
        return "E1_LOCALIZATION"
    if reason in {"SOURCE_PERIODS_DIFFER_FROM_EXTRACTED", "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"}:
        return "E2_SEMANTIC_PUBLICATION"
    if reason == "OCR_DATE_TOKEN_INVALID":
        return "E2_SOURCE_NORMALIZATION"
    if reason == "HEADER_CONTEXT_INCOMPLETE":
        return "E2_HEADER_COMPOSITION"
    if reason in {"DURATION_CUE_SCOPE_UNVERIFIED", "RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED", "PARENT_ASSIGNMENT_AMBIGUOUS"}:
        return "E2_SCOPE_VALIDATION"
    if reason in {"RANGE_START_UNVERIFIED", "TABLE_AS_OF_DATE_MISSING"}:
        return "E2_PERIOD_COMPLETION"
    return "E2_OTHER"


def header_class(mappings):
    texts = []
    for item in mappings:
        for key in ("parent_header", "child_header"):
            header = item.get(key) or {}
            texts.append(header.get("raw_text") or "")
    joined = norm(" ".join(texts))
    if re.search(r"so cuoi|so dau|dau ky|cuoi ky", joined):
        return "RELATIVE_BALANCE"
    if re.search(r"nam nay|nam truoc|ky nay|ky truoc|quy", joined):
        return "RELATIVE_COMPARATIVE"
    if re.search(r"tu ngay|den ngay|thang ket thuc|luy ke|giai doan|cho ky", joined):
        return "DURATION_CUE"
    if re.search(r"\b20\d{2}\b", joined) and not re.search(r"\d{1,2}[^0-9]+\d{1,2}[^0-9]+20\d{2}", joined):
        return "BARE_YEAR_OR_YEAR_HEADER"
    if re.search(r"\d{1,2}[^0-9]+\d{1,2}[^0-9]+20\d{2}", joined):
        return "EXPLICIT_DATE"
    return "OTHER_OR_EMPTY"


def main():
    evaluations = {row["chunk_id"]: row for row in load_jsonl(RUN / "gold_evaluation_records.jsonl")}
    evidence = {row["chunk_id"]: row for row in load_jsonl(RUN / "source_evidence.jsonl")}
    gold = {
        row["chunk_id"]: row
        for row in load_jsonl(INPUTS / "value_period_gold.jsonl")
        if row.get("annotation_status") == "HUMAN_APPROVED"
    }
    chunks = {row["chunk_id"]: row for row in load_jsonl(INPUTS / "chunks_clean.jsonl") if row.get("chunk_type") == "table_row"}

    audited = []
    for chunk_id, ev in evaluations.items():
        if ev.get("final_chunk_exact"):
            continue
        src = evidence.get(chunk_id, {})
        e1 = src.get("e1") or {}
        e2 = src.get("e2") or {}
        g = gold.get(chunk_id, {})
        mappings = g.get("gold_value_period_mappings") or []
        chunk = chunks.get(chunk_id, {})
        context = chunk.get("context") or {}
        audit = e2.get("temporal_resolution_audit") or {}
        paths = audit.get("scoped_header_paths") or []
        trace = audit.get("row_semantic_trace") or {}
        reason = ev.get("reason") or e2.get("failure_reason") or e1.get("failure_reason") or "UNKNOWN"

        parent_count = sum(bool((item.get("parent_header") or {}).get("raw_text")) for item in mappings)
        child_count = sum(bool((item.get("child_header") or {}).get("raw_text")) for item in mappings)
        token_trace_count = sum(
            bool((item.get("parent_header") or {}).get("evidence_token_ids"))
            or bool((item.get("child_header") or {}).get("evidence_token_ids"))
            for item in mappings
        )
        bbox_trace_count = sum(
            bool((item.get("parent_header") or {}).get("bbox"))
            or bool((item.get("child_header") or {}).get("bbox"))
            for item in mappings
        )
        types = period_type_counts(mappings)

        if reason == "E1_NOT_SUCCESSFUL":
            recoverability = "UPSTREAM_LOCALIZATION_BLOCKED"
        elif token_trace_count == len(mappings) and bbox_trace_count == len(mappings):
            recoverability = "SOURCE_EVIDENCE_ANNOTATED_METHOD_MISSED"
        elif token_trace_count or bbox_trace_count:
            recoverability = "PARTIAL_SOURCE_TRACE_REQUIRES_REVIEW"
        else:
            recoverability = "SOURCE_TRACE_NOT_AVAILABLE"

        scoped_verified = sum(path.get("relationship_status") == "VERIFIED" for path in paths)
        local_duration = trace.get("local_duration_cues") or []
        local_snapshot = trace.get("local_snapshot_cues") or []
        raw_headers = []
        for item in mappings:
            raw_headers.append({
                "value_index": item.get("value_index"),
                "parent": (item.get("parent_header") or {}).get("raw_text"),
                "child": (item.get("child_header") or {}).get("raw_text"),
            })

        audited.append({
            "chunk_id": chunk_id,
            "source_file": ev.get("source_file") or g.get("source_file") or chunk.get("source_file"),
            "source_page": ev.get("source_page") or g.get("source_page") or chunk.get("page"),
            "row_label": context.get("row_label"),
            "decision": ev.get("decision"),
            "original_correct": bool(ev.get("original_chunk_exact")),
            "failure_reason": reason,
            "pipeline_stage": stage_for(reason),
            "e1_status": e1.get("status"),
            "e1_failure_reason": e1.get("failure_reason"),
            "e2_status": e2.get("status"),
            "header_class": header_class(mappings),
            "gold_mapping_count": len(mappings),
            "gold_point_count": types.get("POINT_IN_TIME", 0),
            "gold_range_count": types.get("RANGE", 0),
            "gold_parent_header_count": parent_count,
            "gold_child_header_count": child_count,
            "gold_token_trace_count": token_trace_count,
            "gold_bbox_trace_count": bbox_trace_count,
            "e2_scoped_path_count": len(paths),
            "e2_verified_scoped_path_count": scoped_verified,
            "e2_local_duration_cue_count": len(local_duration),
            "e2_local_snapshot_cue_count": len(local_snapshot),
            "recoverability_class": recoverability,
            "gold_headers": json.dumps(raw_headers, ensure_ascii=False),
            "gold_period_keys": json.dumps(ev.get("gold_period_keys"), ensure_ascii=False),
            "original_period_keys": json.dumps(ev.get("original_period_keys"), ensure_ascii=False),
            "final_period_keys": json.dumps(ev.get("final_period_keys"), ensure_ascii=False),
        })

    fields = list(audited[0])
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(audited)

    def count_by(field, rows=audited):
        return dict(sorted(Counter(row[field] for row in rows).items(), key=lambda item: (-item[1], str(item[0]))))

    mismatch_rows = [row for row in audited if not row["original_correct"]]
    originally_correct_rows = [row for row in audited if row["original_correct"]]
    by_reason_detail = {}
    for reason in sorted({row["failure_reason"] for row in audited}):
        subset = [row for row in audited if row["failure_reason"] == reason]
        by_reason_detail[reason] = {
            "total": len(subset),
            "initial_mismatch": sum(not row["original_correct"] for row in subset),
            "originally_correct": sum(row["original_correct"] for row in subset),
            "source_evidence_annotated_method_missed": sum(row["recoverability_class"] == "SOURCE_EVIDENCE_ANNOTATED_METHOD_MISSED" for row in subset),
            "gold_point_mappings": sum(row["gold_point_count"] for row in subset),
            "gold_range_mappings": sum(row["gold_range_count"] for row in subset),
            "e2_verified_scoped_paths": sum(row["e2_verified_scoped_path_count"] for row in subset),
        }

    doc_reason = Counter((row["source_file"], row["failure_reason"]) for row in mismatch_rows)
    summary = {
        "population": "ADAPTATION_DEVELOPMENT",
        "final_mismatch_records": len(audited),
        "initial_mismatch_still_wrong": len(mismatch_rows),
        "originally_correct_but_abstained": len(originally_correct_rows),
        "by_stage": count_by("pipeline_stage"),
        "by_reason": count_by("failure_reason"),
        "by_reason_detail": by_reason_detail,
        "by_header_class_initial_mismatch": count_by("header_class", mismatch_rows),
        "by_recoverability_initial_mismatch": count_by("recoverability_class", mismatch_rows),
        "top_document_reason_initial_mismatch": [
            {"source_file": source_file, "reason": reason, "count": count}
            for (source_file, reason), count in doc_reason.most_common(30)
        ],
        "integrity": {
            "evaluation_records": len(evaluations),
            "gold_records": len(gold),
            "source_evidence_records": len(evidence),
            "audited_csv_records": len(audited),
            "all_audited_records_have_gold": all(row["chunk_id"] in gold for row in audited),
        },
    }
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
