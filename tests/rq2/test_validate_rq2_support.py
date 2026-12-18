"""Synthetic fixtures only. No experiment or human approval is performed."""
import copy
import json
import tempfile
import unittest
import subprocess
import sys
from pathlib import Path

from experiments.rq2.annotation.validation.validate_rq2_support import Validator, load, source_value, sha


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.unit = dict(unit_id="U1", unit_type="NUMERIC_FACT", description="Synthetic fixture")
        self.req = [dict(query_id="Q", required_evidence_units=[self.unit])]
        self.candidates = [dict(chunk_id=f"C{i:02}", text=f"fixture {i}", document_id="D",
                                context={"unit": "VND", "code": "141" if i == 1 else "142",
                                         "values": [{"period": {"date": "2026-03-31"}, "raw_value": "10" if i == 1 else "(2)"}]},
                                document_metadata={}) for i in range(30)]
        self.pool = [dict(query_id="Q", candidates=self.candidates)]
        self.rules = [dict(rule_id="INVENTORY_NET_FROM_GROSS_AND_ALLOWANCE", rule_version="1.0",
                           inputs=["gross", "allowance"], output="net", expression="a+b",
                           applicability_conditions=["fixture"], failure_modes=["fixture"],
                           verification_status="VERIFIED_DEFINITION", human_approval_status="PENDING_HUMAN_APPROVAL",
                           source_references=[{"source_id": "FIXTURE"}], usage_scope=["UNIT_DERIVATION"])]
        self.work = [dict(c, query_id="Q", required_unit=self.unit, display_id=c["chunk_id"]) for c in self.candidates]
        self.reviews = [dict(query_id="Q", unit_id="U1", chunk_id=c["chunk_id"], proposed_label="FULL" if i == 0 else "NONE",
                             support_type="DIRECT_SUPPORT" if i == 0 else "NONE", support_reason="Synthetic reason",
                             annotation_status="PENDING_HUMAN_REVIEW") for i, c in enumerate(self.candidates)]
        self.drafts = [dict(query_id="Q", unit_id="U1", support_sets=[["C00"]], annotation_status="PENDING_HUMAN_REVIEW",
                            support_sets_complete=False, pending_review_ids=[])]
        self.needs, self.audits = [], []

    def run_validator(self, final=False, allow_unannotated=False):
        for name, rows in [("blinded_worklist", self.work), ("pair_support_review", self.reviews),
                           ("unit_support_draft", self.drafts), ("needs_review", self.needs), ("group_support_audit", self.audits)]:
            (self.dir / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        v = Validator(self.req, self.pool, self.rules, final, allow_unannotated)
        v.pilot(self.dir)
        return v.report()

    def authorize(self, record, scope, target, review_id):
        """Synthetic decisions only in temporary test fixtures, never repository Gold."""
        aid = "FIXTURE_" + review_id
        decision = dict(adjudication_id=aid, scope=scope, decision="APPROVE", finding=None,
            reason="Synthetic test approval, not a real human decision", reviewer="FIXTURE_ONLY",
            date="2000-01-01", decision_source="SYNTHETIC_TEST",
            target=dict(target, review_id=review_id))
        self.needs.append(dict(review_id=review_id, query_id="Q", unit_id="U1", status="RESOLVED",
            human_decision=None, human_adjudication=decision, human_adjudication_history=[]))
        record["human_approval"] = dict(adjudication_ref=aid)
        return decision

    def assert_issue(self, category, final=False):
        result = self.run_validator(final)
        self.assertIn(category, [i["category"] for i in result["issues"]])
        return result

    def joint(self):
        self.drafts[0]["support_sets"].append(["C01", "C02"])
        for i in [1, 2]:
            self.reviews[i].update(proposed_label="PARTIAL", support_type="PARTIAL_SUPPORT",
                                   partial_reason="DERIVATION_OPERAND", provided_information="one operand", missing_information="other operand")
        self.audits = [dict(query_id="Q", unit_id="U1", proposed_joint_set=["C01", "C02"], support_type="DERIVED_SUPPORT",
                            review_id="G", application_approval_status="PENDING_HUMAN_REVIEW",
                            rule_id=self.rules[0]["rule_id"], rule_version="1.0", checks={"compatible": True}, inference_result=8,
                            operands=[dict(chunk_id=f"C{i:02}", value_source="context.values[period.date=2026-03-31].raw_value",
                                           raw_value="10" if i == 1 else "(2)", signed_value=10 if i == 1 else -2,
                                           unit="VND", scale=1, code="141" if i == 1 else "142") for i in [1, 2]])]
        self.needs = [dict(review_id="G", query_id="Q", unit_id="U1")]
        self.drafts[0]["pending_review_ids"] = ["G"]

    def test_clean_draft_still_requires_human(self):
        r = self.run_validator()
        self.assertEqual(r["machine_status"], "PASS")
        self.assertEqual(r["status"], "HUMAN_REVIEW_REQUIRED")

    def test_review_duplicate(self):
        self.reviews.append(copy.deepcopy(self.reviews[0]))
        self.assert_issue("DUPLICATE")

    def test_wrong_query_candidate(self):
        self.reviews[0]["chunk_id"] = "outside"
        self.assert_issue("CANDIDATE_MEMBERSHIP")

    def test_wrong_unit(self):
        self.drafts[0]["unit_id"] = "U2"
        self.assert_issue("UNIT_MEMBERSHIP")

    def test_missing_pair(self):
        self.reviews.pop()
        self.assert_issue("REVIEW_COMPLETENESS")

    def test_empty_inner_set(self):
        self.drafts[0]["support_sets"].append([])
        self.assert_issue("EMPTY_SET")

    def test_duplicate_set_reversed(self):
        self.joint()
        self.drafts[0]["support_sets"].append(["C02", "C01"])
        self.assert_issue("DUPLICATE_SET")

    def test_duplicate_chunk(self):
        self.drafts[0]["support_sets"].append(["C00", "C00"])
        self.assert_issue("DUPLICATE_CHUNK")

    def test_nonminimal(self):
        self.drafts[0]["support_sets"].append(["C00", "C01"])
        self.assert_issue("NON_MINIMAL")

    def test_partial_singleton(self):
        self.drafts[0]["support_sets"].append(["C01"])
        self.assert_issue("SINGLETON_LABEL")

    def test_full_singleton_omitted(self):
        self.drafts[0]["support_sets"] = []
        self.assert_issue("MISSING_SINGLETON")

    def test_group_without_audit(self):
        self.drafts[0]["support_sets"].append(["C01", "C02"])
        self.assert_issue("GROUP_AUDIT")

    def test_pending_rule_draft_machine_pass(self):
        self.joint()
        r = self.assert_issue("RULE_PENDING")
        self.assertEqual(r["machine_status"], "PASS")

    def test_final_rejects_pending_rule(self):
        self.joint()
        self.assertEqual(self.assert_issue("RULE_PENDING", True)["status"], "FAIL")

    def test_rule_version(self):
        self.joint()
        self.audits[0]["rule_version"] = "999"
        self.assert_issue("RULE_REFERENCE")

    def test_operand_fabricated(self):
        self.joint()
        self.audits[0]["operands"][0]["signed_value"] = 11
        self.assert_issue("OPERAND_TRACE")

    def test_operand_field_missing(self):
        self.joint()
        self.audits[0]["operands"][0]["value_source"] = "context.nonexistent"
        self.assert_issue("OPERAND_TRACE")

    def test_failed_applicability(self):
        self.joint()
        self.audits[0]["checks"]["compatible"] = False
        self.assert_issue("APPLICABILITY")

    def test_blinding(self):
        self.work[0]["rank"] = 1
        self.assert_issue("BLINDING")

    def test_changed_text(self):
        self.work[0]["text"] = "changed"
        self.assert_issue("SOURCE_CHANGED")

    def test_partial_fields(self):
        self.reviews[1]["proposed_label"] = "PARTIAL"
        self.assert_issue("PARTIAL_FIELDS")

    def test_approval_without_provenance(self):
        self.drafts[0]["annotation_status"] = "HUMAN_APPROVED"
        self.assert_issue("APPROVAL_TRACE")

    def test_pending_falsely_complete(self):
        self.reviews[1]["proposed_label"] = "NEEDS_REVIEW"
        self.drafts[0]["support_sets_complete"] = True
        self.assert_issue("PENDING_STATUS")

    def test_unknown_pending_link(self):
        self.drafts[0]["pending_review_ids"] = ["missing"]
        self.assert_issue("PENDING_LINK")

    def test_reconstructed_valid(self):
        self.drafts[0]["support_sets"].append(["C01", "C02"])
        self.audits = [dict(query_id="Q", unit_id="U1", chunk_ids=["C01", "C02"], support_type="RECONSTRUCTED_SUPPORT",
                            review_id="G", application_approval_status="PENDING_HUMAN_REVIEW",
                            checks={"same_section": True}, relation_basis="Synthetic continuation",
                            source_fragments=[dict(chunk_id="C01", quote="fixture 1"), dict(chunk_id="C02", quote="fixture 2")])]
        self.needs = [dict(review_id="G", query_id="Q", unit_id="U1")]
        self.drafts[0]["pending_review_ids"] = ["G"]
        self.assertEqual(self.run_validator()["machine_status"], "PASS")

    def test_reconstruction_quote_fabricated(self):
        self.test_reconstructed_valid()
        self.audits[0]["source_fragments"][0]["quote"] = "absent"
        self.assert_issue("FRAGMENT_TRACE")

    def test_usage_scope(self):
        self.joint()
        self.rules[0]["usage_scope"] = ["ANSWER_COMPOSITION"]
        self.assert_issue("RULE_SCOPE")

    def test_json_duplicate_key(self):
        p = self.dir / "bad.json"
        p.write_text('{"a":1,"a":2}', encoding="utf-8")
        with self.assertRaises(ValueError):
            load(p)

    def test_malformed_jsonl(self):
        p = self.dir / "bad.jsonl"
        p.write_text('{', encoding="utf-8")
        with self.assertRaises(ValueError):
            load(p)

    def test_source_date_ambiguous(self):
        c = copy.deepcopy(self.candidates[1])
        c["context"]["values"].append(copy.deepcopy(c["context"]["values"][0]))
        with self.assertRaises(ValueError):
            source_value(c, "context.values[period.date=2026-03-31].raw_value")

    def test_date_mismatch(self):
        self.joint()
        self.audits[0]["operands"][0]["date"] = "2025-12-31"
        self.assert_issue("OPERAND_TRACE")

    def test_missing_pending_group_link(self):
        self.joint()
        self.drafts[0]["pending_review_ids"] = []
        self.assert_issue("GROUP_PENDING_LINK")

    def test_cross_source_derived(self):
        self.joint()
        self.candidates[2]["document_id"] = "other"
        self.assert_issue("SOURCE_COMPATIBILITY")

    def test_duplicate_rule(self):
        self.rules.append(copy.deepcopy(self.rules[0]))
        self.assert_issue("DUPLICATE")

    def test_pool_not30(self):
        self.candidates.pop()
        self.assert_issue("POOL_SIZE")

    def test_empty_support_outer_is_legal_pending(self):
        self.reviews[0].update(proposed_label="NONE", support_type="NONE")
        self.drafts[0]["support_sets"] = []
        self.assertEqual(self.run_validator()["machine_status"], "PASS")

    def test_hidden_confidence_projection(self):
        self.candidates[0]["context"]["layout_confidence"] = 0.9
        self.work[0]["context"] = {k: v for k, v in self.candidates[0]["context"].items() if k != "layout_confidence"}
        self.assertEqual(self.run_validator()["machine_status"], "PASS")

    def test_singleton_derived_requires_audit(self):
        self.reviews[0]["support_type"] = "DERIVED_SUPPORT"
        self.assert_issue("GROUP_AUDIT")

    def test_cli_multiple_pilots_and_exit_codes(self):
        self.run_validator()
        for name, obj in (("req.jsonl", self.req), ("pool.jsonl", self.pool), ("rules.jsonl", self.rules)):
            (self.dir / name).write_text("".join(json.dumps(r) + "\n" for r in obj), encoding="utf-8")
        command = [sys.executable, "-m", "experiments.rq2.annotation.validation.validate_rq2_support",
                   "--requirements", str(self.dir / "req.jsonl"), "--pool", str(self.dir / "pool.jsonl"),
                   "--rules", str(self.dir / "rules.jsonl"), "--pilot-dir", str(self.dir), "--pilot-dir", str(self.dir)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["machine_status"], "PASS")
        final = subprocess.run(command + ["--final"], capture_output=True, text=True)
        self.assertEqual(final.returncode, 1)

    def test_cli_pass_warning_and_protected_hash_failure(self):
        # Approval is purely a synthetic fixture; no repository approval is written.
        fixture_approval = dict(reviewer="FIXTURE_ONLY", decision_source="SYNTHETIC_TEST", date="2026-10-12")
        for pair in self.reviews:
            pair.update(annotation_status="HUMAN_APPROVED")
            self.authorize(pair,"PAIR_SUPPORT",{k:pair[k] for k in ("query_id","unit_id","chunk_id")},"PAIR_"+pair["chunk_id"])
        self.drafts[0].update(annotation_status="HUMAN_APPROVED", support_sets_complete=True)
        self.authorize(self.drafts[0],"UNIT_FINAL_APPROVAL",dict(query_id="Q",unit_id="U1"),"UNIT_Q_U1")
        self.run_validator()
        for name, rows in (("req.jsonl", self.req), ("pool.jsonl", self.pool), ("rules.jsonl", self.rules)):
            (self.dir / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        command = [sys.executable, "-m", "experiments.rq2.annotation.validation.validate_rq2_support",
                   "--requirements", str(self.dir / "req.jsonl"), "--pool", str(self.dir / "pool.jsonl"),
                   "--rules", str(self.dir / "rules.jsonl"), "--pilot-dir", str(self.dir), "--final"]
        warning = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(warning.returncode, 3, warning.stdout)
        frozen = self.dir / "protected.json"
        frozen.write_text(json.dumps([dict(path=str(self.dir / "req.jsonl"), sha256=sha(self.dir / "req.jsonl"))]), encoding="utf-8")
        passed = subprocess.run(command + ["--protected-manifest", str(frozen)], capture_output=True, text=True)
        self.assertEqual(passed.returncode, 0, passed.stdout)
        (self.dir / "req.jsonl").write_text((self.dir / "req.jsonl").read_text() + "\n", encoding="utf-8")
        failed = subprocess.run(command + ["--protected-manifest", str(frozen)], capture_output=True, text=True)
        self.assertEqual(failed.returncode, 1)

    def test_no_fabricated_application_approval(self):
        self.joint()
        self.audits[0]["application_approval_status"] = "HUMAN_APPROVED"
        self.assert_issue("APPROVAL_TRACE")

    def placeholders(self):
        for pair in self.reviews:
            pair.update(annotation_status="UNANNOTATED", proposed_label=None, support_type=None, support_reason=None)
        self.drafts[0].update(annotation_status="UNANNOTATED", support_sets=None, support_sets_complete=False)

    def test_unannotated_working_mode(self):
        self.placeholders()
        report = self.run_validator(allow_unannotated=True)
        self.assertEqual(report["machine_status"], "PASS")
        self.assertEqual(report["status"], "HUMAN_REVIEW_REQUIRED")

    def test_unannotated_not_accepted_by_default(self):
        self.placeholders()
        self.assertEqual(self.run_validator()["machine_status"], "FAIL")

    def test_unannotated_cannot_claim_none(self):
        self.placeholders()
        self.reviews[0]["proposed_label"] = "NONE"
        self.assertEqual(self.run_validator(allow_unannotated=True)["machine_status"], "FAIL")

    def test_unannotated_empty_list_is_not_null(self):
        self.placeholders()
        self.drafts[0]["support_sets"] = []
        self.assertEqual(self.run_validator(allow_unannotated=True)["machine_status"], "FAIL")

    def test_shared_audit_array(self):
        self.joint()
        self.run_validator()
        (self.dir / "group_support_audit.jsonl").unlink()
        (self.dir / "inference_audit.json").write_text(json.dumps(self.audits), encoding="utf-8")
        v = Validator(self.req, self.pool, self.rules)
        v.pilot(self.dir)
        self.assertEqual(v.report()["machine_status"], "PASS")


if __name__ == "__main__":
    unittest.main()
