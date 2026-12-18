"""Versioned RQ2 draft workflow: inspect, snapshot, phase1, apply curated batches.

No ranking, metrics, automatic human approval, or unrestricted semantic classifier.
Semantic decisions are recorded explicitly per frozen query/unit/chunk in decisions.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from experiments.rq2.pilots.build_rq2_representative_pilots import shuffle
from experiments.rq2.annotation.validation.validate_rq2_support import ROOT, SUPPORT, Validator, load, sha

AUDIT = ROOT / "data/gold/rq2/audit_trail/support_batch_20261012"
FILES = ("blinded_worklist.jsonl", "pair_support_review.jsonl", "unit_support_draft.jsonl",
         "needs_review.jsonl", "inference_audit.json", "annotation_manifest.json")


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    value = ("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in data)
             if path.suffix == ".jsonl" else json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    path.write_text(value, encoding="utf-8")


def target_doc(req):
    text = req["query_text"]
    company = re.search(r"\b(FPT|HPG|VNM)\b", text)[1]
    quarter, year = re.search(r"Q([12])/([0-9]{4})", text).groups()
    separate = "riêng" in text.lower() or "công ty mẹ" in text.lower()
    return f"{company}_Baocaotaichinh_Q{quarter}_{year}_" + ("Soatxet_" if company == "VNM" else "") + ("Congtyme" if separate else "Hopnhat")


def requirements():
    # Never expose resolution_basis or prior Gold values to annotation.
    return {r["query_id"]: {k: r[k] for k in ("query_id", "query_text", "query_type", "answer_operation", "required_evidence_units")}
            for r in load(ROOT / "data/gold/rq2/query_requirements.jsonl")}


def inspect(ids, new_only=False):
    reqs = requirements()
    rows = load(SUPPORT / "blinded_worklist.jsonl")
    seen_file = AUDIT / "inspected_chunk_ids.json"
    seen = set(load(seen_file)) if new_only and seen_file.exists() else set()
    for q in ids:
        req = reqs[q]
        print("QUERY", json.dumps(req, ensure_ascii=False))
        unique = {r["chunk_id"]: r for r in rows if r["query_id"] == q}
        excluded = []
        for r in sorted(unique.values(), key=lambda r: r["display_id"]):
            if r["document_id"] != target_doc(req):
                excluded.append([r["display_id"], r["chunk_id"], r["context"].get("row_label") or re.sub(r"\s+", " ", r["text"])[:55]])
            elif r["chunk_id"] in seen:
                print("PREVIOUSLY_INSPECTED", r["display_id"], r["chunk_id"])
            else:
                ctx = r["context"]
                compact = {k: ctx.get(k) for k in ("code", "unit", "raw_unit", "statement_type", "table_title", "column_headers", "multi_row_header_status", "header_groups") if ctx.get(k) not in (None, [])}
                print("CANDIDATE", json.dumps(dict(display_id=r["display_id"], chunk_id=r["chunk_id"], text=r["text"], context=compact), ensure_ascii=False))
                seen.add(r["chunk_id"])
        print("EXCLUDED_SOURCE_MEMBERS", json.dumps(excluded, ensure_ascii=False))
    if new_only:
        dump(seen_file, sorted(seen))


def permutation_audit():
    rows = load(SUPPORT / "blinded_worklist.jsonl")
    by_query_unit = defaultdict(list)
    for r in rows:
        by_query_unit[(r["query_id"], r["required_unit"]["unit_id"])].append(r)
    report = []
    for q in sorted({q for q, _ in by_query_unit}):
        unit_groups = [rs for (query, _), rs in by_query_unit.items() if query == q]
        first = sorted(unit_groups[0], key=lambda r: r["display_id"])
        expected = sorted(r["chunk_id"] for r in first)
        seed = 20261011 if q == "Q001" else 20261012 + int(q[1:])
        shuffle(expected, seed)
        observed = [r["chunk_id"] for r in first]
        stable = all([(r["display_id"], r["chunk_id"]) for r in sorted(rs, key=lambda r: r["display_id"])] ==
                     [(r["display_id"], r["chunk_id"]) for r in first] for rs in unit_groups)
        report.append(dict(query_id=q, seed=seed, algorithm="Mulberry32/Fisher-Yates; initial chunk_id sort", permutation_verified=expected == observed,
                           display_ids_verified=[r["display_id"] for r in first] == [f"C{i:02}" for i in range(1, 31)], mapping_stable_all_units=stable))
    return report


def validate(directory, report_name, allow_unannotated=True):
    reqs = load(ROOT / "data/gold/rq2/query_requirements.jsonl")
    v = Validator(reqs, load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"),
                  load(SUPPORT / "inference_rules.jsonl"), allow_unannotated=allow_unannotated)
    v.pilot(directory)
    req_by_id = requirements()
    by_unit = defaultdict(list)
    for r in load(directory / "blinded_worklist.jsonl"):
        q, u = r["query_id"], r["required_unit"]["unit_id"]
        by_unit[(q, u)].append(r)
        if any(r[k] != req_by_id[q][k] for k in ("query_text", "query_type", "answer_operation")):
            v.issue("FAIL", directory, q, u, category="QUERY_IDENTITY", message="Worklist query semantics differs from frozen requirements")
    if set(q for q, _ in by_unit) != set(req_by_id):
        v.issue("FAIL", directory, category="POPULATION", message="Shared master must cover all 81 queries")
    permutations = permutation_audit()
    if any(not all(r[k] for k in ("permutation_verified", "display_ids_verified", "mapping_stable_all_units")) for r in permutations):
        v.issue("FAIL", directory, category="BLINDING_NOT_VERIFIED", message="Seed/display mapping not verified")
    for entry in load(SUPPORT / "protected_inputs.json"):
        if sha(ROOT / entry["path"]) != entry["sha256"]:
            v.issue("FAIL", entry["path"], category="FROZEN_CHANGED", message="Frozen input differs")
    expected_units = {(q, u["unit_id"]) for q, req in req_by_id.items() for u in req["required_evidence_units"]}
    if set(by_unit) != expected_units:
        v.issue("FAIL", directory, category="EXACT_UNIT_SCOPE", message="Shared master does not contain exactly the frozen units")
    pairs = load(directory / "pair_support_review.jsonl")
    drafts = load(directory / "unit_support_draft.jsonl")
    needs = load(directory / "needs_review.jsonl")
    work_map = {(q, u, r["chunk_id"]): r for (q, u), rs in by_unit.items() for r in rs}
    draft_map = {(d["query_id"], d["unit_id"]): d for d in drafts}
    for r in pairs:
        key = (r["query_id"], r["unit_id"], r["chunk_id"])
        w = work_map.get(key, {})
        if r.get("display_id") != w.get("display_id"):
            v.issue("FAIL", directory, *key[:2], category="DISPLAY_ALIGNMENT", message="Pair display ID differs from worklist")
        if r.get("proposed_label") == "NEEDS_REVIEW":
            d = draft_map.get(key[:2], {})
            linked = [n for n in needs if (n["query_id"], n["unit_id"]) == key[:2]
                      and n["review_id"] in d.get("pending_review_ids", []) and key[2] in n.get("chunk_ids", [])]
            if not linked:
                v.issue("FAIL", directory, *key[:2], category="PAIR_PENDING_LINK", message="Unresolved pair lacks a concrete linked issue")
        if r.get("annotation_status") == "UNANNOTATED" and r.get("pdf_needed") is not None:
            v.issue("FAIL", directory, *key[:2], category="UNANNOTATED_CONTENT", message="Unannotated pdf_needed must be null")
    result = v.report()
    result.update(permutation_audit=permutations, population=len(req_by_id), units=len(by_unit),
                  worklist_count=sum(len(rs) for rs in by_unit.values()),
                  unique_query_chunk_memberships=len({(r["query_id"], r["chunk_id"]) for rs in by_unit.values() for r in rs}))
    dump(AUDIT / report_name, result)
    return result


def snapshot():
    AUDIT.mkdir(parents=True, exist_ok=True)
    path = AUDIT / "before_annotation.zip"
    if path.exists():
        print("Snapshot already exists; not overwritten")
        return
    originals = sorted(p for p in SUPPORT.iterdir() if p.is_file())
    before = {p.name: sha(p) for p in originals}
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for p in originals:
            z.write(p, p.name)
    with zipfile.ZipFile(path) as z:
        assert all(hashlib.sha256(z.read(name)).hexdigest() == value for name, value in before.items())
    dump(AUDIT / "starting_state.json", dict(master_sha256=before, archive_sha256=sha(path),
         pair_status_counts=dict(Counter(r["annotation_status"] for r in load(SUPPORT / "pair_support_review.jsonl"))),
         unit_status_counts=dict(Counter(r["annotation_status"] for r in load(SUPPORT / "unit_support_draft.jsonl"))),
         unannotated_queries=sorted({r["query_id"] for r in load(SUPPORT / "unit_support_draft.jsonl") if r["annotation_status"] == "UNANNOTATED"}),
         frozen_inputs=load(SUPPORT / "protected_inputs.json")))
    print("Snapshot hashes verified")


def history(row, before, reason):
    row.setdefault("review_history", []).append(dict(recorded_date="2026-10-12", phase="PHASE1", previous_record=before,
                                                    reason=reason, human_approval_performed=False))


def commit_stage(pairs, drafts, needs, applications, name):
    stage = AUDIT / "staging"
    stage.mkdir(exist_ok=True)
    for file in ("blinded_worklist.jsonl",):
        if not (stage / file).exists():
            (stage / file).write_bytes((SUPPORT / file).read_bytes())
    for file, data in (("pair_support_review.jsonl", pairs), ("unit_support_draft.jsonl", drafts), ("needs_review.jsonl", needs), ("inference_audit.json", applications)):
        dump(stage / file, data)
    report = validate(stage, name + "_validation.json")
    if report["machine_status"] != "PASS":
        raise SystemExit(f"Blocking validation FAIL: {name}; masters not replaced")
    checkpoint = AUDIT / "checkpoints" / (name + ".zip")
    checkpoint.parent.mkdir(exist_ok=True)
    if checkpoint.exists():
        raise SystemExit("Checkpoint exists; refuse rerun overwrite")
    with zipfile.ZipFile(checkpoint, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in ("pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json"):
            z.write(stage / file, file)
    with zipfile.ZipFile(checkpoint) as z:
        assert all(hashlib.sha256(z.read(file)).hexdigest() == sha(stage / file) for file in
                   ("pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json"))
    for file in ("pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json"):
        temp = SUPPORT / (file + ".pending")
        temp.write_bytes((stage / file).read_bytes())
        os.replace(temp, SUPPORT / file)
    return report


def phase1():
    if (AUDIT / "checkpoints/phase1.zip").exists():
        print("PHASE1 checkpoint exists; idempotently skipped")
        return
    snapshot()
    rows = load(SUPPORT / "blinded_worklist.jsonl")
    lookup = {(r["query_id"], r["required_unit"]["unit_id"], r["chunk_id"]): r for r in rows}
    pairs = load(SUPPORT / "pair_support_review.jsonl")
    drafts = load(SUPPORT / "unit_support_draft.jsonl")
    needs = load(SUPPORT / "needs_review.jsonl")
    applications = load(SUPPORT / "inference_audit.json")
    changes = []
    for r in pairs:
        w = lookup[(r["query_id"], r["unit_id"], r["chunk_id"])]
        q, u = r["query_id"], r["unit_id"]
        before = copy.deepcopy(r)
        if q in ("Q025", "Q026") and r.get("partial_reason") == "DERIVATION_OPERAND":
            period = "2026-03-31" if (q == "Q025" and u == "U1") or (q == "Q026" and u == "U2") else "2025-12-31"
            cell = next((v for v in w["context"].get("values", []) if v.get("period", {}).get("date") == period), {})
            r.update(provided_information=f"{w['context'].get('row_label')} mã {w['context'].get('code')}, tại {period}: {cell.get('raw_value')} {w['context'].get('unit')}.",
                     missing_information="Chưa xác lập danh sách thành phần đầy đủ và quan hệ suy ra tổng yêu cầu từ hàng này. Không tạo nhóm SUM từ các hàng cùng bảng.",
                     proposed_label="NEEDS_REVIEW", support_type="NEEDS_REVIEW",
                     support_reason="Hàng có số liệu cụ thể nhưng quan hệ thành phần→tổng chưa có căn cứ đủ trong biểu diễn đã chốt/registry; không mặc nhiên coi là toán hạng hợp lệ.",
                     pdf_needed=False)
            issue_id = f"{q}_{u}_COMPONENT_RELATION_{w['context'].get('code')}"
            needs.append(dict(review_id=issue_id, query_id=q, unit_id=u, chunk_ids=[r["chunk_id"]], category="UNREGISTERED_DOMAIN_RELATION",
                              issue=r["support_reason"], status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=False))
            r["pending_review_id"] = issue_id
        if q == "Q026" and w["context"].get("code") == "440":
            r.update(pdf_needed=True, review_note="Hai vấn đề độc lập: OCR_VALUE_VERIFICATION và UNREGISTERED_DOMAIN_RELATION. Không sửa raw OCR hoặc dùng giá trị PDF thay biểu diễn.")
            issue_id = f"Q026_{u}_OCR_VALUE_VERIFICATION"
            needs.append(dict(review_id=issue_id, query_id=q, unit_id=u, chunk_ids=[r["chunk_id"]], category="OCR_VALUE_VERIFICATION",
                              issue="Cột 31/03/2026 có raw 68.586.094.785,217; cần đối chiếu chữ số, dấu và liên kết cột PDF trang 6. Cột 31/12/2025 cũng cần đối chiếu độc lập.",
                              status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=True))
        if q == "Q008" and r["proposed_label"] == "FULL":
            condition = {"U1": "(a) doanh thu tương đối chắc chắn", "U2": "(b) có khả năng thu lợi ích kinh tế từ dịch vụ", "U3": "(c) phần công việc hoàn thành tại ngày lập bảng cân đối"}[u]
            r["support_reason"] = f"Mục dịch vụ FPT hợp nhất Q2/2025, đoạn {r['chunk_id']} có trọn điều kiện {condition}; không dùng điều kiện doanh thu bán hàng hay nguồn khác kỳ."
        if r != before:
            reason = "Làm rõ căn cứ theo unit; giữ unresolved ở NEEDS_REVIEW, không phê duyệt hoặc thay support sets."
            history(r, before, reason)
            changes.append(dict(file="pair_support_review.jsonl", query_id=q, unit_id=u, chunk_id=r["chunk_id"], before=before, after=copy.deepcopy(r), reason=reason))
    for d in drafts:
        if d["annotation_status"] == "UNANNOTATED":
            continue
        before = copy.deepcopy(d)
        if d["query_id"] == "Q001":
            d["pair_review_scope_complete"] = True
        d["pending_review_ids"] = list(dict.fromkeys(d["pending_review_ids"] + [n["review_id"] for n in needs if (n["query_id"], n["unit_id"]) == (d["query_id"], d["unit_id"])]))
        if d != before:
            changes.append(dict(file="unit_support_draft.jsonl", query_id=d["query_id"], unit_id=d["unit_id"], before=before, after=copy.deepcopy(d), reason="Đồng bộ issue IDs; xác minh đủ 30 pair Q001, không duyệt alternatives."))
    for a in applications:
        if a["query_id"] == "Q089":
            a.setdefault("representation_anomalies", []).append(dict(field="context.section/statement_type", observed="INCOME_STATEMENT", interpretation="Text là báo cáo soát xét. Giữ nguyên máy trích xuất; không coi nhãn section là loại nội dung chắc chắn."))
    dump(AUDIT / "phase1_change_log.json", changes)
    report = commit_stage(pairs, drafts, needs, applications, "phase1")
    print(json.dumps(dict(phase="PHASE1", machine_status=report["machine_status"], overall=report["status"], changes=len(changes)), ensure_ascii=False))


def verify_q026():
    if (AUDIT / "checkpoints/phase1_pdf.zip").exists():
        print("PDF verification already recorded")
        return
    proof = dict(query_id="Q026", source_file="data/pdf/FPT_Baocaotaichinh_Q1_2026_Hopnhat.pdf",
                 source_sha256=sha(ROOT / "data/pdf/FPT_Baocaotaichinh_Q1_2026_Hopnhat.pdf"), pdf_page=6, printed_page=5,
                 rendered_page="q026_page6.png", verification_method="Assistant visually inspected the rendered full page; not human approval",
                 code="440", row_label="TỔNG CỘNG NGUỒN VỐN (440=300+400)", unit="VND",
                 columns=[dict(date="2026-03-31", printed_value="68.586.094.785.217", candidate_raw_value="68.586.094.785,217", digit_sequence_matches=True),
                          dict(date="2025-12-31", printed_value="88.141.991.634.625", candidate_raw_value="88.141.991.634.625", digit_sequence_matches=True)],
                 header_association_verified=True, candidate_representation_modified=False, human_approval=None,
                 historical_cause_established=False, limitation="PDF checks existing digits/layout only; does not supply total-assets fact or approve the 440→280 relation.")
    dump(AUDIT / "q026_pdf_verification.json", proof)
    pairs, drafts, needs, applications = [load(SUPPORT / file) for file in
                                          ("pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json")]
    changes = []
    for r in pairs:
        if r["query_id"] == "Q026" and r.get("review_note", "") and "OCR_VALUE_VERIFICATION" in r["review_note"]:
            before = copy.deepcopy(r)
            r.update(pdf_needed=False, source_verification=dict(audit_file="../audit_trail/support_batch_20261012/q026_pdf_verification.json", status="VERIFIED_EXISTING_DIGITS_AND_LAYOUT_PENDING_HUMAN_REVIEW"),
                     review_note="Đã đối chiếu PDF trang 6 (trang in 5): hai chuỗi chữ số, VND và cột ngày đúng. Giữ nguyên dấu phẩy OCR. Quan hệ 440→280 vẫn chưa đăng ký/phê duyệt; nhãn vẫn NEEDS_REVIEW.")
            history(r, before, "Kiểm chứng OCR riêng, không phê duyệt quan hệ tài chính.")
            changes.append(dict(file="pair_support_review.jsonl", query_id=r["query_id"], unit_id=r["unit_id"], chunk_id=r["chunk_id"], before=before, after=copy.deepcopy(r)))
    for n in needs:
        if n["query_id"] == "Q026" and n["category"] == "OCR_VALUE_VERIFICATION":
            n.update(status="VERIFIED_SOURCE_PENDING_HUMAN_REVIEW", pdf_needed=False, technical_verification=proof,
                     human_action="Duyệt cách diễn giải dấu phân cách và chứng cứ layout; không đồng nghĩa duyệt quan hệ tổng nguồn vốn–tài sản.")
    previous = load(AUDIT / "phase1_change_log.json")
    dump(AUDIT / "phase1_change_log.json", previous + changes)
    result = commit_stage(pairs, drafts, needs, applications, "phase1_pdf")
    dump(AUDIT / "phase1_validation_report.json", result)
    print("PHASE1 final gate:", result["machine_status"], result["status"])


def apply_batch(plan_path):
    plan_path = plan_path.resolve()
    plan = load(plan_path)
    name = plan["batch_id"]
    if (AUDIT / "checkpoints" / (name + ".zip")).exists():
        print(name, "already committed; idempotently skipped")
        return
    if load(AUDIT / "phase1_validation_report.json")["machine_status"] != "PASS":
        raise SystemExit("PHASE1 technical gate not passed")
    pairs, drafts, needs, applications = [load(SUPPORT / file) for file in
                                          ("pair_support_review.jsonl", "unit_support_draft.jsonl", "needs_review.jsonl", "inference_audit.json")]
    work = load(SUPPORT / "blinded_worklist.jsonl")
    by_pair = {(r["query_id"], r["unit_id"], r["chunk_id"]): r for r in pairs}
    reqs = requirements()
    new_pair_count, new_unit_count = 0, 0
    for query_plan in plan["queries"]:
        q = query_plan["query_id"]
        query_rows = [r for r in work if r["query_id"] == q]
        candidates = {r["chunk_id"]: r for r in query_rows}
        if len(candidates) != 30:
            raise ValueError("Missing candidates")
        unit_plans = query_plan["units"]
        if set(unit_plans) != {u["unit_id"] for u in reqs[q]["required_evidence_units"]}:
            raise ValueError("Plan must specify every frozen unit, including explicit empty choices")
        for d in [r for r in drafts if r["query_id"] == q]:
            if d["annotation_status"] != "UNANNOTATED":
                raise ValueError("Do not overwrite annotated or approved units")
            u = d["unit_id"]
            unit = next(r for r in reqs[q]["required_evidence_units"] if r["unit_id"] == u)
            decisions = unit_plans[u]
            def resolve(suffix):
                matches = [cid for cid, row in candidates.items() if cid.endswith(suffix)
                           and row["document_id"] == target_doc(reqs[q])]
                if len(matches) != 1:
                    raise ValueError(f"Expected exactly one source-qualified candidate for {q}/{u}/{suffix}: {matches}")
                return matches[0]
            choices = {}
            for label, field in (("FULL", "full"), ("PARTIAL", "partial"), ("NEEDS_REVIEW", "review")):
                for choice in decisions.get(field, []):
                    choice = dict(chunk=choice) if isinstance(choice, str) else choice
                    cid = resolve(choice["chunk"])
                    if cid in choices:
                        raise ValueError("Overlapping proposed labels")
                    choices[cid] = (label, choice)
            sets = []
            pending = []
            for cid, w in sorted(candidates.items()):
                r = by_pair[(q, u, cid)]
                if r["annotation_status"] != "UNANNOTATED" or r["proposed_label"] is not None:
                    raise ValueError("Do not overwrite pair draft/approval")
                label, choice = choices.get(cid, ("NONE", {}))
                excerpt = re.sub(r"\s+", " ", w["text"])[:210]
                code = w["context"].get("code")
                if w["document_id"] != target_doc(reqs[q]):
                    if label != "NONE":
                        raise ValueError("Cannot support using a different requested source")
                    why = f"Nguồn {w['document_id']} khác {target_doc(reqs[q])} yêu cầu. Đoạn '{excerpt}' (mã {code}) không được dùng thay fact/assertion đúng nguồn của {u}."
                elif label == "NONE":
                    why = f"Cùng tài liệu nhưng đoạn '{excerpt}' (mã {code}) không xác lập '{unit['description']}'. Đọc cả text/context; không chuyển cùng chủ đề hoặc dòng khác vai trò thành support."
                else:
                    why = choice.get("reason", f"Text/context của {cid}: '{excerpt}'; đối chiếu '{unit['description']}' theo nội dung, nguồn, ngày/kỳ và đơn vị, không theo xếp hạng.")
                r.update(proposed_label=label, support_type={"FULL": "DIRECT_SUPPORT", "PARTIAL": "PARTIAL_SUPPORT", "NONE": "NONE", "NEEDS_REVIEW": "NEEDS_REVIEW"}[label],
                         support_reason=why, source_excerpt=w["text"], pdf_needed=choice.get("pdf_needed", False),
                         annotation_status="PENDING_HUMAN_REVIEW", draft_provenance=dict(batch_id=name, guideline_version="1.1",
                         decision_file=str(plan_path.relative_to(ROOT)), annotation_kind="AI_ASSISTED_SOURCE_GROUNDED_DRAFT", human_approval=False))
                if label == "FULL":
                    sets.append([cid])
                if label == "PARTIAL":
                    r.update(partial_reason=choice.get("cause", "MISSING_TABLE_CONTEXT"), partial_reasons=[choice.get("cause", "MISSING_TABLE_CONTEXT")],
                             provided_information=choice.get("provided", f"Ứng viên chứa dữ kiện: {w['text']}"),
                             missing_information=choice["missing"], potential_joint_with=[resolve(s) for s in choice.get("partners", [])])
                if label == "NEEDS_REVIEW":
                    rid = f"{q}_{u}_{choice.get('category', 'SOURCE_AMBIGUITY')}_{w['display_id']}"
                    pending.append(rid)
                    r["pending_review_id"] = rid
                    needs.append(dict(review_id=rid, query_id=q, unit_id=u, chunk_ids=[cid], category=choice.get("category", "SOURCE_AMBIGUITY"),
                                      issue=why, status="NEEDS_HUMAN_ADJUDICATION", pdf_needed=r["pdf_needed"], human_decision=None,
                                      candidate_source_file=w["source_file"], candidate_page=w["source_location"].get("page")))
                new_pair_count += 1
            for index, joint in enumerate(decisions.get("joint", []), 1):
                group = [resolve(s) for s in joint["chunks"]]
                if any(set(s) <= set(group) for s in sets):
                    raise ValueError("Proposed joint set has a smaller complete alternative")
                rid = f"{q}_{u}_RECONSTRUCTION_{index}"
                a = dict(review_id=rid, query_id=q, unit_id=u, chunk_ids=group, support_type="RECONSTRUCTED_SUPPORT", relation_basis=joint["relation"],
                         source_fragments=[dict(chunk_id=cid, quote=candidates[cid]["text"]) for cid in group],
                         checks=dict(same_document=True, all_in_frozen_pool=True, continuity_proposed=True, no_external_facts=True, minimality_proposed=True),
                         minimality_basis=joint["minimality"], application_approval_status="PENDING_HUMAN_REVIEW", human_decision=None)
                applications.append(a)
                sets.append(group)
                pending.append(rid)
                needs.append(dict(review_id=rid, query_id=q, unit_id=u, chunk_ids=group, category="RECONSTRUCTION_CONTINUITY",
                                  issue=joint["relation"], status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=False))
            rid = f"{q}_{u}_FINAL_SEMANTIC_REVIEW"
            pending.append(rid)
            needs.append(dict(review_id=rid, query_id=q, unit_id=u, chunk_ids=list(dict.fromkeys(c for s in sets for c in s)),
                              category="FINAL_SEMANTIC_REVIEW" if sets else "NO_ACCEPTED_SET_IN_REVIEWED_POOL",
                              issue="Duyệt nhãn, tính đầy đủ/tối thiểu và mọi alternative sets của unit." if sets else "Đã review đủ 30 candidates; chưa tìm được nhóm đủ căn cứ đề xuất. [] là draft, chưa phải Gold no-support.",
                              status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=False))
            d.update(support_sets=sets, annotation_status="PENDING_HUMAN_REVIEW", pair_review_scope_complete=True,
                     support_sets_complete=False, pending_review_ids=pending, annotation_batch_id=name)
            new_unit_count += 1
    if len({n["review_id"] for n in needs}) != len(needs):
        raise ValueError("Duplicate needs-review issue")
    result = commit_stage(pairs, drafts, needs, applications, name)
    progress_file = AUDIT / "batch_progress.json"
    progress = load(progress_file) if progress_file.exists() else []
    progress.append(dict(batch_id=name, query_ids=[r["query_id"] for r in plan["queries"]], annotated_units=new_unit_count, annotated_pairs=new_pair_count,
                         technical_status=result["machine_status"], semantic_status=result["status"],
                         remaining_unannotated_units=sum(d["annotation_status"] == "UNANNOTATED" for d in drafts),
                         checkpoint_sha256=sha(AUDIT / "checkpoints" / (name + ".zip")), plan_sha256=sha(plan_path)))
    dump(progress_file, progress)
    print(json.dumps(progress[-1], ensure_ascii=False))


def finalize():
    """Publish a draft-completion report, never support Gold or an approval."""
    if load(SUPPORT / "annotation_manifest.json").get("methodology_revision"):
        raise SystemExit("Historical 20261012 finalize is disabled after methodology revision; use validate_rq2_support.py. No historical report overwritten.")
    if load(SUPPORT / "annotation_manifest.json").get("methodology_revision"):
        raise SystemExit("Historical 20261012 finalize is disabled after methodology revision; use validate_rq2_support.py. No historical report overwritten.")
    result = validate(SUPPORT, "final_validation_report.json", allow_unannotated=False)
    if result["machine_status"] != "PASS":
        raise SystemExit("Final technical validation failed; no completion claim")
    pairs = load(SUPPORT / "pair_support_review.jsonl")
    drafts = load(SUPPORT / "unit_support_draft.jsonl")
    needs = load(SUPPORT / "needs_review.jsonl")
    audits = load(SUPPORT / "inference_audit.json")
    initial = load(AUDIT / "starting_state.json")
    progress = load(AUDIT / "batch_progress.json")
    with zipfile.ZipFile(AUDIT / "before_annotation.zip") as archive:
        original_pairs = [json.loads(line) for line in archive.read("pair_support_review.jsonl").decode("utf-8").splitlines()]
        original_drafts = [json.loads(line) for line in archive.read("unit_support_draft.jsonl").decode("utf-8").splitlines()]
        original_needs = [json.loads(line) for line in archive.read("needs_review.jsonl").decode("utf-8").splitlines()]
        original_audits = json.loads(archive.read("inference_audit.json").decode("utf-8"))
    # Record PHASE1 issue/audit changes as well as pair/unit changes; preserve originals.
    log = load(AUDIT / "phase1_change_log.json")
    logged = {(r["file"], r.get("review_id")) for r in log if r.get("review_id")}
    with zipfile.ZipFile(AUDIT / "checkpoints/phase1_pdf.zip") as checkpoint:
        phase1_needs = [json.loads(line) for line in checkpoint.read("needs_review.jsonl").decode("utf-8").splitlines()]
        phase1_audits = json.loads(checkpoint.read("inference_audit.json").decode("utf-8"))
    for name, old_rows, new_rows in (("needs_review.jsonl", original_needs, phase1_needs),
                                   ("inference_audit.json", original_audits, phase1_audits)):
        old_map = {r["review_id"]: r for r in old_rows}
        for row in new_rows:
            previous = old_map.get(row["review_id"])
            if previous != row and (name, row["review_id"]) not in logged:
                log.append(dict(file=name, review_id=row["review_id"], query_id=row["query_id"], unit_id=row["unit_id"],
                                before=previous, after=row, reason="Đồng bộ issue cụ thể/OCR verification hoặc ghi anomaly; không phê duyệt và không thay source."))
    dump(AUDIT / "phase1_change_log.json", log)
    pair_map = {(r["query_id"], r["unit_id"], r["chunk_id"]): r for r in pairs}
    draft_map = {(r["query_id"], r["unit_id"]): r for r in drafts}
    changed_pilot_pairs = []
    for old in original_pairs:
        current = pair_map[(old["query_id"], old["unit_id"], old["chunk_id"])]
        if old["annotation_status"] != "UNANNOTATED" and old != current:
            changed_pilot_pairs.append(dict(query_id=old["query_id"], unit_id=old["unit_id"], chunk_id=old["chunk_id"]))
        for field in ("human_decision", "human_approval"):
            if old.get(field) != current.get(field):
                raise ValueError("Human provenance changed")
    for old in original_drafts:
        if old["annotation_status"] != "UNANNOTATED":
            assert old["support_sets"] == draft_map[(old["query_id"], old["unit_id"])]["support_sets"]
    assert sha(SUPPORT / "blinded_worklist.jsonl") == initial["master_sha256"]["blinded_worklist.jsonl"]
    for file in ("annotation_guideline.md", "inference_rules.jsonl", "protected_inputs.json"):
        assert sha(SUPPORT / file) == initial["master_sha256"][file]
    new_queries = [q for batch in progress for q in batch["query_ids"]]
    assert len(new_queries) == len(set(new_queries)) == 74
    assert set(new_queries) == set(initial["unannotated_queries"])
    assert sum(b["annotated_units"] for b in progress) == 130
    assert sum(b["annotated_pairs"] for b in progress) == 3900
    assert all(r["annotation_status"] == "PENDING_HUMAN_REVIEW" for r in pairs + drafts)
    assert all(d["support_sets_complete"] is False and d["pair_review_scope_complete"] is True for d in drafts)
    counts = Counter()
    for d in drafts:
        for group in d["support_sets"]:
            match = [a for a in audits if (a["query_id"], a["unit_id"]) == (d["query_id"], d["unit_id"])
                     and set(a.get("chunk_ids", a.get("proposed_joint_set", []))) == set(group)]
            mechanism = match[0]["support_type"] if match else pair_map[(d["query_id"], d["unit_id"], group[0])]["support_type"]
            counts[mechanism] += 1
    summary = dict(status="DRAFT_ANNOTATION_COMPLETE — HUMAN_ADJUDICATION_PENDING", canonical_gold=False,
                   newly_annotated_queries=74, newly_annotated_units=130, newly_annotated_pairs=3900,
                   total_queries=81, total_units=155, unique_query_chunk_memberships=2430, pair_reviews=len(pairs),
                   remaining_unannotated_queries=0, remaining_unannotated_units=0, remaining_unannotated_pairs=0,
                   pair_labels=dict(Counter(r["proposed_label"] for r in pairs)),
                   pair_status_counts=dict(Counter(r["annotation_status"] for r in pairs)),
                   unit_status_counts=dict(Counter(d["annotation_status"] for d in drafts)),
                   proposed_support_sets=dict(counts), units_with_empty_proposed_sets=sum(d["support_sets"] == [] for d in drafts),
                   needs_review_issues=len(needs), issues_by_category=dict(Counter(n["category"] for n in needs)),
                   queries_in_review=sorted({n["query_id"] for n in needs}),
                   pdf_pending_queries=sorted({n["query_id"] for n in needs if n.get("pdf_needed")}),
                   changed_pilot_pairs=changed_pilot_pairs, original_pilot_support_sets_preserved=True,
                   human_approval_performed=False, protected_file_count=len(initial["frozen_inputs"]),
                   all_protected_hashes_unchanged=True, worklist_bytes_unchanged=True,
                   guideline_and_rule_registry_unchanged=True, data_output_rq2_empty=not any((ROOT / "data/output/rq2").iterdir()),
                   technical_validation=result["machine_status"], semantic_validation=result["status"],
                   validation_limits=result["limits"])
    dump(AUDIT / "annotation_batch_manifest.json", dict(summary=summary, batches=progress,
         original_snapshot=initial, current_artifacts={f: sha(SUPPORT / f) for f in FILES if f != "annotation_manifest.json"},
         annotation_script_sha256=sha(Path(__file__)), inspection_policy="All query-specific frozen candidates reviewed; non-requested document identity is sufficient for NONE. No rank, score, relevance or prior Gold answer used for labels.",
         recovery_policy="before_annotation.zip and checkpoints/*.zip are historical versions, not competing active masters",
         execution_notes=["Source-qualified suffix resolution added after batch04 pre-write guard rejected a filename collision. No master write occurred on the rejected attempt; prior batches revalidated.",
                          "inspected_chunk_ids.json is only an unused display cache from an early inspection attempt; not proof of semantic review."]))
    def priority(issue):
        category = issue["category"].upper()
        if "OCR" in category:
            return 1
        if "UNREGISTERED" in category or "RULE" in category:
            return 2
        if "INFERENCE" in category or "RECONSTRUCTION" in category or "DERIV" in category:
            return 3
        if "NO_ACCEPTED" in category or "INSUFFICIENT" in category or "NO_SUPPORT" in category:
            return 4
        if "SOURCE" in category or "PERIOD" in category or "SCOPE" in category:
            return 5
        if "ALTERNATIVE" in category or "COMPLETENESS" in category:
            return 6
        return 7
    queue = [dict(priority=priority(n), **n) for n in needs]
    queue.sort(key=lambda n: (n["priority"], n["query_id"], n["unit_id"], n["review_id"]))
    dump(AUDIT / "human_adjudication_queue.jsonl", queue)
    manifest = load(SUPPORT / "annotation_manifest.json")
    manifest.update(latest_validation_report=str((AUDIT / "final_validation_report.json").relative_to(ROOT)),
                    latest_batch_manifest=str((AUDIT / "annotation_batch_manifest.json").relative_to(ROOT)),
                    technical_validation="PASS", human_or_annotation_completion=summary["status"],
                    annotation_performed=True, human_approval_performed=False, canonical_gold=False,
                    new_unannotated_pairs=0, new_unannotated_units=0, newly_annotated_pairs=3900, newly_annotated_units=130,
                    pair_status_counts=summary["pair_status_counts"], unit_status_counts=summary["unit_status_counts"],
                    existing_records_preserved_exactly=False,
                    existing_record_policy="Seven original pilots retained; source-grounded PHASE1 changes have explicit before/after logs. All original pilot support sets unchanged.",
                    prior_organization_manifest="audit_trail/support_batch_20261012/before_annotation.zip::annotation_manifest.json",
                    current_counts=summary, output_sha256={f: sha(SUPPORT / f) for f in manifest["output_sha256"]})
    dump(SUPPORT / "annotation_manifest.json", manifest)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["snapshot", "phase1", "verify-q026", "inspect", "apply", "validate", "finalize"])
    p.add_argument("--queries", nargs="+", default=[])
    p.add_argument("--new-only", action="store_true")
    p.add_argument("--plan", type=Path)
    args = p.parse_args()
    if args.command == "inspect":
        inspect(args.queries, args.new_only)
    elif args.command == "snapshot":
        snapshot()
    elif args.command == "phase1":
        phase1()
    elif args.command == "verify-q026":
        verify_q026()
    elif args.command == "apply":
        apply_batch(args.plan)
    elif args.command == "finalize":
        finalize()
    else:
        print(json.dumps({k: v for k, v in validate(SUPPORT, "final_validation_report.json").items() if k != "issues" and k != "permutation_audit"}, ensure_ascii=False))
