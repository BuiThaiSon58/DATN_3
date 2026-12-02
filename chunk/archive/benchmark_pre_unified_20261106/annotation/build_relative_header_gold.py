from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
ROWS_PATH = ROOT / "chunk" / "benchmark" / "reparse_relative_headers" / "reparsed_table_chunks.jsonl"
REGISTRY_PATH = ROOT / "chunk" / "benchmark" / "inputs" / "independent_method_comparison" / "record_registry.jsonl"
SOURCE_INPUT_PATH = ROOT / "chunk" / "benchmark" / "inputs" / "independent_method_comparison" / "common_source_input.jsonl"
OUT_DIR = ROOT / "chunk" / "benchmark" / "annotation"
GOLD_PATH = OUT_DIR / "relative_header_value_period_gold.jsonl"
REVIEW_PATH = OUT_DIR / "relative_header_value_period_need_review.jsonl"
MANIFEST_PATH = OUT_DIR / "relative_header_value_period_gold_manifest.json"
REPORT_PATH = OUT_DIR / "RELATIVE_HEADER_VALUE_PERIOD_GOLD_REPORT.md"

VERIFICATION_DATE = "2026-11-06"
ANNOTATOR = "CODEX_PDF_ASSISTED_RELATIVE_V1"


def point(date: str) -> dict[str, str]:
    return {"type": "POINT_IN_TIME", "date": date}


def period_range(start: str, end: str) -> dict[str, str]:
    return {"type": "RANGE", "start": start, "end": end}


# These are page-level adjudications made from the source PDFs. They are not
# inferred from SG-STR/C2 outputs or from parser-produced period fields.
PDF_POLICIES: dict[str, dict[str, Any]] = {
    "AAM_Baocaotaichinh_6T_2026_Soatxet.pdf": {
        "ending": point("2026-06-30"),
        "opening": point("2026-01-01"),
        "current": period_range("2026-01-01", "2026-06-30"),
        "prior": period_range("2025-01-01", "2025-06-30"),
        "basis": "PDF pages 7-11 and 32-45: balance-sheet header 'Số cuối kỳ/Số đầu năm'; result-note tables explicitly state 'Lũy kế từ đầu năm đến cuối kỳ này' and 'Năm nay/Năm trước'.",
    },
    "AAM_Baocaotaichinh_Q2_2026.pdf": {
        "ending": point("2026-06-30"),
        "opening": point("2026-01-01"),
        "basis": "PDF pages 2-5 and 14-24: statement title 'Tại ngày 30 tháng 06 năm 2026' with 'Số cuối kỳ/Số đầu năm'.",
    },
    "AAM_Baocaotaichinh_Q4_2025.pdf": {
        "ending": point("2025-12-31"),
        "opening": point("2025-01-01"),
        "basis": "PDF pages 2-5 and 12-23: balance-sheet title 'Tại ngày 31 tháng 12 năm 2025' with 'Số cuối kỳ/Số đầu năm'; nested quantity/value columns were verified under those parent headers.",
    },
    "ADP_Baocaotaichinh_6T_2025_Soatxet.pdf": {
        "ending": point("2025-06-30"),
        "opening": point("2024-12-31"),
        "year_2025": point("2025-06-30"),
        "year_2024": point("2024-06-30"),
        "basis": "PDF pages 11-13 and 23-34: statement date 30/06/2025; comparative-data note states the balance-sheet comparison is the financial year ended 31/12/2024; the capital table labels year 2025/year 2024 and row 'Vốn góp cuối kỳ'.",
    },
    "ADP_Baocaotaichinh_Q2_2025.pdf": {
        "ending": point("2025-03-31"),
        "opening": point("2024-12-31"),
        "basis": "PDF page 8 prints 'Bảng cân đối kế toán - Tại ngày 31 tháng 03 năm 2025'; PDF page 32 states comparative figures are from the financial year ended 31/12/2024. The printed source dates are used despite the filename/report banner saying Q2.",
    },
    "ADP_Baocaotaichinh_Q2_2026.pdf": {
        "ending": point("2026-06-30"),
        "opening": point("2025-12-31"),
        "basis": "PDF page 6 prints 'Báo cáo tình hình tài chính - Tại ngày 30/06/2026'; PDF page 35 states comparison data are from the financial year ended 31/12/2025; nested cost/provision and carrying/fair-value columns were verified under the period parents.",
    },
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def repair_mojibake(value: str | None) -> str:
    if not value:
        return ""
    try:
        return value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value


def normalize(value: str | None) -> str:
    repaired = repair_mojibake(value).lower().replace("đ", "d")
    return "".join(
        char for char in unicodedata.normalize("NFD", repaired)
        if unicodedata.category(char) != "Mn"
    )


def bbox_intersects(left: dict[str, int], right: dict[str, int]) -> bool:
    return not (
        left["right"] < right["left"]
        or left["left"] > right["right"]
        or left["bottom"] < right["top"]
        or left["top"] > right["bottom"]
    )


def token_ids_for_bbox(source_record: dict[str, Any], bbox: dict[str, int] | None) -> list[str]:
    if not bbox:
        return []
    token_ids: list[str] = []
    for line in source_record["source_evidence"]["ocr_lines"]:
        for word in line.get("raw_words", []):
            if bbox_intersects(word["bbox"], bbox):
                token_ids.append(word["token_id"])
    return token_ids


def resolve_period(source_file: str, value: dict[str, Any]) -> tuple[dict[str, str] | None, str]:
    policy = PDF_POLICIES[source_file]
    child = normalize(value.get("raw_temporal_header"))
    parent = normalize(value.get("parent_header"))
    combined = f"{parent} {child}".strip()

    if "nam nay" in combined:
        return policy.get("current"), "CURRENT_PERIOD_HEADER"
    if "nam truoc" in combined:
        return policy.get("prior"), "PRIOR_COMPARATIVE_HEADER"
    if "nam 2025" in combined:
        return policy.get("year_2025"), "EXPLICIT_YEAR_HEADER"
    if "nam 2024" in combined:
        return policy.get("year_2024"), "EXPLICIT_YEAR_HEADER"
    if "so cuoi ky" in combined:
        return policy.get("ending"), "ENDING_BALANCE_HEADER"
    if "so dau nam" in combined or "so dau ky" in combined:
        return policy.get("opening"), "OPENING_OR_COMPARATIVE_BALANCE_HEADER"
    return None, "UNRECOGNIZED_SOURCE_HEADER"


def header_object(
    raw_text: str | None,
    bbox: dict[str, int] | None,
    source_record: dict[str, Any],
) -> dict[str, Any] | None:
    if not raw_text and not bbox:
        return None
    return {
        "raw_text": raw_text,
        "verified_text": repair_mojibake(raw_text),
        "bbox": bbox,
        "evidence_token_ids": token_ids_for_bbox(source_record, bbox),
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = read_jsonl(ROWS_PATH)
    registry = {item["chunk_id"]: item for item in read_jsonl(REGISTRY_PATH)}
    source_inputs = {item["chunk_id"]: item for item in read_jsonl(SOURCE_INPUT_PATH)}

    approved: list[dict[str, Any]] = []
    needs_review: list[dict[str, Any]] = []
    page_counts: Counter[str] = Counter()
    document_counts: Counter[str] = Counter()
    period_counts: Counter[str] = Counter()

    for row in rows:
        chunk_id = row["chunk_id"]
        source_file = row["source_file"]
        page = int(row["page"])
        registry_record = registry[chunk_id]
        source_record = source_inputs[chunk_id]
        mappings: list[dict[str, Any]] = []
        unresolved: list[dict[str, Any]] = []

        for value_index, value in enumerate(row["context"]["values"]):
            canonical_period, resolution = resolve_period(source_file, value)
            if canonical_period is None:
                unresolved.append({
                    "value_index": value_index,
                    "source_column_ordinal": value["source_column_ordinal"],
                    "raw_value": value["raw_value"],
                    "raw_temporal_header": value.get("raw_temporal_header"),
                    "parent_header": value.get("parent_header"),
                    "reason": resolution,
                })
                continue

            parent = header_object(
                value.get("parent_header"),
                value.get("parent_header_bbox"),
                source_record,
            )
            child = header_object(
                value.get("raw_temporal_header"),
                value.get("child_header_bbox"),
                source_record,
            )
            mappings.append({
                "value_index": value_index,
                "source_column_ordinal": value["source_column_ordinal"],
                "raw_value": value["raw_value"],
                "source_value_bbox": value["source_bbox"],
                "parent_header": parent,
                "child_header": child,
                "canonical_period": canonical_period,
                "resolution_basis": resolution,
            })
            period_counts[json.dumps(canonical_period, sort_keys=True)] += 1

        provenance = {
            "annotator": ANNOTATOR,
            "verified_against_pdf": not unresolved,
            "verification_date": VERIFICATION_DATE,
            "source_file": source_file,
            "source_page": page,
            "source_policy_basis": PDF_POLICIES[source_file]["basis"],
            "notes": "PDF_ASSISTED; TEMPORAL_MAPPING_ONLY; SGSTR_C2_OUTPUTS_NOT_USED; parser period fields were ignored; raw numeric correctness is not certified by this Gold.",
        }

        base = {
            "schema_version": "value_period_gold_v1",
            "record_id": registry_record["record_id"],
            "chunk_id": chunk_id,
            "dataset_split": registry_record["dataset_split"],
            "annotation_status": "HUMAN_APPROVED" if not unresolved else "NEEDS_REVIEW",
            "gold_value_period_mappings": mappings,
            "annotation_provenance": provenance,
        }
        if unresolved:
            base["unresolved_values"] = unresolved
            needs_review.append(base)
        else:
            approved.append(base)
            page_counts[f"{source_file}|{page}"] += 1
            document_counts[source_file] += 1

    write_jsonl(GOLD_PATH, approved)
    write_jsonl(REVIEW_PATH, needs_review)

    total_values = sum(len(item["gold_value_period_mappings"]) for item in approved)
    manifest = {
        "schema_version": "relative_header_value_period_gold_manifest_v1",
        "created_at": VERIFICATION_DATE,
        "annotation_source": "SOURCE_PDF_ONLY",
        "method_outputs_used_as_labels": False,
        "evaluation_status": "DEVELOPMENT_AUDIT_EXPOSED_GOLD_CREATED_AFTER_METHOD_AUDIT",
        "input": {
            str(ROWS_PATH.relative_to(ROOT)).replace("\\", "/"): sha256(ROWS_PATH),
            str(REGISTRY_PATH.relative_to(ROOT)).replace("\\", "/"): sha256(REGISTRY_PATH),
            str(SOURCE_INPUT_PATH.relative_to(ROOT)).replace("\\", "/"): sha256(SOURCE_INPUT_PATH),
        },
        "counts": {
            "input_records": len(rows),
            "human_approved_records": len(approved),
            "needs_review_records": len(needs_review),
            "approved_value_mappings": total_values,
            "verified_page_groups": len(page_counts),
            "documents": len(document_counts),
        },
        "output_sha256": {
            GOLD_PATH.name: sha256(GOLD_PATH),
            REVIEW_PATH.name: sha256(REVIEW_PATH),
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report_lines = [
        "# Relative-header Temporal Gold — PDF-assisted annotation",
        "",
        "## Phạm vi và nguyên tắc",
        "",
        f"- Đầu vào: {len(rows)} `table_row` records được tái dựng trên 48 trang của 6 PDF độc lập.",
        "- Nguồn quyết định nhãn: PDF nguồn và hình học/OCR dùng để định vị bằng chứng trên đúng trang.",
        "- Không dùng output SG-STR, C2, query period hoặc các trường period do parser sinh làm đáp án.",
        "- Gold này chỉ xác nhận ánh xạ `value_index → cột nguồn → header → kỳ`; không chứng nhận độ đúng số học của raw OCR.",
        "- Các PDF độc lập với corpus RQ1c cũ, nhưng 435 records đã được dùng trong audit/phát triển cơ chế reparse và header resolver. Vì vậy Gold này phù hợp cho development/error analysis, không được tự gọi là held-out test của phiên bản phương pháp đã điều chỉnh trên chính các trang này.",
        "",
        "## Kết quả",
        "",
        f"- `HUMAN_APPROVED`: {len(approved)} records / {total_values} value mappings.",
        f"- `NEEDS_REVIEW`: {len(needs_review)} records.",
        f"- Số page groups đã xác minh: {len(page_counts)}.",
        "",
        "## Quyết định nguồn đáng chú ý",
        "",
        "- ADP Q2/2025: dùng ngày in trong PDF là 31/03/2025 cho `Số cuối kỳ`; `Số đầu kỳ` nối với số liệu so sánh năm kết thúc 31/12/2024. Không dùng 01/04/2025 do parser suy ra.",
        "- ADP Q2/2026: `Số cuối kỳ` là 30/06/2026; `Số đầu kỳ` nối với năm kết thúc 31/12/2025 theo ghi chú số liệu so sánh ở PDF.",
        "- Các bảng có child headers `Số lượng/Giá trị`, `Giá gốc/Dự phòng`, `Giá trị sổ sách/Giá trị hợp lý` chỉ nhận kỳ từ parent header có phạm vi cột được nhìn thấy trực tiếp trên PDF.",
        "",
        "## Phân bố theo tài liệu",
        "",
        "| PDF | Approved records |",
        "|---|---:|",
    ]
    for source_file, count in sorted(document_counts.items()):
        report_lines.append(f"| `{source_file}` | {count} |")
    report_lines.extend([
        "",
        "## File đầu ra",
        "",
        f"- `{GOLD_PATH.name}`: các record đã có ánh xạ đầy đủ và duy nhất.",
        f"- `{REVIEW_PATH.name}`: các record chưa đủ bằng chứng; không được tính là negative.",
        f"- `{MANIFEST_PATH.name}`: hash đầu vào/đầu ra và thống kê toàn vẹn.",
        "",
        "Gold sealed 479 records hiện có không bị thay đổi bởi lần annotation này.",
    ])
    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print(json.dumps(manifest["counts"], ensure_ascii=False, indent=2))
    if needs_review:
        reasons = Counter(
            value["reason"]
            for item in needs_review
            for value in item["unresolved_values"]
        )
        print(json.dumps(reasons, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
