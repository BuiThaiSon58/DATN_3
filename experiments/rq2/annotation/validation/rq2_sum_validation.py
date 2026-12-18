"""Static checks of recorded SUM applications, not an evaluator/inference engine.

Source semantics and human signatures are not authenticated by this module.
"""
from decimal import Decimal, InvalidOperation
import re
from experiments.rq2.annotation.adjudication.rq2_adjudication import SEMANTIC_CHECKS

RULE_ID = "SUM_COMPONENTS_TO_UNIT_TOTAL"
CONDITIONS = tuple(f"UD-SUM-{i:02d}" for i in range(1, 13))
ORDER = ["UNIT", "COMPOSITION", "OPERANDS", "CONTEXT_AND_SIGNS", "COMPUTATION", "CONFLICT_AND_APPROVAL"]


def exact(raw, grouped=True):
    """Strict grouped integers or explicit decimal strings; never coerce float."""
    if isinstance(raw, bool) or isinstance(raw, float):
        raise ValueError("Float/bool is not exact arithmetic")
    s = str(raw).strip()
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1]
    if grouped and re.fullmatch(r"-?\d{1,3}([.,])\d{3}(?:\1\d{3})*", s):
        s = s.replace(".", "").replace(",", "")
    elif not re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        raise ValueError("Ambiguous numeric representation")
    try:
        value = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc
    return -value if neg else value


def validate_sum(v, a, directory, group, rule):
    q, u = a.get("query_id"), a.get("unit_id")
    def fail(code, message):
        v.issue("FAIL", directory, q, u, group, code, message)
    proposal = a.get("proposal_only") is True
    if a.get("rule_version") == "1.0" and (not proposal or a.get("application_approval_status") == "HUMAN_APPROVED" or v.final):
        fail("LEGACY_SUM_REVIEW_ONLY", "Legacy SUM 1.0 may be read as pending history only; migrate explicitly to 1.1 before acceptance")
    conditions = a.get("applicability_audit", {})
    if set(conditions) != set(CONDITIONS):
        fail("SUM_CONDITIONS", "All twelve condition records required")
    for key in CONDITIONS:
        condition = conditions.get(key, {})
        if not condition.get("basis") or condition.get("status") not in {"VERIFIED", "PENDING"}:
            fail("SUM_CONDITIONS", f"{key}: missing evidence or failed condition")
        elif condition["status"] == "PENDING":
            if not proposal:
                fail("SUM_INCOMPLETE", f"{key}: complete support cannot claim a pending condition")
            else:
                v.issue("HUMAN_REVIEW_REQUIRED", directory, q, u, group, "SUM_PENDING", f"{key} needs verification")
    if a.get("usage_scope") != "UNIT_DERIVATION":
        fail("RULE_SCOPE", "Recorded application is not unit derivation")
    if a.get("required_unit") != v.units.get(q, {}).get(u):
        fail("SUM_TARGET", "Target differs from frozen required unit")
    if v.units.get(q, {}).get(u, {}).get("unit_type") != "NUMERIC_FACT":
        fail("SUM_UNIT_TYPE", "SUM is limited to NUMERIC_FACT; numeric-looking narrative is not a numeric unit")
    if rule.get("lifecycle_status", "PROPOSED") not in {"PROPOSED", "ACTIVE"}:
        fail("RULE_REFERENCE", "Rule version is retired or unavailable")
    if a.get("selection_basis") != "SOURCE_COMPOSITION" or a.get("review_order") != ORDER:
        fail("SUM_LEAKAGE", "Source-first selection/order required; answer matching is not evidence")
    if a.get("source_reference_ids") != [r["source_id"] for r in rule.get("source_references", [])]:
        fail("SUM_RULE_SOURCE", "Application must reference registry sources")
    target = a.get("target_identity", {})
    if a.get("rule_version") == "1.1":
        if target.get("quantity_kind") != "TOTAL" or target.get("definition") != v.units.get(q,{}).get(u,{}).get("description"):
            fail("SUM_TOTAL_TARGET", "Explicit total target tied to frozen unit definition required; arbitrary numeric facts are not totals")
        if a.get("composition",{}).get("relation_type") not in {"SOURCE_TABLE_COMPONENTS", "CLOSED_SOURCE_LIST"}:
            fail("SUM_RELATION_TYPE", "SUM does not establish unregistered accounting/conversion/domain relations")
    identity_fields = ("company", "document_id", "scope", "period", "unit", "scale", "value_basis", "statement_type")
    if any(not target.get(k) for k in identity_fields + ("metric", "row_role", "column_role")):
        fail("SUM_TARGET", "Complete target identity required")
    if target.get("scale") != 1 or target.get("unit") != a.get("inference_unit"):
        fail("SUM_UNIT", "No implicit conversion or scale normalization")
    ops = a.get("operands", [])
    composition = a.get("composition", {})
    ids = [o.get("operand_id") for o in ops]
    if len(ops) < 2 or None in ids or len(set(ids)) != len(ids):
        fail("SUM_OPERANDS", "At least two independently identified operands required")
    if set(composition.get("expected_operand_ids", [])) != set(ids):
        fail("SUM_MISSING_OPERAND", "Composition and actual operands disagree")
    for flag in ("closed_list", "complete", "non_overlapping", "no_missing_rows", "semantic_minimality"):
        if composition.get(flag) is not True:
            if proposal and composition.get(flag) is None:
                v.issue("HUMAN_REVIEW_REQUIRED", directory, q, u, group, "SUM_COMPOSITION_PENDING", flag)
            else:
                fail("SUM_COMPOSITION", f"{flag} not established")
    fragments = composition.get("source_fragments", [])
    if not fragments or not composition.get("completeness_basis"):
        fail("SUM_COMPOSITION", "Source relation and completeness evidence required")
    for f in fragments:
        if f.get("chunk_id") not in group or not f.get("quote") or f["quote"] not in v.pool.get(q, {}).get(f.get("chunk_id"), {}).get("text", ""):
            fail("SUM_COMPOSITION_TRACE", "Composition quote is not in candidate")
    used = {o.get("chunk_id") for o in ops} | {f.get("chunk_id") for f in fragments}
    if used != set(group) or len(set(group)) != len(group):
        fail("SUM_MINIMALITY", "Group must contain exactly operand/relation chunks")
    paths = [tuple(o.get("row_path", [])) for o in ops]
    if any(not p for p in paths) or len(set(paths)) != len(paths) or any(x != y and len(x) < len(y) and y[:len(x)] == x for x in paths for y in paths):
        fail("SUM_OVERLAP", "Repeated component or subtotal/child overlap")
    values = []
    for o in ops:
        candidate = v.pool.get(q, {}).get(o.get("chunk_id"), {})
        text = candidate.get("text", "")
        try:
            if o.get("value_origin") != "CANDIDATE" or o.get("value_source") != "text_span":
                raise ValueError("Operand must trace a frozen candidate text span")
            start, end = o["value_start"], o["value_end"]
            if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start or text[start:end] != o["raw_value"]:
                raise ValueError("Raw value span differs from candidate")
            for key in ("row_quote", "column_quote", "unit_quote", "sign_basis"):
                if not o.get(key) or o[key] not in text:
                    raise ValueError(f"Missing candidate-grounded {key}")
            if o.get("is_subtotal") is not False or o.get("row_role") != "COMPONENT":
                raise ValueError("Operand is subtotal/total or role unverified")
            row = o["row_quote"]
            row_start = text.find(row)
            if not row_start <= start < end <= row_start + len(row):
                raise ValueError("Operand not in specified source row")
            tokens = re.findall(r"\(?-?\d[\d.,]*\)?", row)
            if tokens[o["column_index"]] != o["raw_value"]:
                raise ValueError("Value belongs to another column")
            if o.get("number_format", "GROUPED_INTEGER") not in {"GROUPED_INTEGER", "DECIMAL_TEXT"}:
                raise ValueError("Numeric format must be explicit and unambiguous")
            raw = exact(o["raw_value"], grouped=o.get("number_format", "GROUPED_INTEGER") == "GROUPED_INTEGER")
            signed = exact(o["signed_value"], grouped=False)
            if raw != signed:
                raise ValueError("Sign/value changed without registered conversion")
            values.append(signed)
            if any(o.get(k) != target.get(k) for k in identity_fields):
                raise ValueError("Mixed source/scope/period/unit/scale/value basis/statement")
            meta = candidate.get("document_metadata", {})
            if candidate.get("document_id") != target.get("document_id") or any(meta.get(k) != o.get(k) for k in ("company", "scope")):
                raise ValueError("Identity does not match candidate metadata")
            if o.get("unit_quote") != target.get("unit"):
                raise ValueError("Unit quote differs from stated result unit")
            period = o.get("period", {})
            if not any(all(p.get(k) == period.get(k) for k in ("type", "start", "end", "date")) and p.get("raw_text") == o["column_quote"] for p in candidate.get("context", {}).get("evidence_periods", [])):
                raise ValueError("Period/column lacks candidate trace")
            if not proposal and o.get("independently_verified") is not True:
                raise ValueError("Complete support requires independent operand verification")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            fail("SUM_OPERAND_TRACE", str(exc))
    try:
        # Precision is exact for integers; protect against Decimal context rounding too.
        from decimal import localcontext
        with localcontext() as ctx:
            ctx.prec = max(100, sum(len(str(x)) for x in values) + 10)
            result = sum(values, Decimal(0))
        if len(values) != len(ops) or result != exact(a.get("inference_result"), grouped=False):
            raise ValueError("Exact audited sum differs from recorded result")
        expression = " + ".join(str(o["signed_value"]) for o in ops) + " = " + str(a["inference_result"])
        if a.get("instantiated_expression") != expression or a.get("rounding_policy") != "NONE":
            raise ValueError("Expression, scale or rounding policy inconsistent")
    except (ValueError, TypeError, KeyError) as exc:
        fail("SUM_COMPUTATION", str(exc))
    conflict = a.get("conflict", {})
    status = conflict.get("status")
    if status not in {"NO_CONFLICT", "VERIFIED_OCR_ERROR", "SOURCE_VALUE_CONFLICT", "UNRESOLVED_CONFLICT"}:
        fail("SUM_CONFLICT", "Conflict classification required")
    if status != "NO_CONFLICT":
        try:
            c = v.pool[q][conflict["chunk_id"]]
            if c["text"][conflict["value_start"]:conflict["value_end"]] != conflict["raw_total"] or exact(conflict["raw_total"]) == exact(a["inference_result"], grouped=False):
                raise ValueError("Direct total conflict does not trace candidate")
        except (KeyError, ValueError, TypeError) as exc:
            fail("SUM_CONFLICT_TRACE", str(exc))
        if status in {"SOURCE_VALUE_CONFLICT", "UNRESOLVED_CONFLICT"} and not proposal:
            fail("SUM_CONFLICT", "Cannot prefer SUM over unresolved/source conflict")
        if status == "VERIFIED_OCR_ERROR":
            if not conflict.get("source_verification"):
                fail("SUM_CONFLICT", "OCR classification needs verification provenance")
            if not proposal and (conflict.get("operands_independently_verified") is not True or rule.get("conflict_policy") != "ALLOW_VERIFIED_TOTAL_OCR_ONLY"):
                fail("SUM_CONFLICT", "OCR exception requires verified operands and explicit rule policy")
    # Detect unreported totals at explicitly recorded target row, if present.
    direct = a.get("direct_total_trace")
    if not direct and not a.get("direct_total_absence_basis"):
        fail("SUM_CONFLICT_TRACE", "Must record a direct-total trace or a reviewed absence basis")
    if direct:
        try:
            raw = v.pool[q][direct["chunk_id"]]["text"][direct["value_start"]:direct["value_end"]]
            if raw != direct["raw_value"] or (exact(raw) != exact(a["inference_result"], grouped=False) and status == "NO_CONFLICT"):
                raise ValueError("Direct total mismatch hidden by NO_CONFLICT")
        except (KeyError, TypeError, ValueError) as exc:
            fail("SUM_CONFLICT_TRACE", str(exc))
    if a.get("application_approval_status") != "HUMAN_APPROVED":
        v.issue("FAIL" if v.final else "HUMAN_REVIEW_REQUIRED", directory, q, u, group, "APPLICATION_PENDING", "Rule approval never approves an application")
    if not proposal and (a.get("application_approval_status") != "HUMAN_APPROVED" or rule.get("human_approval_status") != "HUMAN_APPROVED"):
        fail("SUM_APPROVAL", "New SUM support cannot be active before both approvals")
    if proposal and (v.final or a.get("application_approval_status") == "HUMAN_APPROVED"):
        fail("FINAL_PROPOSAL", "Pending proposal cannot be exported or claim approval")
    if a.get("rule_version") == "1.1" and a.get("application_approval_status") == "HUMAN_APPROVED":
        authority = getattr(v,"adjudications",None)
        approval = a.get("human_approval") or {}
        d = authority.resolve(approval.get("adjudication_ref")) if authority and isinstance(approval,dict) else None
        if not d or d.get("scope") != "INFERENCE_APPLICATION" or d.get("decision") != "APPROVE" or any(d.get("semantic_checks",{}).get(k) is not True for k in SEMANTIC_CHECKS):
            fail("SUM_SEMANTIC_APPROVAL", "Boolean composition claims do not replace a traced human decision for all six semantic checks")
        if status == "VERIFIED_OCR_ERROR":
            ocr = authority.resolve(conflict.get("ocr_adjudication_ref")) if authority else None
            if not ocr or ocr.get("scope") != "OCR_VERIFICATION" or ocr.get("decision") != "CONFIRMED" or ocr.get("finding") != "OCR_ERROR_CONFIRMED" or (ocr["target"].get("query_id"),ocr["target"].get("unit_id")) != (q,u) or conflict.get("chunk_id") not in ocr["target"].get("chunk_ids",[]):
                fail("SUM_OCR_AUTHORITY", "Technical OCR note cannot replace independent formal OCR adjudication")
