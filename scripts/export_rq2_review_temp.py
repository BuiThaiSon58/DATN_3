"""Combine existing per-query pilot files into readable temporary review copies.

No annotation, inference, ranking, evaluation, or approval is performed.
"""
import hashlib
import json
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/gold/rq2/support_annotation"
PREBATCH = BASE / "prebatch_v1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def combine_existing():
    """Combine original pilot files directly; no intermediate copies required."""
    directory = PREBATCH / "temp_review"
    pilots = [("Q001", BASE / "pilot_q001")]
    pilots += [(p.name.removeprefix("pilot_").upper(), p)
               for p in sorted(PREBATCH.glob("pilot_q*")) if p.is_dir()]
    batches = []
    for q, source in pilots:
        files = sorted(p for p in source.iterdir() if p.is_file() and p.suffix in {".json", ".jsonl"})
        if q == "Q001":
            files.append(PREBATCH / "q001_adjudication.json")
        batches.append((q, files))
    target = directory / "ALL_QUERIES_temp.md"
    if target.exists():
        raise SystemExit("Refuse overwrite: combined temporary copy already exists")
    before = {p: digest(p) for _, files in batches for p in files}
    sections = ["# RQ2 prebatch — Toàn bộ query trong một tệp tạm",
                "Tổng hợp đầy đủ bảy query Q001, Q008, Q025, Q026, Q070, Q074, Q089. "
                "Bao gồm worklist, pair reviews, unit-support draft, needs review, group/inference audit; "
                "Q001 có thêm hồ sơ adjudication. Không đổi nhãn hoặc phê duyệt; không phải Gold. "
                "Các bản sao nằm trong tệp này không thay thế tệp nguồn.",
                "## Mục lục"]
    for q, _ in batches:
        sections.append(f"- [{q}](#{q.lower()})")
    for q, files in batches:
        sections.extend(["---", f"# {q}"])
        for p in files:
            raw = p.read_text(encoding="utf-8-sig")
            sections.extend([f"## {p.name}", f"Nguồn: `{p.relative_to(ROOT).as_posix()}`\n\nSHA256: `{before[p]}`"])
            if p.suffix == ".jsonl":
                records = [json.loads(line) for line in raw.splitlines() if line.strip()]
                sections.append(f"Số bản ghi: {len(records)}.")
                if not records:
                    sections.append("Tệp nguồn rỗng; không có bản ghi.")
                for i, record in enumerate(records, 1):
                    identity = " / ".join(str(record[k]) for k in ("query_id", "unit_id", "display_id", "chunk_id", "review_id") if k in record)
                    sections.append(f"### Bản ghi {i} — {identity}")
                    sections.append("```json\n" + json.dumps(record, ensure_ascii=False, indent=2) + "\n```")
            else:
                sections.append("```json\n" + json.dumps(json.loads(raw), ensure_ascii=False, indent=2) + "\n```")
    directory.mkdir(parents=True, exist_ok=True)
    target.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    if any(digest(p) != value for p, value in before.items()):
        raise SystemExit("An original source changed during merge")
    print(f"Created {target.relative_to(ROOT)}: {len(batches)} queries, {len(before)} source files, {target.stat().st_size} bytes; originals unchanged.")


def main():
    sources = [("Q001", BASE / "pilot_q001")]
    sources += [(p.name.removeprefix("pilot_").upper(), p)
                for p in sorted(PREBATCH.glob("pilot_q*")) if p.is_dir()]
    destination = PREBATCH / "temp_review"
    targets = [destination / (q + "_temp.md") for q, _ in sources]
    if any(p.exists() for p in targets):
        raise SystemExit("Refuse overwrite: temporary review copies already exist")

    batches = []
    for q, directory in sources:
        files = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix in {".json", ".jsonl"})
        if q == "Q001":
            files.append(PREBATCH / "q001_adjudication.json")
        batches.append((q, files))
    before = {p: digest(p) for _, files in batches for p in files}
    destination.mkdir(parents=True, exist_ok=True)

    for q, files in batches:
        sections = [f"# {q} — Bản tổng hợp tạm để kiểm tra",
                    "Đây là bản sao tổng hợp, không phải Gold hoặc hồ sơ phê duyệt. "
                    "Nội dung, nhãn và trạng thái của các tệp nguồn không thay đổi. "
                    "Nếu cần sửa, sửa hồ sơ nguồn trong một phiên bản được ghi nhận, không dùng bản tạm làm đầu vào.",
                    "## Danh sách tệp nguồn"]
        for p in files:
            relative = p.relative_to(ROOT).as_posix()
            sections.append(f"- `{relative}` — SHA256 `{before[p]}`")
        for p in files:
            raw = p.read_text(encoding="utf-8-sig")
            sections.append(f"## {p.name}")
            if p.suffix == ".jsonl":
                records = [json.loads(line) for line in raw.splitlines() if line.strip()]
                sections.append(f"Số bản ghi: {len(records)}.")
                if not records:
                    sections.append("Tệp nguồn rỗng; không có bản ghi. Không bổ sung nội dung giả.")
                for i, record in enumerate(records, 1):
                    identity = " / ".join(str(record[k]) for k in ("query_id", "unit_id", "display_id", "chunk_id", "review_id") if k in record)
                    sections.append(f"### Bản ghi {i}" + (f" — {identity}" if identity else ""))
                    sections.append("```json\n" + json.dumps(record, ensure_ascii=False, indent=2) + "\n```")
            else:
                sections.append("```json\n" + json.dumps(json.loads(raw), ensure_ascii=False, indent=2) + "\n```")
        target = destination / (q + "_temp.md")
        target.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
        print(f"{q}: {len(files)} source files -> {target.relative_to(ROOT)}")

    if any(digest(p) != value for p, value in before.items()):
        raise SystemExit("ERROR: a source file changed during export")
    print(f"Verified: all {len(before)} source files unchanged; {len(batches)} temporary copies created.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combine", action="store_true", help="Combine all seven existing per-query copies")
    args = parser.parse_args()
    combine_existing() if args.combine else main()
