"""Formal decision fixtures only; no real reviewer or approval is created."""
import copy
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import tests.rq2.test_rq2_sum_validation as sums
from experiments.rq2.annotation.adjudication.rq2_adjudication import SEMANTIC_CHECKS


class AdjudicationTests(unittest.TestCase):
    def setUp(self):
        self.s = sums.SumTests("test_singleton_and_direct_alternative")
        self.s.setUp()
        self.addCleanup(self.s.doCleanups)
        self.f, self.a = self.s.f, self.s.a

    def check(self, category=None, final=False):
        return self.s.check(category, final)

    def issue(self, review_id="APP"):
        return next(n for n in self.f.needs if n["review_id"] == review_id)

    def test_null_notes_and_pending_decision(self):
        self.s.make_proposal()
        self.issue()["human_decision"] = None
        self.issue()["human_adjudication"] = None
        self.check()

    def test_string_note_not_approval(self):
        self.s.make_proposal()
        self.issue()["human_decision"] = "Tôi chỉ xác minh số PDF, chưa duyệt hỗ trợ."
        self.check()
        self.assertEqual(self.a["application_approval_status"], "PENDING_HUMAN_REVIEW")

    def test_object_note_rejected(self):
        self.issue()["human_decision"] = {"decision":"APPROVE"}
        self.check("HUMAN_DECISION_SCHEMA")

    def test_non_object_adjudication(self):
        self.issue()["human_adjudication"] = "APPROVE"
        self.check("ADJUDICATION_SCHEMA")

    def test_ocr_confirmed_requires_finding(self):
        self.s.make_ocr_conflict()
        self.issue("OCR")["human_adjudication"]["finding"] = None
        self.check("ADJUDICATION_FINDING")

    def test_ocr_confirmed_structurally_valid(self):
        self.s.make_ocr_conflict()
        self.check()

    def test_ocr_value_verified_not_error_exception(self):
        self.s.make_ocr_conflict()
        self.issue("OCR")["human_adjudication"]["finding"] = "OCR_VALUE_VERIFIED"
        self.check("SUM_OCR_AUTHORITY")

    def test_rule_approve_structurally_valid(self):
        self.check()

    def test_defer_keeps_application_pending(self):
        self.s.make_proposal()
        self.f.authorize(self.a,"INFERENCE_APPLICATION",dict(inference_application_id="APP",rule_id=self.a["rule_id"],rule_version="1.1"),"DEFER_APP")
        n = self.issue("DEFER_APP")
        n.update(status="NEEDS_HUMAN_ADJUDICATION")
        n["human_adjudication"].update(decision="DEFER",finding=None)
        self.a["human_approval"] = None
        self.check()
        self.assertEqual(self.a["application_approval_status"],"PENDING_HUMAN_REVIEW")

    def test_defer_does_not_close_issue(self):
        n = self.issue()
        n["human_adjudication"].update(decision="DEFER",finding=None)
        self.check("DEFER_CLOSED")

    def test_missing_provenance(self):
        d = self.issue()["human_adjudication"]
        for field in ("reviewer","date","decision_source","reason","adjudication_id"):
            with self.subTest(field=field):
                old = d.pop(field)
                self.check("ADJUDICATION_PROVENANCE")
                d[field] = old

    def test_invalid_calendar_date(self):
        self.issue()["human_adjudication"]["date"] = "2026-02-30"
        self.check("ADJUDICATION_DATE")

    def test_unpadded_date(self):
        self.issue()["human_adjudication"]["date"] = "2026-1-01"
        self.check("ADJUDICATION_DATE")

    def test_conflicting_approval_metadata(self):
        self.a["human_approval"]["reviewer"] = "NOT_THE_AUTHORITATIVE_REVIEWER"
        self.check("APPROVAL_SYNC")

    def test_approved_without_formal_decision(self):
        self.issue()["human_adjudication"] = None
        self.a["human_approval"] = self.s.approval
        self.check("APPROVAL_AUTHORITY")

    def test_reject_cannot_project_approve(self):
        self.issue()["human_adjudication"].update(decision="REJECT")
        self.check("APPROVAL_AUTHORITY")

    def test_ocr_cannot_approve_rule(self):
        self.issue("RULE")["human_adjudication"].update(decision="CONFIRMED",finding="OCR_ERROR_CONFIRMED")
        self.check("ADJUDICATION_ENUM")

    def test_approve_not_ocr_decision(self):
        self.s.make_ocr_conflict()
        self.issue("OCR")["human_adjudication"]["decision"] = "APPROVE"
        self.check("ADJUDICATION_ENUM")

    def test_wrong_finding_for_application(self):
        self.issue()["human_adjudication"]["finding"] = "OCR_ERROR_CONFIRMED"
        self.check("ADJUDICATION_FINDING")

    def test_defer_cannot_claim_confirmed_finding(self):
        self.issue()["human_adjudication"].update(decision="DEFER",finding="OCR_ERROR_CONFIRMED")
        self.check("ADJUDICATION_FINDING")

    def test_unknown_scope(self):
        self.issue()["human_adjudication"]["scope"] = "ARBITRARY_SCOPE"
        self.check("ADJUDICATION_ENUM")

    def test_scope_bound_to_explicit_issue(self):
        self.issue()["adjudication_scope"] = "OCR_VERIFICATION"
        self.check("ADJUDICATION_SCOPE")

    def test_wrong_review_target(self):
        self.issue()["human_adjudication"]["target"]["review_id"] = "UNKNOWN"
        self.check("ADJUDICATION_TARGET")

    def test_wrong_application_target(self):
        self.issue()["human_adjudication"]["target"]["inference_application_id"] = "UNKNOWN"
        self.check("ADJUDICATION_TARGET")

    def test_wrong_rule_version_target(self):
        self.issue("RULE")["human_adjudication"]["target"]["rule_version"] = "9.0"
        self.check("ADJUDICATION_TARGET")

    def test_rule_policy_explicitly_approved(self):
        self.issue("RULE")["human_adjudication"]["target"].pop("conflict_policy")
        self.check("ADJUDICATION_TARGET")

    def test_invalid_target_identifier_type(self):
        self.issue()["human_adjudication"]["target"]["inference_application_id"] = ["APP"]
        self.check("ADJUDICATION_TARGET")

    def test_ocr_category_does_not_approve_application(self):
        self.issue()["category"] = "OCR_VALUE_VERIFICATION"
        self.check("ADJUDICATION_SCOPE")

    def test_registry_cannot_silently_broaden_unit_scope(self):
        self.f.rules[0]["eligible_unit_types"] = ["NARRATIVE_ASSERTION"]
        self.check("RULE_SCHEMA")

    def test_duplicate_decision_id(self):
        self.issue()["human_adjudication"]["adjudication_id"] = "FIXTURE_RULE"
        self.check("ADJUDICATION_ID")

    def test_no_third_place_to_enter_decision(self):
        self.a["human_adjudication"] = copy.deepcopy(self.issue()["human_adjudication"])
        self.check("ADJUDICATION_LOCATION")

    def test_history_rejects_reusing_old_approve(self):
        n = self.issue()
        old = copy.deepcopy(n["human_adjudication"])
        n["human_adjudication_history"] = [old]
        n["human_adjudication"] = dict(old, adjudication_id="REVISED",decision="DEFER",finding=None,supersedes_adjudication_id=old["adjudication_id"])
        n["status"] = "NEEDS_HUMAN_ADJUDICATION"
        self.check("APPROVAL_AUTHORITY")

    def test_history_requires_chain(self):
        self.issue()["human_adjudication"]["supersedes_adjudication_id"] = "REMOVED_HISTORY"
        self.check("ADJUDICATION_HISTORY")

    def test_cannot_remove_current_but_keep_history(self):
        n = self.issue()
        n["human_adjudication_history"] = [n["human_adjudication"]]
        n["human_adjudication"] = None
        self.check("ADJUDICATION_HISTORY")

    def test_combined_legacy_issue_keeps_two_independent_scopes(self):
        rule = self.issue("RULE")["human_adjudication"]
        rule["target"]["review_id"] = "APP"
        n = self.issue()
        n["human_adjudication_history"] = [rule]
        n["human_adjudication"]["supersedes_adjudication_id"] = rule["adjudication_id"]
        self.f.needs = [x for x in self.f.needs if x["review_id"] != "RULE"]
        self.check()

    def test_pair_scope_supported(self):
        p = self.f.reviews[0]
        self.f.authorize(p,"PAIR_SUPPORT",dict(query_id="Q",unit_id="U1",chunk_id="C00"),"PAIR")
        p["human_approval"] = None
        self.check()

    def test_support_set_scope_supported(self):
        holder = {}
        self.f.authorize(holder,"SUPPORT_SET",dict(query_id="Q",unit_id="U1",chunk_ids=["C01"]),"SET")
        self.check()

    def test_unit_scope_supported(self):
        self.f.authorize({},"UNIT_FINAL_APPROVAL",dict(query_id="Q",unit_id="U1"),"UNIT")
        self.check()

    def test_unknown_pair_rejected(self):
        self.f.authorize({},"PAIR_SUPPORT",dict(query_id="Q",unit_id="U1",chunk_id="OTHER_QUERY"),"PAIR")
        self.check("ADJUDICATION_TARGET")

    def test_unknown_group_rejected(self):
        self.f.authorize({},"SUPPORT_SET",dict(query_id="Q",unit_id="U1",chunk_ids=["C07"]),"SET")
        self.check("ADJUDICATION_TARGET")

    def test_version_resolver_keeps_legacy_record(self):
        old = copy.deepcopy(self.f.rules[0])
        old.update(rule_version="1.0",human_approval=None,human_approval_status="PENDING_HUMAN_APPROVAL")
        self.f.rules.insert(0,old)
        self.check()

    def test_no_fallback_to_approved_other_version(self):
        self.a["rule_version"] = "UNKNOWN"
        self.check("RULE_REFERENCE")

    def test_legacy_sum_cannot_bypass_new_scope(self):
        self.f.rules[0]["rule_version"] = self.a["rule_version"] = "1.0"
        self.check("LEGACY_SUM_REVIEW_ONLY")

    def test_legacy_sum_pending_remains_readable(self):
        self.s.make_proposal()
        self.a["rule_version"] = "1.0"
        self.f.rules[0].update(rule_version="1.0",human_approval_status="PENDING_HUMAN_APPROVAL",human_approval=None)
        self.issue("RULE")["human_adjudication"] = None
        self.check()

    def test_legacy_sum_pending_remains_readable(self):
        self.s.make_proposal()
        self.a["rule_version"] = "1.0"
        self.f.rules[0].update(rule_version="1.0",human_approval_status="PENDING_HUMAN_APPROVAL",human_approval=None)
        self.issue("RULE")["human_adjudication"] = None
        self.check()

    def test_narrative_unit_rejected(self):
        self.f.unit["unit_type"] = "NARRATIVE_ASSERTION"
        self.check("SUM_UNIT_TYPE")

    def test_arbitrary_numeric_fact_rejected(self):
        self.a["target_identity"]["quantity_kind"] = "ATOMIC_VALUE"
        self.check("SUM_TOTAL_TARGET")

    def test_total_definition_tied_to_frozen_unit(self):
        self.a["target_identity"]["definition"] = "Another total"
        self.check("SUM_TOTAL_TARGET")

    def test_unregistered_identity_rejected(self):
        self.a["composition"]["relation_type"] = "UNREGISTERED_ACCOUNTING_IDENTITY"
        self.check("SUM_RELATION_TYPE")

    def test_total_missing_composition_cannot_approve(self):
        self.a["composition"] = {}
        self.check("ADJUDICATION_INCOMPLETE")

    def test_true_flags_do_not_replace_human_semantics(self):
        self.issue()["human_adjudication"].pop("semantic_checks")
        self.check("ADJUDICATION_INCOMPLETE")

    def test_pending_composition_cannot_be_approved(self):
        self.a["applicability_audit"]["UD-SUM-04"]["status"] = "PENDING"
        self.check("ADJUDICATION_INCOMPLETE")

    def test_reject_incomplete_individual_semantic_check(self):
        for k in SEMANTIC_CHECKS:
            with self.subTest(check=k):
                self.issue()["human_adjudication"]["semantic_checks"][k] = False
                self.check("ADJUDICATION_INCOMPLETE")
                self.issue()["human_adjudication"]["semantic_checks"][k] = True

    def test_rule_pending_does_not_accept_application(self):
        self.f.rules[0].update(human_approval_status="PENDING_HUMAN_APPROVAL",human_approval=None)
        self.check("SUM_APPROVAL")

    def test_ocr_confirmed_does_not_approve_application(self):
        self.s.make_proposal()
        self.s.make_ocr_conflict()
        self.check()
        self.assertEqual(self.a["application_approval_status"],"PENDING_HUMAN_REVIEW")
        self.assertTrue(self.a["proposal_only"])
        self.assertNotIn(["C01"],self.f.drafts[0]["support_sets"])

    def test_ocr_note_alone_cannot_resolve_formal_requirement(self):
        self.s.make_ocr_conflict()
        self.issue("OCR")["human_adjudication"] = None
        self.check("SUM_OCR_AUTHORITY")

    def test_unresolved_application_cannot_get_approve(self):
        self.s.make_ocr_conflict()
        self.a["conflict"]["status"] = "UNRESOLVED_CONFLICT"
        self.check("ADJUDICATION_UNRESOLVED")

    def test_rule_with_blocker_cannot_get_approve(self):
        self.f.rules[0]["blockers"] = ["Unresolved applicability"]
        self.check("ADJUDICATION_UNRESOLVED")

    def test_validator_does_not_mutate_support_sets(self):
        self.f.authorize({},"SUPPORT_SET",dict(query_id="Q",unit_id="U1",chunk_ids=["C01"]),"SET")
        before = copy.deepcopy(self.f.drafts)
        self.check()
        self.assertEqual(self.f.drafts,before)

    def test_queue_is_deterministic_master_projection(self):
        import experiments.rq2.annotation.adjudication.standardize_rq2_adjudication as migration
        from experiments.rq2.annotation.validation.validate_rq2_support import load, sha
        with tempfile.TemporaryDirectory(prefix="rq2_queue_fixture_") as temp:
            directory = Path(temp)
            master, audit = directory / "master", directory / "derived"
            migration.write(master / "needs_review.jsonl",self.f.needs)
            digest = sha(master / "needs_review.jsonl")
            with patch.object(migration,"SUPPORT",master), patch.object(migration,"AUDIT",audit):
                migration.queue()
                first = sha(audit / "human_adjudication_queue.jsonl")
                migration.queue()
                self.assertEqual(first,sha(audit / "human_adjudication_queue.jsonl"))
            self.assertEqual(digest,sha(master / "needs_review.jsonl"))
            rows = load(audit / "human_adjudication_queue.jsonl")
            self.assertEqual([{k:v for k,v in r.items() if k != "queue_source"} for r in rows],
                sorted(self.f.needs,key=lambda r:(r["query_id"],r["unit_id"],r["review_id"])))


if __name__ == "__main__":
    unittest.main()
