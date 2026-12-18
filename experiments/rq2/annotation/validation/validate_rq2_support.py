"""Read-only RQ2 support validator. No retrieval, annotation, or Gold approval.

Exit: 0 PASS; 1 FAIL; 2 HUMAN_REVIEW_REQUIRED; 3 WARNING.
Use --annotation-dir for shared files (--pilot-dir remains compatible).
--allow-unannotated accepts explicit empty working placeholders, never final Gold.
Human evidence is checked for presence, never authenticated or semantically proven.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from experiments.rq2.annotation.validation.rq2_sum_validation import RULE_ID as SUM_UNIT_RULE, validate_sum
from experiments.rq2.annotation.adjudication.rq2_adjudication import Adjudications

ROOT = Path(__file__).resolve().parents[4]
SUPPORT = ROOT / "data/gold/rq2/support_annotation"
FORBIDDEN = {"rank", "score", "lexical_score", "base_score", "bm25_rank", "bm25_score",
             "final_score", "relevance", "resolution_basis", "gold_answer", "gold_provenance",
             "hard_rank", "soft_rank", "method", "confidence"}
LABELS = {"FULL", "PARTIAL", "NONE", "NEEDS_REVIEW"}
TYPES = {"DIRECT_SUPPORT", "RECONSTRUCTED_SUPPORT", "DERIVED_SUPPORT", "PARTIAL_SUPPORT",
         "NONE", "NEEDS_REVIEW"}
HIDDEN_CONTEXT = {"layout_confidence", "geometry_confidence", "structure_confidence",
                  "geometry_score", "structure_score", "table_quality_score", "structured_table_validated"}
FORBIDDEN.update(HIDDEN_CONTEXT)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"Duplicate JSON key: {key}")
        out[key] = value
    return out


def load(path):
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig")
    parse = lambda s: json.loads(s, object_pairs_hook=strict_object,
                                parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))
    if path.suffix == ".jsonl":
        rows = [parse(line) for line in raw.splitlines() if line.strip()]
        if any(not isinstance(r, dict) for r in rows):
            raise ValueError("JSONL rows must be objects")
        return rows
    return parse(raw)


def leaked(obj):
    if isinstance(obj, dict):
        return any(k.lower() in FORBIDDEN or leaked(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(leaked(v) for v in obj)
    return False


def source_value(candidate, field):
    """Resolve explicit dotted field or Q001's filtered date field, no eval."""
    match = re.fullmatch(r"context\.values\[period\.date=([\d-]+)\]\.raw_value", field)
    if match:
        values = [v["raw_value"] for v in candidate.get("context", {}).get("values", [])
                  if v.get("period", {}).get("date") == match[1]]
        if len(values) != 1:
            raise ValueError("Expected exactly one date-matched source value")
        return values[0]
    value = candidate
    for part in field.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def signed_integer(raw):
    value = str(raw).strip()
    negative = value.startswith("(") and value.endswith(")")
    value = value.strip("()").replace(".", "").replace(",", "").replace(" ", "")
    if not re.fullmatch(r"-?\d+", value):
        raise ValueError("Not an unambiguous integer representation")
    return -int(value) if negative else int(value)


class Validator:
    def __init__(self, requirements, pool, rules, final=False, allow_unannotated=False):
        self.issues = []
        self.final = final
        self.allow_unannotated = allow_unannotated
        self.requirements = self.index(requirements, "query_id", "requirements")
        self.pool_rows = self.index(pool, "query_id", "pool")
        self.units = {}
        self.pool = {}
        self.rules = {}
        for rule in rules:
            key = (rule.get("rule_id"), rule.get("rule_version"))
            if not all(isinstance(k,str) and k for k in key):
                self.issue("FAIL", "rules", category="KEY_SCHEMA", message="Rule identity requires rule_id and rule_version")
                continue
            if key in self.rules:
                self.issue("FAIL", "rules", category="DUPLICATE", message="Duplicate rule_id + rule_version")
            self.rules[key] = rule
        for q, r in self.requirements.items():
            self.units[q] = self.index(r.get("required_evidence_units", []), "unit_id", "requirements")
        for q, r in self.pool_rows.items():
            candidates = r.get("candidates", [])
            self.pool[q] = self.index(candidates, "chunk_id", "pool")
            if len(candidates) != 30:
                self.issue("FAIL", "pool", q, category="POOL_SIZE", message="Expected frozen Top-30")
        for r in rules:
            required = ("rule_id", "rule_version", "inputs", "output", "expression",
                        "applicability_conditions", "failure_modes", "verification_status",
                        "human_approval_status", "source_references")
            if any(not r.get(k) for k in required):
                self.issue("FAIL", "rules", category="RULE_SCHEMA", message="Missing rule fields")
            if (r.get("rule_id"),r.get("rule_version")) == (SUM_UNIT_RULE,"1.1") and (r.get("eligible_unit_types") != ["NUMERIC_FACT"] or r.get("target_quantity_kind") != "TOTAL" or r.get("human_semantic_approval_required") is not True or r.get("usage_scope") != ["UNIT_DERIVATION"]):
                self.issue("FAIL", "rules", category="RULE_SCHEMA", message="SUM 1.1 must restrict numeric totals and require human semantic approval")
            scope = r.get("usage_scope")
            if not scope:
                self.issue("WARNING", "rules", category="LEGACY_SCOPE", message="usage_scope missing")
            elif not isinstance(scope, list) or not set(scope) <= {"UNIT_DERIVATION", "ANSWER_COMPOSITION"}:
                self.issue("FAIL", "rules", category="RULE_SCOPE", message="Invalid usage_scope")
            if r.get("human_approval_status") == "HUMAN_APPROVED" and not self.approval(r.get("human_approval")):
                self.issue("FAIL", "rules", category="APPROVAL_TRACE", message="Rule approval lacks human provenance")

    @staticmethod
    def approval(value):
        # Shape only; every claimed approval is resolved against the master below.
        return isinstance(value, dict) and (isinstance(value.get("adjudication_ref"),str) and bool(value["adjudication_ref"]) or all(value.get(k) for k in ("reviewer", "decision_source", "date")))

    def issue(self, severity, file, query=None, unit=None, chunks=None, category="SCHEMA",
              message="", remediation="Correct the record; obtain human review where required.", record=None):
        self.issues.append(dict(severity=severity, file=str(file), query_id=query, unit_id=unit,
                                record_id=record or (f"{query}:{unit}" if query and unit else query), chunk_ids=chunks or [], category=category,
                                message=message, remediation=remediation))

    def index(self, rows, key, file):
        out = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key]:
                self.issue("FAIL", file, category="KEY_SCHEMA", message=f"Invalid {key}")
                continue
            if row[key] in out:
                self.issue("FAIL", file, category="DUPLICATE", message=f"Duplicate {key}: {row[key]}")
            out[row[key]] = row
        return out

    def read(self, file, optional=False):
        if optional and not file.exists():
            return []
        try:
            return load(file)
        except (OSError, ValueError, TypeError) as exc:
            self.issue("FAIL", file, category="PARSE", message=str(exc))
            return []

    def member(self, r, file, chunk=True):
        q, u, c = r.get("query_id"), r.get("unit_id"), r.get("chunk_id")
        if u not in self.units.get(q, {}):
            self.issue("FAIL", file, q, u, category="UNIT_MEMBERSHIP", message="Unit is not frozen for this query")
        if chunk and c not in self.pool.get(q, {}):
            self.issue("FAIL", file, q, u, [c], "CANDIDATE_MEMBERSHIP", "Chunk is outside query's Top-30")

    def pilot(self, directory):
        directory = Path(directory)
        workfile = directory / "blinded_worklist.jsonl"
        reviewfile = directory / "pair_support_review.jsonl"
        draftfile = directory / "unit_support_draft.jsonl"
        work = self.read(workfile)
        reviews = self.read(reviewfile)
        drafts = self.read(draftfile)
        needs = self.read(directory / "needs_review.jsonl")
        audits = self.read(directory / "group_support_audit.jsonl", optional=True)
        old_audit = self.read(directory / "inference_audit.json", optional=True)
        if isinstance(old_audit, dict):
            audits.append(old_audit)
        elif isinstance(old_audit, list):
            audits.extend(old_audit)
        else:
            self.issue("FAIL", directory / "inference_audit.json", category="AUDIT_SCHEMA", message="Audit must be an object or application list")
        if not all(isinstance(x, list) for x in (work, reviews, drafts, needs, audits)):
            self.issue("FAIL", directory, message="Expected record lists")
            return
        workkeys, reviewkeys, draftkeys = set(), set(), set()
        by_pair = {}
        for r in work:
            key = (r.get("query_id"), (r.get("required_unit") or {}).get("unit_id") or r.get("unit_id"), r.get("chunk_id"))
            self.member(dict(r, unit_id=key[1]), workfile)
            frozen_query = self.requirements.get(key[0], {})
            for field in ("query_text", "query_type", "answer_operation"):
                if field in frozen_query and r.get(field) != frozen_query[field]:
                    self.issue("FAIL", workfile, key[0], key[1], category="QUERY_CONTENT", message=f"Frozen {field} changed")
            # Existing Q001 worklist stores the unit under required_unit.
            if r.get("required_unit"):
                expected = self.units.get(key[0], {}).get(key[1])
                if r["required_unit"] != expected:
                    self.issue("FAIL", workfile, key[0], key[1], category="UNIT_CONTENT", message="Worklist unit changed")
            if key in workkeys:
                self.issue("FAIL", workfile, key[0], key[1], category="DUPLICATE", message="Duplicate worklist pair")
            workkeys.add(key)
            if leaked(r):
                self.issue("FAIL", workfile, key[0], key[1], category="BLINDING", message="Forbidden ranking/Gold field")
            candidate = self.pool.get(key[0], {}).get(key[2], {})
            for field in ("text", "context", "document_metadata", "document_id", "source_file", "source_location", "chunk_type"):
                expected_value = candidate.get(field)
                if field == "context" and isinstance(expected_value, dict):
                    expected_value = {k: value for k, value in expected_value.items() if k not in HIDDEN_CONTEXT}
                if field in r and r[field] != expected_value:
                    self.issue("FAIL", workfile, key[0], key[1], [key[2]], "SOURCE_CHANGED", f"Candidate {field} differs")
            if not all(field in r for field in ("text", "context", "document_metadata", "document_id")):
                self.issue("FAIL", workfile, key[0], key[1], category="SOURCE_SCHEMA", message="Worklist lacks source representation")
        for r in reviews:
            self.member(r, reviewfile)
            key = (r.get("query_id"), r.get("unit_id"), r.get("chunk_id"))
            if key in reviewkeys:
                self.issue("FAIL", reviewfile, *key[:2], [key[2]], "DUPLICATE", "Duplicate pair review")
            reviewkeys.add(key)
            by_pair[key] = r
            if r.get("annotation_status") == "UNANNOTATED" and self.allow_unannotated and not self.final:
                if any(r.get(field) is not None for field in ("proposed_label", "support_type", "support_reason")):
                    self.issue("FAIL", reviewfile, *key[:2], [key[2]], "UNANNOTATED_CONTENT", "Unannotated placeholder must not claim a label or support")
                if leaked(r):
                    self.issue("FAIL", reviewfile, *key[:2], category="BLINDING", message="Forbidden placeholder fields")
                continue
            if r.get("proposed_label") not in LABELS or not r.get("support_reason"):
                self.issue("FAIL", reviewfile, *key[:2], category="LABEL_SCHEMA", message="Invalid label or missing reason")
            if r.get("support_type", "NONE") not in TYPES:
                self.issue("FAIL", reviewfile, *key[:2], category="SUPPORT_TYPE", message="Invalid support_type")
            if r.get("proposed_label") == "FULL" and r.get("support_type") not in {"DIRECT_SUPPORT", "DERIVED_SUPPORT", "RECONSTRUCTED_SUPPORT"}:
                self.issue("FAIL", reviewfile, *key[:2], category="LABEL_TYPE", message="FULL needs full support mechanism")
            if r.get("proposed_label") == "PARTIAL" and r.get("support_type") != "PARTIAL_SUPPORT":
                self.issue("FAIL", reviewfile, *key[:2], category="LABEL_TYPE", message="PARTIAL must remain pair-level PARTIAL_SUPPORT")
            if leaked({k: value for k, value in r.items() if k != "review_history"}):
                self.issue("FAIL", reviewfile, *key[:2], category="BLINDING", message="Forbidden active review fields")
            if r.get("proposed_label") == "PARTIAL" and any(not r.get(k) for k in ("provided_information", "missing_information", "partial_reason")):
                self.issue("FAIL", reviewfile, *key[:2], category="PARTIAL_FIELDS", message="PARTIAL lacks provided/missing/reason")
            for c in r.get("potential_joint_with", []):
                if c not in self.pool.get(key[0], {}):
                    self.issue("FAIL", reviewfile, *key[:2], [c], "CANDIDATE_MEMBERSHIP", "Partial partner outside pool")
            if self.final and (r.get("annotation_status") != "HUMAN_APPROVED" or not self.approval(r.get("human_approval"))):
                self.issue("FAIL", reviewfile, *key[:2], category="FINAL_APPROVAL", message="Final pair lacks recorded human approval")
            elif r.get("annotation_status") == "HUMAN_APPROVED" and not self.approval(r.get("human_approval")):
                self.issue("FAIL", reviewfile, *key[:2], category="APPROVAL_TRACE", message="Claimed approval has no provenance")
        if reviewkeys != workkeys:
            self.issue("FAIL", directory, category="WORK_REVIEW_SCOPE", message="Worklist and reviews must have identical unit×candidate keys")
        need_ids = self.index(needs, "review_id", directory / "needs_review.jsonl")
        self.adjudications = Adjudications(self, directory, needs, reviews, drafts, audits, self.rules)
        for extra in needs + audits:
            self.member(extra, directory, chunk=False)
            if extra.get("rule_id") == SUM_UNIT_RULE and leaked(extra):
                self.issue("FAIL", directory, extra.get("query_id"), extra.get("unit_id"), category="BLINDING", message="Forbidden ranking/answer fields in SUM application/review")
            for c in extra.get("chunk_ids", extra.get("proposed_joint_set", [])):
                if c not in self.pool.get(extra.get("query_id"), {}):
                    self.issue("FAIL", directory, extra.get("query_id"), extra.get("unit_id"), [c],
                               "CANDIDATE_MEMBERSHIP", "Review/audit chunk outside query Top-30")
        application_ids = [a.get("inference_application_id") for a in audits if a.get("inference_application_id")]
        if len(application_ids) != len(set(application_ids)):
            self.issue("FAIL", directory, category="APPLICATION_ID", message="Duplicate application ID")
        app_map = {a.get("inference_application_id"):a for a in audits if a.get("inference_application_id")}
        for n in needs:
            if n.get("rule_id") == SUM_UNIT_RULE:
                a = app_map.get(n.get("inference_application_id"), {})
                if (a.get("query_id"), a.get("unit_id")) != (n.get("query_id"), n.get("unit_id")):
                    self.issue("FAIL", directory, n.get("query_id"), n.get("unit_id"), category="APPLICATION_ORPHAN", message="SUM issue references missing/wrong-unit application")
        for p in reviews:
            for aid in p.get("proposed_inference_application_ids", []):
                a = app_map.get(aid, {})
                if (a.get("query_id"), a.get("unit_id")) != (p.get("query_id"), p.get("unit_id")) or p.get("chunk_id") not in a.get("chunk_ids", []):
                    self.issue("FAIL", directory, p.get("query_id"), p.get("unit_id"), category="APPLICATION_ORPHAN", message="Pair proposal references missing/wrong application")
        for a in audits:
            if a.get("rule_id") != SUM_UNIT_RULE:
                continue
            q, u = a.get("query_id"), a.get("unit_id")
            group = a.get("proposed_joint_set", a.get("chunk_ids", []))
            if a.get("proposal_only") is True:
                self.audit(a, directory, group)
                unit = next((d for d in drafts if (d.get("query_id"), d.get("unit_id")) == (q, u)), {})
                if any(set(s) == set(group) for s in unit.get("support_sets", [])):
                    self.issue("FAIL", directory, q, u, group, "PROPOSAL_ACTIVE", "Pending proposal belongs only in audit, not active support sets")
            elif not any((d.get("query_id"), d.get("unit_id")) == (q, u) and group in d.get("support_sets", []) for d in drafts):
                self.issue("FAIL", directory, q, u, group, "APPLICATION_ORPHAN", "Non-proposal application has no support set")
            unit = next((d for d in drafts if (d.get("query_id"), d.get("unit_id")) == (q, u)), {})
            if a.get("application_approval_status") != "HUMAN_APPROVED":
                ids = a.get("pending_review_ids", [])
                if not ids or any(rid not in need_ids or rid not in unit.get("pending_review_ids", []) or (need_ids[rid].get("query_id"), need_ids[rid].get("unit_id")) != (q, u) for rid in ids):
                    self.issue("FAIL", directory, q, u, group, "APPLICATION_PENDING_LINK", "Proposal must link existing issues and unit pending IDs")
        for d in drafts:
            q, u = d.get("query_id"), d.get("unit_id")
            self.member(d, draftfile, chunk=False)
            if (q, u) in draftkeys:
                self.issue("FAIL", draftfile, q, u, category="DUPLICATE", message="Duplicate unit draft")
            draftkeys.add((q, u))
            expected = {(q, u, c) for c in self.pool.get(q, {})}
            actual = {key for key in reviewkeys if key[:2] == (q, u)}
            if actual != expected:
                self.issue("FAIL", reviewfile, q, u, category="REVIEW_COMPLETENESS", message="Protocol requires all 30 reviews per unit")
            if d.get("annotation_status") == "UNANNOTATED" and self.allow_unannotated and not self.final:
                if d.get("support_sets") is not None or d.get("support_sets_complete") is not False or d.get("pending_review_ids"):
                    self.issue("FAIL", draftfile, q, u, category="UNANNOTATED_CONTENT", message="Unannotated unit needs null sets, incomplete status and no invented escalation")
                self.issue("HUMAN_REVIEW_REQUIRED", draftfile, q, u, category="UNANNOTATED", message="Annotation has not been performed; placeholder is not no-support Gold")
                continue
            if any(r.get("annotation_status") == "UNANNOTATED" for identity, r in by_pair.items() if identity[:2] == (q, u)):
                self.issue("FAIL", draftfile, q, u, category="INCOMPLETE_PAIR_ANNOTATION", message="An annotated unit cannot contain unannotated pairs")
            sets = d.get("support_sets")
            if not isinstance(sets, list):
                self.issue("FAIL", draftfile, q, u, message="support_sets must be a list")
                continue
            valid = []
            for group in sets:
                if not isinstance(group, list) or not group or any(not isinstance(c, str) for c in group):
                    self.issue("FAIL", draftfile, q, u, category="EMPTY_SET", message="Support group must be nonempty string list")
                    continue
                if len(set(group)) != len(group):
                    self.issue("FAIL", draftfile, q, u, group, "DUPLICATE_CHUNK", "Chunk repeated inside group")
                if any(c not in self.pool.get(q, {}) for c in group):
                    self.issue("FAIL", draftfile, q, u, group, "CANDIDATE_MEMBERSHIP", "Support set outside Top-30")
                normalized = frozenset(group)
                if normalized in valid:
                    self.issue("FAIL", draftfile, q, u, group, "DUPLICATE_SET", "Same set, possibly reordered")
                valid.append(normalized)
                pair = by_pair.get((q, u, group[0]), {})
                if len(group) == 1 and pair.get("proposed_label") != "FULL":
                    self.issue("FAIL", draftfile, q, u, group, "SINGLETON_LABEL", "Singleton must be FULL in pair review")
                matching = [a for a in audits if a.get("query_id") == q and a.get("unit_id") == u
                            and a.get("proposal_only") is not True
                            and set(a.get("proposed_joint_set", a.get("chunk_ids", []))) == set(group)]
                derived_singleton = len(group) == 1 and pair.get("support_type") == "DERIVED_SUPPORT"
                if len(group) > 1 or derived_singleton:
                    if len(matching) != 1:
                        self.issue("FAIL", draftfile, q, u, group, "GROUP_AUDIT", "Exactly one group audit required")
                    else:
                        self.audit(matching[0], directory, group)
                        a = matching[0]
                        if a.get("application_approval_status") != "HUMAN_APPROVED":
                            aid = a.get("review_id")
                            if not aid or aid not in d.get("pending_review_ids", []) or aid not in need_ids:
                                self.issue("FAIL", draftfile, q, u, group, "GROUP_PENDING_LINK", "Unapproved group must link a pending review")
            if any(a < b for a in valid for b in valid):
                self.issue("FAIL", draftfile, q, u, category="NON_MINIMAL", message="Strict superset of proposed sufficient set")
            for key, pair in by_pair.items():
                if key[:2] == (q, u) and pair.get("proposed_label") == "FULL" and frozenset([key[2]]) not in valid:
                    self.issue("FAIL", draftfile, q, u, [key[2]], "MISSING_SINGLETON", "FULL singleton omitted from draft")
            pending = d.get("pending_review_ids", [])
            for review_id in pending:
                if review_id not in need_ids or (need_ids[review_id].get("query_id"), need_ids[review_id].get("unit_id")) != (q, u):
                    self.issue("FAIL", draftfile, q, u, category="PENDING_LINK", message="Pending review missing or wrong unit")
            if pending or any(r.get("proposed_label") == "NEEDS_REVIEW" for key, r in by_pair.items() if key[:2] == (q, u)):
                if d.get("annotation_status") != "PENDING_HUMAN_REVIEW" or d.get("support_sets_complete") is not False:
                    self.issue("FAIL", draftfile, q, u, category="PENDING_STATUS", message="Unresolved draft must stay pending/incomplete")
            approved = d.get("annotation_status") == "HUMAN_APPROVED"
            if d.get("annotation_status") not in {"PENDING_HUMAN_REVIEW", "HUMAN_APPROVED"}:
                self.issue("FAIL", draftfile, q, u, category="STATUS_SCHEMA", message="Draft status must be explicit pending or traced approval")
            if approved and (not self.approval(d.get("human_approval")) or d.get("support_sets_complete") is not True):
                self.issue("FAIL", draftfile, q, u, category="APPROVAL_TRACE", message="Approved unit needs human evidence and completed alternatives")
            if self.final and (not approved or pending):
                self.issue("FAIL", draftfile, q, u, category="FINAL_APPROVAL", message="Unit not ready for final Gold")
            if not approved:
                self.issue("HUMAN_REVIEW_REQUIRED", draftfile, q, u, category="SEMANTICS",
                           message="Fact support, narrative completeness, relations and alternative sets await human approval")
        covered_queries = {q for q, _ in draftkeys}
        required_keys = {(q, u) for q in covered_queries for u in self.units.get(q, {})}
        if draftkeys != required_keys or {(q, u) for q, u, _ in reviewkeys} != draftkeys:
            self.issue("FAIL", directory, category="UNIT_COMPLETENESS", message="Pilot must include all frozen units of its queries")
        if not drafts:
            self.issue("FAIL", directory, category="EMPTY_PILOT", message="No unit drafts")

    def audit(self, a, directory, group):
        q, u = a.get("query_id"), a.get("unit_id")
        if a.get("support_type") not in {"DERIVED_SUPPORT", "RECONSTRUCTED_SUPPORT"}:
            self.issue("FAIL", directory, q, u, group, "GROUP_TYPE", "Joint type missing/invalid")
            return
        if not a.get("checks") or any(value is False for value in a.get("checks", {}).values()):
            self.issue("FAIL", directory, q, u, group, "APPLICABILITY", "Missing/failed group conditions")
        if self.final and (a.get("application_approval_status") != "HUMAN_APPROVED" or not self.approval(a.get("human_approval"))):
            self.issue("FAIL", directory, q, u, group, "FINAL_APPLICATION", "Group application not human-approved")
        if a.get("application_approval_status") == "HUMAN_APPROVED" and not self.approval(a.get("human_approval")):
            self.issue("FAIL", directory, q, u, group, "APPROVAL_TRACE", "Claimed group approval lacks human provenance")
        if a["support_type"] == "RECONSTRUCTED_SUPPORT":
            if not a.get("source_fragments") or not a.get("relation_basis"):
                self.issue("FAIL", directory, q, u, group, "RECONSTRUCTION_TRACE", "Fragments and source relation required")
            for fragment in a.get("source_fragments", []):
                c = fragment.get("chunk_id")
                if c not in group or fragment.get("quote", "") not in self.pool.get(q, {}).get(c, {}).get("text", "") or not fragment.get("quote"):
                    self.issue("FAIL", directory, q, u, [c], "FRAGMENT_TRACE", "Quote not found in group candidate")
            sources = [self.pool.get(q, {}).get(c, {}) for c in group]
            if len({c.get("document_id") for c in sources}) != 1:
                self.issue("FAIL", directory, q, u, group, "SOURCE_COMPATIBILITY", "Reconstruction across documents requires a separate reviewed protocol")
            return
        rule = self.rules.get((a.get("rule_id"), a.get("rule_version")), {})
        if not rule or rule.get("rule_version") != a.get("rule_version"):
            self.issue("FAIL", directory, q, u, group, "RULE_REFERENCE", "Unknown rule/version")
        if "UNIT_DERIVATION" not in rule.get("usage_scope", []):
            self.issue("FAIL", directory, q, u, group, "RULE_SCOPE", "Rule not proposed for unit derivation")
        if rule.get("human_approval_status") != "HUMAN_APPROVED":
            self.issue("FAIL" if self.final else "HUMAN_REVIEW_REQUIRED", directory, q, u, group,
                       "RULE_PENDING", "Rule awaits explicit human approval")
        if a.get("rule_id") == SUM_UNIT_RULE:
            validate_sum(self, a, directory, group, rule)
            return
        operands = a.get("operands", [])
        if not operands or {o.get("chunk_id") for o in operands} != set(group):
            self.issue("FAIL", directory, q, u, group, "OPERAND_SCOPE", "Operands must trace every group candidate")
        for o in operands:
            c = o.get("chunk_id")
            candidate = self.pool.get(q, {}).get(c, {})
            try:
                raw = source_value(candidate, o["value_source"])
                if raw != o["raw_value"] or signed_integer(raw) != o["signed_value"]:
                    raise ValueError("Raw/signed operand differs from candidate")
                if o.get("code") and o["code"] != candidate.get("context", {}).get("code"):
                    raise ValueError("Code differs from candidate")
                if o.get("date"):
                    date_selector = re.fullmatch(r"context\.values\[period\.date=([\d-]+)\]\.raw_value", o["value_source"])
                    if not date_selector or date_selector[1] != o["date"]:
                        raise ValueError("Operand date must match its explicit source selector")
                if o.get("unit") != candidate.get("context", {}).get("unit") or o.get("scale") != 1:
                    raise ValueError("Unit/scale requires an explicit conversion audit")
            except (KeyError, IndexError, ValueError, TypeError) as exc:
                self.issue("FAIL", directory, q, u, [c], "OPERAND_TRACE", str(exc))
        if rule.get("rule_id") == "INVENTORY_NET_FROM_GROSS_AND_ALLOWANCE" and len(operands) == 2:
            if {o.get("code") for o in operands} != {"141", "142"}:
                self.issue("FAIL", directory, q, u, group, "OPERAND_ROLE", "Inventory requires codes 141 and 142")
            if any(o.get("signed_value", 0) > 0 for o in operands if o.get("code") == "142"):
                self.issue("FAIL", directory, q, u, group, "OPERAND_SIGN", "Allowance must be signed nonpositive")
            source_candidates = [self.pool.get(q, {}).get(o.get("chunk_id"), {}) for o in operands]
            identity = [(c.get("document_id"), c.get("document_metadata", {}).get("company"),
                         c.get("document_metadata", {}).get("reporting_period"), c.get("document_metadata", {}).get("scope"),
                         c.get("context", {}).get("statement_type"), c.get("context", {}).get("table_title")) for c in source_candidates]
            if len(set(identity)) != 1 or len({o.get("date") for o in operands}) != 1 or len({(o.get("unit"), o.get("scale")) for o in operands}) != 1:
                self.issue("FAIL", directory, q, u, group, "SOURCE_COMPATIBILITY", "Inventory operand source/date/scope/unit differs")
            if sum(o.get("signed_value", 0) for o in operands) != a.get("inference_result"):
                self.issue("FAIL", directory, q, u, group, "ARITHMETIC", "Instantiated inventory sum differs")

    def report(self):
        counts = Counter(i["severity"] for i in self.issues)
        status = next((s for s in ("FAIL", "HUMAN_REVIEW_REQUIRED", "WARNING") if counts[s]), "PASS")
        return dict(status=status, machine_status="FAIL" if counts["FAIL"] else "PASS",
                    semantic_status="HUMAN_REVIEW_REQUIRED" if counts["HUMAN_REVIEW_REQUIRED"] else "RECORDED_APPROVAL_ONLY_NOT_INDEPENDENT_PROOF",
                    counts=dict(counts), issues=self.issues,
                    limits=["Cannot authenticate human approval or detect undisclosed ranking/answer exposure.",
                            "Set containment is not semantic minimality or exhaustive alternative discovery.",
                            "Source tracing does not certify OCR, narrative entailment or financial applicability."])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--annotation-dir", "--pilot-dir", dest="pilot_dir", type=Path, action="append", required=True)
    p.add_argument("--requirements", type=Path, default=ROOT / "data/gold/rq2/query_requirements.jsonl")
    p.add_argument("--pool", type=Path, default=ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl")
    p.add_argument("--rules", type=Path, default=SUPPORT / "inference_rules.jsonl")
    p.add_argument("--protected-manifest", type=Path)
    p.add_argument("--final", action="store_true")
    p.add_argument("--allow-unannotated", action="store_true")
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    if args.final and args.allow_unannotated:
        p.error("--allow-unannotated cannot be combined with --final")
    inputs = [args.requirements, args.pool, args.rules]
    for directory in args.pilot_dir:
        inputs.extend(directory.glob("*.json*"))
    before = {str(path.resolve()): sha(path) for path in inputs if path.is_file()}
    try:
        v = Validator(load(args.requirements), load(args.pool), load(args.rules), args.final, args.allow_unannotated)
        if args.protected_manifest:
            for entry in load(args.protected_manifest):
                path = ROOT / entry["path"]
                if not path.is_file() or sha(path) != entry["sha256"]:
                    v.issue("FAIL", path, category="FROZEN_CHANGED", message="Protected file hash differs")
        else:
            v.issue("WARNING", "inputs", category="NO_FROZEN_BASELINE", message="No protected hash manifest supplied; only within-run preservation checked")
        for directory in args.pilot_dir:
            v.pilot(directory)
        result = v.report()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result = dict(status="FAIL", machine_status="FAIL", issues=[dict(severity="FAIL", file="inputs", query_id=None,
                      unit_id=None, record_id=None, chunk_ids=[], category="INPUT_SCHEMA", message=str(exc), remediation="Repair input schema")])
    result["input_hashes"] = before
    result["inputs_unchanged_during_validation"] = all(Path(path).is_file() and sha(path) == digest for path, digest in before.items())
    if not result["inputs_unchanged_during_validation"]:
        result["status"] = result["machine_status"] = "FAIL"
    if args.report:
        if args.report.resolve().exists() or str(args.report.resolve()) in before:
            p.error("Report must be a new path, never overwrite inputs or past reports")
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result.get(k) for k in ("status", "machine_status", "semantic_status", "counts", "inputs_unchanged_during_validation")}, ensure_ascii=False))
    return {"PASS": 0, "FAIL": 1, "HUMAN_REVIEW_REQUIRED": 2, "WARNING": 3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
