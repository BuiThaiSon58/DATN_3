"""SUM fixtures: synthetic approvals are confined to temporary test records."""
import copy
import unittest

import tests.rq2.test_validate_rq2_support as legacy
from experiments.rq2.annotation.validation.rq2_sum_validation import RULE_ID, CONDITIONS, ORDER, exact


class SumTests(unittest.TestCase):
    def setUp(self):
        self.f = legacy.ValidationTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        f = self.f
        self.approval = dict(reviewer="SYNTHETIC_TEST_ONLY", decision_source="fixture", date="2000-01-01")
        f.req[0]["answer_operation"] = "LOOKUP"
        self.period = dict(type="RANGE", start="2026-04-01", end="2026-06-30")
        self.target = dict(company="X", document_id="D", scope="CONSOLIDATED", period=self.period,
            unit="VND", scale=1, value_basis="GROSS", statement_type="FLOW", metric="T", row_role="TOTAL", column_role="Q2",
            quantity_kind="TOTAL",definition=f.unit["description"])
        for c in f.candidates:
            c["text"] = "Q2 2026\nVND\nComponents A and B only\nA 10 9\nB 2 1\nTotal 12 10"
            c["document_metadata"] = dict(company="X", scope="CONSOLIDATED")
            c["context"]["evidence_periods"] = [dict(self.period, raw_text="Q2 2026")]
        f.work = [dict(copy.deepcopy(c), query_id="Q", required_unit=f.unit, display_id=c["chunk_id"], answer_operation="LOOKUP") for c in f.candidates]
        f.rules = [dict(rule_id=RULE_ID, rule_version="1.1", usage_scope=["UNIT_DERIVATION"],
            eligible_unit_types=["NUMERIC_FACT"],target_quantity_kind="TOTAL",human_semantic_approval_required=True,
            expression="target=sum(operands)", inputs=["operands"], output="target", applicability_conditions=["12 conditions"],
            failure_modes=["missing condition"], source_references=[dict(source_id="FIXTURE")], lifecycle_status="ACTIVE",
            verification_status="VERIFIED_DEFINITION", human_approval_status="HUMAN_APPROVED", human_approval=self.approval,
            conflict_policy="ALLOW_VERIFIED_TOTAL_OCR_ONLY")]
        f.drafts[0]["support_sets"].append(["C01"])
        f.reviews[1].update(proposed_label="FULL", support_type="DERIVED_SUPPORT")
        a = dict(inference_application_id="APP", query_id="Q", unit_id="U1", review_id="APP",
            rule_id=RULE_ID, rule_version="1.1", usage_scope="UNIT_DERIVATION", required_unit=f.unit,
            target_identity=self.target, support_type="DERIVED_SUPPORT", proposed_joint_set=["C01"], chunk_ids=["C01"],
            source_reference_ids=["FIXTURE"], selection_basis="SOURCE_COMPOSITION", review_order=ORDER,
            composition=dict(expected_operand_ids=["A", "B"], closed_list=True, complete=True, non_overlapping=True,
                no_missing_rows=True, semantic_minimality=True, completeness_basis="Explicit closed list in source",
                source_fragments=[dict(chunk_id="C01", quote="Components A and B only")],relation_type="CLOSED_SOURCE_LIST"),
            checks=dict(source=True), applicability_audit={k:dict(status="VERIFIED", basis="Synthetic source check") for k in CONDITIONS},
            operands=[self.operand("A", "10", "C01"), self.operand("B", "2", "C01")],
            instantiated_expression="10 + 2 = 12", inference_result=12, inference_unit="VND", rounding_policy="NONE",
            conflict=dict(status="NO_CONFLICT"), application_approval_status="HUMAN_APPROVED", human_approval=self.approval)
        f.audits = [a]
        self.a = a
        pos = f.candidates[1]["text"].index("Total 12") + len("Total ")
        a["direct_total_trace"] = dict(chunk_id="C01", raw_value="12", value_start=pos, value_end=pos+2)
        f.authorize(f.rules[0],"RULE_APPROVAL",dict(rule_id=RULE_ID,rule_version="1.1",conflict_policy="ALLOW_VERIFIED_TOTAL_OCR_ONLY"),"RULE")
        d = f.authorize(a,"INFERENCE_APPLICATION",dict(inference_application_id="APP",rule_id=RULE_ID,rule_version="1.1"),"APP")
        from experiments.rq2.annotation.adjudication.rq2_adjudication import SEMANTIC_CHECKS
        d["semantic_checks"] = {k:True for k in SEMANTIC_CHECKS}

    def operand(self, role, raw, cid):
        text = next(c["text"] for c in self.f.candidates if c["chunk_id"] == cid)
        row = next(line for line in text.splitlines() if line.startswith(role + " "))
        start = text.index(row) + row.index(raw)
        return dict(copy.deepcopy(self.target), operand_id=role, row_role="COMPONENT", row_path=["T", role],
            chunk_id=cid, raw_value=raw, signed_value=int(raw), value_origin="CANDIDATE", value_source="text_span",
            value_start=start, value_end=start+len(raw), row_quote=row, column_quote="Q2 2026", column_index=0,
            unit_quote="VND", sign_basis=raw, is_subtotal=False, independently_verified=True)

    def check(self, category=None, final=False):
        result = self.f.run_validator(final)
        if category:
            self.assertTrue(any(i["category"] == category and i["severity"] == "FAIL" for i in result["issues"]), result)
        else:
            self.assertEqual(result["machine_status"], "PASS", result)
        return result

    def final_fixture(self):
        for p in self.f.reviews:
            p.update(annotation_status="HUMAN_APPROVED")
            self.f.authorize(p,"PAIR_SUPPORT",{k:p[k] for k in ("query_id","unit_id","chunk_id")},"PAIR_"+p["chunk_id"])
        self.f.drafts[0].update(annotation_status="HUMAN_APPROVED", support_sets_complete=True)
        self.f.authorize(self.f.drafts[0],"UNIT_FINAL_APPROVAL",dict(query_id="Q",unit_id="U1"),"UNIT")

    def test_singleton_and_direct_alternative(self):
        self.check()
        self.assertEqual(self.f.drafts[0]["support_sets"], [["C00"], ["C01"]])

    def test_multiple_chunks(self):
        self.a["operands"][1] = self.operand("B", "2", "C02")
        self.a["proposed_joint_set"] = self.a["chunk_ids"] = ["C01", "C02"]
        self.f.drafts[0]["support_sets"] = [["C00"], ["C01", "C02"]]
        for i in (1, 2):
            self.f.reviews[i].update(proposed_label="PARTIAL", support_type="PARTIAL_SUPPORT",
                provided_information="operand", missing_information="other operand", partial_reason="DERIVATION_OPERAND")
        self.check()

    def test_fully_approved_final(self):
        self.final_fixture()
        self.check(final=True)

    def make_ocr_conflict(self):
        c = self.f.candidates[1]
        c["text"] = c["text"].replace("Total 12 10", "Total 13 10")
        self.f.work[1]["text"] = c["text"]
        pos = c["text"].index("13")
        self.a["conflict"] = dict(status="VERIFIED_OCR_ERROR", raw_total="13", chunk_id="C01",
            value_start=pos, value_end=pos+2, operands_independently_verified=True,
            source_verification=dict(basis="SYNTHETIC_PDF_VERIFICATION"))
        self.a["direct_total_trace"] = dict(chunk_id="C01", raw_value="13", value_start=pos, value_end=pos+2)
        self.f.needs.append(dict(review_id="OCR",query_id="Q",unit_id="U1",chunk_ids=["C01"],status="RESOLVED",
            human_adjudication=dict(adjudication_id="FIXTURE_OCR",scope="OCR_VERIFICATION",decision="CONFIRMED",
                finding="OCR_ERROR_CONFIRMED",reason="Synthetic PDF check",reviewer="FIXTURE_ONLY",date="2000-01-01",
                decision_source="SYNTHETIC_TEST",target=dict(review_id="OCR",query_id="Q",unit_id="U1",chunk_ids=["C01"]))))
        self.a["conflict"]["ocr_adjudication_ref"] = "FIXTURE_OCR"

    def test_verified_ocr_conflict_approved(self):
        self.make_ocr_conflict()
        self.final_fixture()
        self.check(final=True)

    def test_missing_operand(self):
        self.a["operands"].pop()
        self.check("SUM_MISSING_OPERAND")

    def test_subtotal_overlap(self):
        self.a["operands"][1]["row_path"] = ["T", "A", "B"]
        self.check("SUM_OVERLAP")

    def test_open_composition(self):
        self.a["composition"]["closed_list"] = False
        self.check("SUM_COMPOSITION")

    def test_wrong_quarter(self):
        self.a["operands"][0]["period"] = dict(self.period, start="2026-01-01")
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_scope(self):
        self.a["operands"][0]["scope"] = "PARENT_ONLY"
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_scale(self):
        self.a["operands"][0]["scale"] = 1000
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_unit(self):
        self.a["operands"][0]["unit"] = "THOUSAND_VND"
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_year(self):
        self.a["operands"][0]["period"] = dict(self.period, start="2025-04-01", end="2025-06-30")
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_column(self):
        self.a["operands"][0]["column_index"] = 1
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_sign(self):
        self.a["operands"][0]["signed_value"] = -10
        self.check("SUM_OPERAND_TRACE")

    def test_wrong_role(self):
        self.a["operands"][0]["row_role"] = "TOTAL"
        self.check("SUM_OPERAND_TRACE")

    def test_selected_by_answer(self):
        self.a["selection_basis"] = "EXPECTED_ANSWER_MATCH"
        self.check("SUM_LEAKAGE")

    def test_pdf_operand(self):
        self.a["operands"][0]["value_origin"] = "PDF"
        self.check("SUM_OPERAND_TRACE")

    def test_unresolved_conflict(self):
        self.make_ocr_conflict()
        self.a["conflict"]["status"] = "UNRESOLVED_CONFLICT"
        self.check("SUM_CONFLICT")

    def test_true_source_conflict(self):
        self.make_ocr_conflict()
        self.a["conflict"]["status"] = "SOURCE_VALUE_CONFLICT"
        self.check("SUM_CONFLICT")

    def test_ocr_unverified_operands(self):
        self.make_ocr_conflict()
        self.a["conflict"]["operands_independently_verified"] = False
        self.check("SUM_CONFLICT")

    def test_hidden_conflict(self):
        self.make_ocr_conflict()
        self.a["conflict"]["status"] = "NO_CONFLICT"
        self.check("SUM_CONFLICT_TRACE")

    def test_rule_approved_app_pending(self):
        self.a.update(application_approval_status="PENDING_HUMAN_REVIEW", human_approval=None)
        self.check("SUM_APPROVAL")

    def test_wrong_rule_version(self):
        self.a["rule_version"] = "2.0"
        self.check("RULE_REFERENCE")

    def test_retired_rule(self):
        self.f.rules[0]["lifecycle_status"] = "RETIRED"
        self.check("RULE_REFERENCE")

    def test_outside_pool(self):
        self.f.drafts[0]["support_sets"].append(["OUTSIDE"])
        self.check("CANDIDATE_MEMBERSHIP")

    def make_proposal(self):
        self.a.update(proposal_only=True, application_approval_status="PENDING_HUMAN_REVIEW", human_approval=None,
            pending_review_ids=["APP"])
        self.f.drafts[0].update(support_sets=[["C00"]], pending_review_ids=["APP"])
        self.f.reviews[1].update(proposed_label="NEEDS_REVIEW", support_type="NEEDS_REVIEW")
        self.f.needs = [n for n in self.f.needs if n["review_id"] == "RULE"] + [dict(review_id="APP", query_id="Q", unit_id="U1", chunk_ids=["C01"])]

    def test_pending_proposal_technical_pass_not_gold(self):
        self.make_proposal()
        self.a["applicability_audit"]["UD-SUM-04"]["status"] = "PENDING"
        result = self.check()
        self.assertEqual(result["status"], "HUMAN_REVIEW_REQUIRED")

    def test_pending_export(self):
        self.make_proposal()
        self.check("FINAL_PROPOSAL", final=True)

    def test_pending_in_active_sets(self):
        self.make_proposal()
        self.f.drafts[0]["support_sets"].append(["C01"])
        self.check("PROPOSAL_ACTIVE")

    def test_changed_lookup(self):
        self.f.work[1]["answer_operation"] = "SUM"
        self.check("QUERY_CONTENT")

    def test_missing_pending_id(self):
        self.make_proposal()
        self.f.needs = []
        self.check("APPLICATION_PENDING_LINK")

    def test_orphan_application(self):
        self.f.drafts[0]["support_sets"] = [["C00"]]
        self.check("APPLICATION_ORPHAN")

    def test_no_float_or_tolerance(self):
        self.a["inference_result"] = 12.0
        self.check("SUM_COMPUTATION")

    def test_absent_total_still_needs_explicit_review(self):
        self.a.pop("direct_total_trace")
        self.check("SUM_CONFLICT_TRACE")

    def test_exact_decimal_application(self):
        c = self.f.candidates[1]
        c["text"] = "Q2 2026\nVND\nComponents A and B only\nA 0.125 0.100\nB 0.250 0.100"
        self.f.work[1]["text"] = c["text"]
        self.a["operands"] = [self.operand("A", "0", "C01"), self.operand("B", "0", "C01")]
        for o, raw in zip(self.a["operands"], ("0.125", "0.250")):
            pos = c["text"].index(raw)
            o.update(raw_value=raw, signed_value=raw, number_format="DECIMAL_TEXT", value_start=pos, value_end=pos+len(raw), sign_basis=raw)
        self.a.update(inference_result="0.375", instantiated_expression="0.125 + 0.250 = 0.375", direct_total_trace=None,
            direct_total_absence_basis="Synthetic source has only components; reviewed complete list")
        self.check()

    def test_absent_total_still_needs_explicit_review(self):
        self.a.pop("direct_total_trace")
        self.check("SUM_CONFLICT_TRACE")

    def test_exact_decimal_application(self):
        c = self.f.candidates[1]
        c["text"] = "Q2 2026\nVND\nComponents A and B only\nA 0.125 0.100\nB 0.250 0.100"
        self.f.work[1]["text"] = c["text"]
        self.a["operands"] = [self.operand("A", "0", "C01"), self.operand("B", "0", "C01")]
        for o, raw in zip(self.a["operands"], ("0.125", "0.250")):
            pos = c["text"].index(raw)
            o.update(raw_value=raw, signed_value=raw, number_format="DECIMAL_TEXT", value_start=pos, value_end=pos+len(raw), sign_basis=raw)
        self.a.update(inference_result="0.375", instantiated_expression="0.125 + 0.250 = 0.375", direct_total_trace=None,
            direct_total_absence_basis="Synthetic source has only components; reviewed complete list")
        self.check()

    def test_large_integer_and_decimal_exact_parser(self):
        self.assertEqual(int(exact("55.226.578.630.280")), 55226578630280)
        self.assertEqual(str(exact("0.125", grouped=False)), "0.125")
        with self.assertRaises(ValueError):
            exact("2.225,943.000")

    def test_reproducible_and_legacy_fixture_untouched(self):
        first = self.check()
        self.assertEqual(first, self.check())
        self.assertEqual(self.f.req[0]["answer_operation"], "LOOKUP")


if __name__ == "__main__":
    unittest.main()
