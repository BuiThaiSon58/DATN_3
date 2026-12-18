"""Read-only validation of decisions entered in needs_review, never decision creation."""
from datetime import date

SCOPES = {"OCR_VERIFICATION", "RULE_APPROVAL", "INFERENCE_APPLICATION", "PAIR_SUPPORT", "SUPPORT_SET", "UNIT_FINAL_APPROVAL"}
OCR_FINDINGS = {"OCR_ERROR_CONFIRMED", "OCR_VALUE_VERIFIED"}
SEMANTIC_CHECKS = ("target_matches_required_unit", "closed_complete_composition", "no_overlap",
                   "independent_relation_basis", "no_answer_selection", "source_conflict_resolved")


def target_key(scope, target):
    """Review ID locates the decision; object identity is independent of that ID."""
    if scope == "RULE_APPROVAL":
        return scope, target.get("rule_id"), target.get("rule_version")
    if scope == "INFERENCE_APPLICATION":
        return scope, target.get("inference_application_id")
    return scope, target.get("query_id"), target.get("unit_id"), target.get("chunk_id"), tuple(sorted(target.get("chunk_ids", [])))


class Adjudications:
    def __init__(self, v, directory, needs, pairs, units, audits, rules):
        self.v, self.directory = v, directory
        self.by_id, self.effective = {}, {}
        self.audit_map = {a.get("inference_application_id", a.get("review_id")):a for a in audits}
        self.unit_map = {(u.get("query_id"),u.get("unit_id")):u for u in units}
        self.pair_map = {(p.get("query_id"),p.get("unit_id"),p.get("chunk_id")):p for p in pairs}
        self.rule_map = rules
        for record in needs + pairs + units + audits + list(rules.values()):
            if record.get("human_decision") is not None and not isinstance(record["human_decision"], str):
                self.fail("HUMAN_DECISION_SCHEMA", record, "human_decision must remain string or null")
            if record not in needs and record.get("human_adjudication") is not None:
                self.fail("ADJUDICATION_LOCATION", record, "Only needs_review is authoritative; other objects use references")
        for issue in needs:
            history = issue.get("human_adjudication_history", [])
            current = issue.get("human_adjudication")
            if not isinstance(history, list):
                self.fail("ADJUDICATION_HISTORY", issue, "Decision history must be a list of previous decisions")
                history = []
            if history and current is None:
                self.fail("ADJUDICATION_HISTORY", issue, "Do not remove the current decision; append a DEFER/REJECT revision")
            prior = None
            for d in history + ([current] if current is not None else []):
                valid = self.validate(d, issue)
                if not isinstance(d, dict):
                    continue
                aid = d.get("adjudication_id")
                if prior and d.get("supersedes_adjudication_id") != prior:
                    self.fail("ADJUDICATION_HISTORY", issue, "Revision must reference the preceding decision ID")
                elif not prior and d.get("supersedes_adjudication_id"):
                    self.fail("ADJUDICATION_HISTORY", issue, "First decision cannot reference missing history")
                prior = aid
                if aid in self.by_id:
                    self.fail("ADJUDICATION_ID", issue, "Duplicate decision ID")
                    valid = False
                if valid:
                    self.by_id[aid] = d
                    key = target_key(d["scope"], d["target"])
                    existing = self.effective.get(key)
                    if existing and existing["target"]["review_id"] != issue["review_id"]:
                        self.fail("ADJUDICATION_CONFLICT", issue, "Competing authoritative issues for same object; consolidate history explicitly")
                    self.effective[key] = d
            if isinstance(current, dict) and current.get("decision") == "DEFER" and issue.get("status") in {"CLOSED", "RESOLVED", "HUMAN_APPROVED", "APPROVED", "REJECTED", "CONFIRMED"}:
                self.fail("DEFER_CLOSED", issue, "DEFER must not close an issue")
        for rule in rules.values():
            self.approval(rule, "RULE_APPROVAL", rule.get("human_approval_status"),
                dict(rule_id=rule.get("rule_id"), rule_version=rule.get("rule_version")))
        for a in audits:
            self.approval(a, "INFERENCE_APPLICATION", a.get("application_approval_status"),
                dict(inference_application_id=a.get("inference_application_id",a.get("review_id"))))
        for p in pairs:
            self.approval(p, "PAIR_SUPPORT", p.get("annotation_status"),
                {k:p.get(k) for k in ("query_id", "unit_id", "chunk_id")})
        for u in units:
            self.approval(u, "UNIT_FINAL_APPROVAL", u.get("annotation_status"),
                {k:u.get(k) for k in ("query_id", "unit_id")})

    def fail(self, code, record, message):
        self.v.issue("FAIL", self.directory, record.get("query_id"),record.get("unit_id"),
                     category=code, message=message, record=record.get("review_id"))

    def validate(self, d, issue):
        if not isinstance(d, dict):
            self.fail("ADJUDICATION_SCHEMA", issue, "human_adjudication must be object or null")
            return False
        required = ("adjudication_id", "scope", "decision", "reason", "reviewer", "date", "decision_source")
        if any(not isinstance(d.get(k),str) or not d[k].strip() for k in required):
            self.fail("ADJUDICATION_PROVENANCE", issue, "Missing decision ID/scope/decision/reason/reviewer/date/source")
            return False
        try:
            if date.fromisoformat(d["date"]).isoformat() != d["date"]:
                raise ValueError("Date must be YYYY-MM-DD")
        except ValueError:
            self.fail("ADJUDICATION_DATE", issue, "Date must be a real YYYY-MM-DD date")
            return False
        scope, decision, finding = d["scope"], d["decision"], d.get("finding")
        allowed = {"CONFIRMED","DEFER"} if scope == "OCR_VERIFICATION" else {"APPROVE","REJECT","DEFER"}
        if scope not in SCOPES or decision not in allowed:
            self.fail("ADJUDICATION_ENUM", issue, "Scope and decision are incompatible")
            return False
        if issue.get("adjudication_scope") and scope != issue["adjudication_scope"]:
            self.fail("ADJUDICATION_SCOPE", issue, "Decision cannot change the issue's explicitly scoped subject")
            return False
        if issue.get("category") == "OCR_VALUE_VERIFICATION" and scope != "OCR_VERIFICATION":
            self.fail("ADJUDICATION_SCOPE", issue, "OCR issue cannot approve rule, pair or inference")
            return False
        if (finding is not None and not isinstance(finding,str)) or (scope == "OCR_VERIFICATION" and decision == "CONFIRMED" and finding not in OCR_FINDINGS) or (decision == "DEFER" and finding is not None) or (scope != "OCR_VERIFICATION" and finding in OCR_FINDINGS):
            self.fail("ADJUDICATION_FINDING", issue, "Finding does not match scope/decision")
            return False
        target = d.get("target")
        if not isinstance(target,dict) or target.get("review_id") != issue.get("review_id"):
            self.fail("ADJUDICATION_TARGET", issue, "Decision must reference its master review_id")
            return False
        q, u = issue.get("query_id"), issue.get("unit_id")
        keys = ("rule_id","rule_version") if scope == "RULE_APPROVAL" else ("inference_application_id",) if scope == "INFERENCE_APPLICATION" else ("query_id","unit_id","chunk_id") if scope == "PAIR_SUPPORT" else ("query_id","unit_id")
        if any(not isinstance(target.get(k),str) or not target[k].strip() for k in keys):
            self.fail("ADJUDICATION_TARGET", issue, "Target identifier fields must be nonempty strings")
            return False
        valid = True
        if scope == "RULE_APPROVAL":
            rule = self.rule_map.get((target.get("rule_id"),target.get("rule_version")))
            valid = bool(rule) and (not issue.get("rule_id") or issue["rule_id"] == target.get("rule_id")) and (not issue.get("rule_version") or issue["rule_version"] == target.get("rule_version"))
            if rule and target.get("rule_id") == "SUM_COMPONENTS_TO_UNIT_TOTAL" and target.get("rule_version") == "1.1":
                valid = valid and target.get("conflict_policy") == rule.get("conflict_policy")
            if rule and decision == "APPROVE" and (rule.get("blockers") or rule.get("conflict_status") in {"UNRESOLVED_CONFLICT","SOURCE_VALUE_CONFLICT"}):
                self.fail("ADJUDICATION_UNRESOLVED",issue,"Rule policy still has unresolved blockers/conflict")
                valid = False
        elif scope == "INFERENCE_APPLICATION":
            app = self.audit_map.get(target.get("inference_application_id"), {})
            valid = bool(app) and (app.get("query_id"),app.get("unit_id")) == (q,u)
            if issue.get("inference_application_id"):
                valid = valid and issue["inference_application_id"] == target.get("inference_application_id")
            if app.get("rule_id"):
                valid = valid and target.get("rule_id") == app["rule_id"] and target.get("rule_version") == app.get("rule_version")
            if decision == "APPROVE" and app.get("conflict",{}).get("status") in {"SOURCE_VALUE_CONFLICT","UNRESOLVED_CONFLICT"}:
                self.fail("ADJUDICATION_UNRESOLVED", issue, "Cannot approve application with unresolved/source conflict")
                valid = False
            if decision == "APPROVE" and app.get("rule_id") == "SUM_COMPONENTS_TO_UNIT_TOTAL" and app.get("rule_version") == "1.1":
                semantic = d.get("semantic_checks")
                conditions = app.get("applicability_audit",{})
                comp = app.get("composition",{})
                if not isinstance(semantic,dict) or any(semantic.get(k) is not True for k in SEMANTIC_CHECKS) or any(comp.get(k) is not True for k in ("closed_list","complete","non_overlapping","no_missing_rows","semantic_minimality")) or len(conditions) != 12 or any(c.get("status") != "VERIFIED" for c in conditions.values()):
                    self.fail("ADJUDICATION_INCOMPLETE",issue,"A complete human semantic record and verified conditions are required, not just complete=true")
                    valid = False
        else:
            valid = (target.get("query_id"),target.get("unit_id")) == (q,u) and u in self.v.units.get(q,{})
            if scope == "PAIR_SUPPORT":
                valid = valid and (q,u,target.get("chunk_id")) in self.pair_map
                if issue.get("chunk_ids"):
                    valid = valid and target.get("chunk_id") in issue["chunk_ids"]
            elif scope in {"OCR_VERIFICATION","SUPPORT_SET"}:
                chunks = target.get("chunk_ids")
                valid = valid and isinstance(chunks,list) and bool(chunks) and all(isinstance(c,str) and c in self.v.pool.get(q,{}) for c in chunks) and len(set(chunks)) == len(chunks)
                if valid and issue.get("chunk_ids"):
                    valid = set(chunks) <= set(issue["chunk_ids"])
                if valid and scope == "SUPPORT_SET":
                    groups = list(self.unit_map.get((q,u),{}).get("support_sets",[]) or [])
                    groups += [a.get("proposed_joint_set",a.get("chunk_ids",[])) for a in self.audit_map.values() if (a.get("query_id"),a.get("unit_id")) == (q,u)]
                    valid = any(set(g) == set(chunks) for g in groups)
            elif scope == "UNIT_FINAL_APPROVAL":
                valid = valid and (q,u) in self.unit_map
        if not valid:
            self.fail("ADJUDICATION_TARGET", issue, "Decision points to missing, wrong-unit or wrong-version object")
        return valid

    def resolve(self, ref):
        d = self.by_id.get(ref) if isinstance(ref,str) else None
        return d if d and self.effective.get(target_key(d["scope"],d["target"])) is d else None

    def approval(self, record, scope, status, target):
        approval = record.get("human_approval")
        if status != "HUMAN_APPROVED" and approval is None:
            return None
        decision = self.resolve(approval.get("adjudication_ref")) if isinstance(approval,dict) else None
        if not decision or decision["scope"] != scope or decision["decision"] != "APPROVE" or target_key(scope,decision["target"]) != target_key(scope,target):
            self.fail("APPROVAL_AUTHORITY", record, "Approval must reference effective APPROVE for the exact object, scope and version")
            return None
        if status != "HUMAN_APPROVED":
            self.fail("APPROVAL_SYNC", record, "Approval projection conflicts with object status")
        if any(k in approval and approval[k] != decision[k] for k in ("reviewer","date","decision_source","reason")):
            self.fail("APPROVAL_SYNC", record, "Legacy approval metadata differs from authoritative decision")
        if record.get("blockers") or record.get("conflict",{}).get("status") in {"SOURCE_VALUE_CONFLICT","UNRESOLVED_CONFLICT"}:
            self.fail("APPROVAL_UNRESOLVED", record, "Approved object still has unresolved conflicts/blockers")
        return decision
