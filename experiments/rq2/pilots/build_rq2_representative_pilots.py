"""Replay SIX manually reviewed pilot drafts, not a general/batch annotator.

Reads only projected requirements and frozen candidate content. Does not infer labels
from scores, relevance or Gold answers. Refuses overwrite. Q001 is preserved separately.
"""
import argparse
import json
from pathlib import Path

from experiments.rq2.annotation.validation.validate_rq2_support import ROOT, SUPPORT, HIDDEN_CONTEXT, load, sha

IDS = ("Q025", "Q026", "Q008", "Q070", "Q074", "Q089")
DOCS = {"Q025": "FPT_Baocaotaichinh_Q1_2026_Hopnhat", "Q026": "FPT_Baocaotaichinh_Q1_2026_Hopnhat",
        "Q008": "FPT_Baocaotaichinh_Q2_2025_Hopnhat", "Q070": "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme",
        "Q074": "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme", "Q089": "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat"}
FIELDS = ("chunk_id", "text", "context", "document_metadata", "document_id", "source_file", "source_location", "chunk_type")


def shuffle(items, seed):
    """Mulberry32 + Fisher-Yates, uint32 arithmetic; no original rank ordering."""
    mask = 0xffffffff
    def rand():
        nonlocal seed
        seed = (seed + 0x6D2B79F5) & mask
        t = ((seed ^ (seed >> 15)) * (seed | 1)) & mask
        t = (t ^ ((t + (((t ^ (t >> 7)) * (t | 61)) & mask)) & mask)) & mask
        return ((t ^ (t >> 14)) & mask) / 4294967296
    for i in range(len(items) - 1, 0, -1):
        j = int(rand() * (i + 1))
        items[i], items[j] = items[j], items[i]


def proposed(q, u, c):
    """Fixed source-grounded adjudication proposals; no semantic classifier."""
    uid, cid = u["unit_id"], c["chunk_id"]
    label, mechanism = "NONE", "NONE"
    reason = ("Sai báo cáo nguồn/phạm vi/kỳ, không dùng chính sách hay số tương tự ở nguồn khác."
              if c["document_id"] != DOCS[q] else
              "Đã đọc text/context: đoạn không xác lập nội dung đơn vị này; cùng báo cáo/chủ đề không đủ.")
    partial = None
    def full(why):
        return "FULL", "DIRECT_SUPPORT", why, None
    if q == "Q025":
        if cid.endswith("p0003_table_007"):
            return full("Tổng phải thu ngắn hạn mã 130 có hai cột ngày đúng, VND, FPT hợp nhất Q1/2026; unit chọn đúng cột, không dùng mã 131/135 thay tổng.")
        if any(cid.endswith(s) for s in ("p0003_table_008", "p0003_table_010", "p0003_table_011")):
            partial = ("DERIVATION_OPERAND", "Một thành phần phải thu cùng ngày, có số và đơn vị trong hàng nguồn.", "Thiếu tổng mã 130 hoặc đủ thành phần cùng quan hệ tổng hợp được duyệt; không cộng tùy ý các chi tiết.", [])
    if q == "Q026":
        if any(cid.endswith(s) for s in ("p0003_table_001", "p0004_table_005", "p0004_table_009", "p0004_table_013")):
            partial = ("DERIVATION_OPERAND", "Có số liệu một phần tài sản ở cột ngày và VND.", "Thiếu tổng tài sản mã 280 hoặc tập thành phần đầy đủ/quan hệ tổng hợp đã duyệt; không cộng tổng và chi tiết chồng lấn.", [])
        if cid.endswith("p0006_table_010"):
            return "NEEDS_REVIEW", "NEEDS_REVIEW", "Dòng tổng nguồn vốn mã 440, không phải tổng tài sản mã 280. Chưa có quy tắc miền đã duyệt cho quan hệ này; không chấp nhận chỉ vì số có thể bằng nhau.", None
    if q == "Q008" and cid == DOCS[q] + "_p0018_text_004" and uid in ("U1", "U2", "U3"):
        return full("Mục doanh thu dịch vụ, danh sách đóng bốn điều kiện; đoạn chứa trọn (a)/(b)/(c) tương ứng unit. Quy tắc nhiều kỳ không tạo unit thứ năm.")
    if q == "Q070" and cid == DOCS[q] + "_p0020_text_001" and uid in ("U1", "U2", "U3", "U4"):
        return full("Mục 5 Hàng tồn kho VNM riêng Q1/2025 chứa đầy đủ policy dimension của unit; đọc ý nghĩa assertion, không chia theo câu/OCR.")
    if q == "Q074":
        if cid == DOCS[q] + "_p0005_text_001" and uid in ("U1", "U2", "U3", "U4"):
            return full("Lời dẫn đã soát xét/bao gồm, báo cáo riêng tại 31/03/2025, KQKD/LCTT ba tháng cùng ngày và thuyết minh kèm theo; đủ assertion phạm vi.")
        if cid == DOCS[q] + "_p0006_text_001" and uid == "U5":
            return full("Đoạn kết luận trọn vẹn, phủ định kép, khía cạnh trọng yếu và căn cứ chuẩn mực/chế độ/quy định; giữ qualifier trước hợp nhất, không đổi thành ý kiến kiểm toán.")
    if q == "Q089":
        if cid == DOCS[q] + "_p0005_text_001":
            if uid in ("U1", "U2"):
                return full("Lời dẫn phạm vi hợp nhất nêu rõ tình hình tài chính 30/06/2026, KQKD Quý II và sáu tháng cùng kết thúc.")
            if uid == "U3":
                partial = ("TRUNCATED_CONTENT", "Lời dẫn phạm vi, ngày 30/06/2026; kết thúc ở và báo cáo.", "Thiếu tên LCTT và kỳ sáu tháng ở đoạn tiếp nối.", [DOCS[q] + "_p0005_text_002"])
        if cid == DOCS[q] + "_p0005_text_002":
            if uid == "U3":
                partial = ("INCOMPLETE_ASSERTION", "LCTT hợp nhất sáu tháng kết thúc cùng ngày.", "Thiếu ngày tuyệt đối 30/06/2026 và lời dẫn phạm vi ở đoạn trước; không suy thời gian fact từ reporting_period.", [DOCS[q] + "_p0005_text_001"])
            if uid == "U4":
                return full("Đoạn tiếp nối nêu các thuyết minh kèm theo và BCTC hợp nhất giữa niên độ này; tài liệu định danh đúng nguồn, assertion thuyết minh không cần ngày fact riêng.")
        if cid == DOCS[q] + "_p0006_text_001" and uid == "U5":
            return full("Kết luận đủ phủ định kép, khía cạnh trọng yếu, ngày/kỳ và căn cứ chuẩn mực/chế độ/quy định; không biến kết luận soát xét thành ý kiến kiểm toán.")
    if q in ("Q074", "Q089") and cid == DOCS[q] + "_p0006_text_001" and uid in ("U1", "U2", "U3"):
        partial = ("INCOMPLETE_ASSERTION", "Kết luận nhắc đúng loại thông tin tài chính và thời gian.", "Thiếu lời dẫn phạm vi những báo cáo đã soát xét/bao gồm; không tự chuyển kết luận thành danh sách phạm vi.", [])
    if partial:
        return "PARTIAL", "PARTIAL_SUPPORT", "Có thông tin hữu ích nhưng chưa xác lập đầy đủ unit riêng lẻ.", partial
    return label, mechanism, reason, partial


def build(destination):
    requirements = {r["query_id"]: {k: r[k] for k in ("query_id", "query_text", "query_type", "answer_operation", "required_evidence_units")}
                    for r in load(ROOT / "data/gold/rq2/query_requirements.jsonl")}
    # Pool projection takes no rank/score even for sorting or diagnostics.
    pools = {r["query_id"]: [{k: c.get(k) for k in FIELDS} for c in r["candidates"]]
             for r in load(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl") if r["query_id"] in IDS}
    targets = [destination / ("pilot_" + q.lower()) for q in IDS]
    if any(list(path.glob("*.json*")) for path in targets):
        raise ValueError("Refuse overwrite: select a new version directory")
    for q, directory in zip(IDS, targets):
        r, candidates = requirements[q], pools[q]
        candidates.sort(key=lambda c: c["chunk_id"])
        for c in candidates:
            c["context"] = {k: v for k, v in c["context"].items() if k not in HIDDEN_CONTEXT}
        shuffle(candidates, 20261012 + int(q[1:]))
        work, pairs, drafts, needs, audits = [], [], [], [], []
        for unit in r["required_evidence_units"]:
            uid, sets = unit["unit_id"], []
            for i, c in enumerate(candidates):
                display = f"C{i + 1:02}"
                work.append(dict(query_id=q, query_text=r["query_text"], query_type=r["query_type"], answer_operation=r["answer_operation"], required_unit=unit, display_id=display, **c))
                label, mechanism, why, partial = proposed(q, unit, c)
                pair = dict(query_id=q, unit_id=uid, display_id=display, chunk_id=c["chunk_id"], proposed_label=label,
                            support_type=mechanism, support_reason=why, source_excerpt=c["text"],
                            annotation_status="PENDING_HUMAN_REVIEW", pdf_needed=False, human_decision=None)
                if partial:
                    cause, provided, missing, partners = partial
                    pair.update(partial_reason=cause, partial_reasons=[cause], provided_information=provided,
                                missing_information=missing, potential_joint_with=partners)
                pairs.append(pair)
                if label == "FULL":
                    sets.append([c["chunk_id"]])
                if label == "NEEDS_REVIEW":
                    needs.append(dict(review_id=f"{q}_{uid}_FINANCIAL_RELATION", query_id=q, unit_id=uid, chunk_ids=[c["chunk_id"]],
                                      category="UNREGISTERED_DOMAIN_RELATION", issue=why,
                                      proposed_rule_concept="BALANCE_SHEET_TOTAL_ASSETS_EQUALS_TOTAL_SOURCES", rule_created=False,
                                      human_decision=None, status="NEEDS_HUMAN_ADJUDICATION", pdf_needed=False))
            if q == "Q089" and uid == "U3":
                group = [DOCS[q] + "_p0005_text_001", DOCS[q] + "_p0005_text_002"]
                c1, c2 = [next(c for c in candidates if c["chunk_id"] == cid) for cid in group]
                sets.append(group)
                audit_id = "Q089_U3_RECONSTRUCTION"
                audits.append(dict(review_id=audit_id, query_id=q, unit_id=uid, chunk_ids=group, support_type="RECONSTRUCTED_SUPPORT",
                                   relation_basis="Hai đoạn tiếp nối cùng tài liệu/trang 5: và báo cáo nối lưu chuyển tiền tệ ... cùng ngày; không thêm fact ngoài pool.",
                                   source_fragments=[dict(chunk_id=group[0], quote=c1["text"][c1["text"].index("Chúng tôi đã"):]),
                                                     dict(chunk_id=group[1], quote=c2["text"].split("\n\n")[0])],
                                   checks=dict(same_document=True, same_page=True, explicit_continuation=True, absolute_date_in_first=True,
                                               name_and_six_months_in_second=True, neither_alone_sufficient=True, no_external_fact=True),
                                   minimality_basis="Bỏ đoạn 1 mất ngày tuyệt đối và lời dẫn phạm vi; bỏ đoạn 2 mất tên LCTT/kỳ sáu tháng.",
                                   application_approval_status="PENDING_HUMAN_REVIEW", human_decision=None))
                needs.append(dict(review_id=audit_id, query_id=q, unit_id=uid, chunk_ids=group, category="RECONSTRUCTION_APPROVAL",
                                  issue="Duyệt liên kết nguồn, completeness và minimality; không cần inference rule mới.",
                                  status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=False))
            needs.append(dict(review_id=f"{q}_{uid}_FINAL_SEMANTIC_REVIEW", query_id=q, unit_id=uid, chunk_ids=[c for s in sets for c in s],
                              category="SEMANTIC_AND_ALTERNATIVES_APPROVAL" if sets else "NO_ACCEPTED_SET_IN_REVIEWED_POOL",
                              issue="Duyệt ý nghĩa hỗ trợ và mọi nhóm thay thế." if sets else "Đọc 30 ứng viên chưa có nhóm được đề xuất chấp nhận; [] chưa phải Gold no-support.",
                              status="NEEDS_HUMAN_ADJUDICATION", human_decision=None, pdf_needed=False))
            drafts.append(dict(query_id=q, unit_id=uid, support_sets=sets, annotation_status="PENDING_HUMAN_REVIEW",
                               support_sets_complete=False, pair_review_scope_complete=True,
                               pending_review_ids=[n["review_id"] for n in needs if n["unit_id"] == uid]))
        directory.mkdir(parents=True, exist_ok=True)
        for name, rows in (("blinded_worklist", work), ("pair_support_review", pairs), ("unit_support_draft", drafts),
                           ("needs_review", needs), ("group_support_audit", audits)):
            path = directory / (name + ".jsonl")
            path.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
        print(f"{q}: {len(drafts)} units, {len(pairs)} reviews, pending human review")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destination", type=Path, default=SUPPORT / "prebatch_v1")
    args = p.parse_args()
    if not args.destination.resolve().is_relative_to(SUPPORT.resolve()):
        p.error("Only noncanonical support_annotation version directories are permitted")
    protected = args.destination / "protected_inputs.json"
    if not protected.exists():
        p.error("Create protected_inputs.json and selection manifest before replay")
    if not (args.destination / "pilot_selection_manifest.json").exists():
        p.error("Selection manifest required before draft generation")
    for entry in load(protected):
        if sha(ROOT / entry["path"]) != entry["sha256"]:
            p.error("Protected input changed")
    build(args.destination)
