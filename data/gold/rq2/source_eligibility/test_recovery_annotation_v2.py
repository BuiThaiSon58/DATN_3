import hashlib
import json
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE / "recovery_eligibility_annotation.jsonl"
MANIFEST = HERE / "recovery_eligibility_manifest.json"


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class RecoveryAnnotationV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_jsonl(DATA)
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_scope_and_identity_are_complete(self):
        self.assertEqual(len(self.rows), 146)
        self.assertEqual(len({row["blind_id"] for row in self.rows}), 146)

    def test_confirmed_plans_have_checkable_confirmed_conditions(self):
        confirmed = [
            row for row in self.rows
            if row["potential_sufficiency"]["status"] == "RECOVERABLE_IF_ALL_CONDITIONS_MET"
        ]
        self.assertEqual(len(confirmed), 16)
        for row in confirmed:
            hypotheses = {item["hypothesis_id"]: item for item in row["recovery_hypotheses"]}
            for hypothesis_id in row["potential_sufficiency"]["required_hypothesis_ids"]:
                self.assertIn(hypothesis_id, hypotheses)
                self.assertEqual(hypotheses[hypothesis_id]["status"], "CONFIRMED")
                self.assertTrue(hypotheses[hypothesis_id]["conditions"])

    def test_unknown_legacy_records_are_not_false_negatives(self):
        unknown = [
            row for row in self.rows
            if row["potential_sufficiency"]["status"] == "RECOVERY_PATH_NOT_ASSESSED"
        ]
        self.assertEqual(len(unknown), 95)
        self.assertTrue(all(
            row["potential_sufficiency"]["status"] == "RECOVERY_PATH_NOT_ASSESSED"
            for row in unknown
        ))

    def test_all_legacy_records_have_structured_observations(self):
        expected = {
            "CLAIM_IDENTITY", "NUMERIC_VALUE", "UNIT_SCALE", "TEMPORAL_ALIGNMENT",
            "CONTEXT_HIERARCHY", "SOURCE_SCOPE", "CONTENT_COMPLETENESS", "SOURCE_TRACEABILITY",
        }
        self.assertTrue(all(
            {item["dimension"] for item in row["observations"]} == expected
            and len(row["observations"]) == len(expected)
            for row in self.rows
        ))

    def test_not_applicable_is_reserved_for_narrative_numeric_dimensions(self):
        not_applicable = [
            (row, item)
            for row in self.rows
            for item in row["observations"]
            if item["state"] == "NOT_APPLICABLE"
        ]
        self.assertEqual(len(not_applicable), 86)
        self.assertTrue(all(
            item["dimension"] in {"NUMERIC_VALUE", "UNIT_SCALE"}
            and item["basis"] == "REQUIRED_UNIT_TYPE_NARRATIVE_ASSERTION"
            for row, item in not_applicable
        ))

    def test_adjudication_review_status_is_explicit(self):
        counts = {}
        for row in self.rows:
            status = row["provenance"]["adjudication_review_status"]
            counts[status] = counts.get(status, 0) + 1
        self.assertEqual(
            counts,
            {"MIGRATED_UNREVIEWED": 130, "HUMAN_ADJUDICATED": 16},
        )
        self.assertTrue(all(
            row["provenance"]["adjudication_review_status"] == "MIGRATED_UNREVIEWED"
            for row in self.rows
            if row["potential_sufficiency"]["status"]
            == "NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS"
        ))

    def test_unit_sensitive_records_remain_unconfirmed(self):
        rows = [row for row in self.rows if row["annotation_status"] == "STRUCTURED_DEFICITS_ONLY"]
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(
            hypothesis["status"] == "NOT_ASSESSED"
            for row in rows for hypothesis in row["recovery_hypotheses"]
        ))

    def test_hypothesis_accounting(self):
        hypotheses = [item for row in self.rows for item in row["recovery_hypotheses"]]
        self.assertEqual(len(hypotheses), 30)
        self.assertEqual(sum(item["status"] == "CONFIRMED" for item in hypotheses), 17)
        q026_u2 = next(
            row for row in self.rows
            if (row["query_id"], row["unit_id"], row["display_id"]) == ("Q026", "U2", "C27")
        )
        self.assertEqual(len(q026_u2["potential_sufficiency"]["required_hypothesis_ids"]), 2)

    def test_representation_support_is_not_pair_recovery(self):
        members = [
            row for row in self.rows
            if row["representation_support_context"]["member_of_approved_unit_support_sets"]
        ]
        self.assertEqual(len(members), 35)
        for row in members:
            self.assertTrue(row["representation_support_context"]["approved_unit_support_sets"])

    def test_manifest_hash_and_method_isolation(self):
        self.assertFalse(self.manifest["method_outputs_used"])
        self.assertFalse(self.manifest["evaluation_ready"])
        self.assertTrue(self.manifest["confirmed_plan_evaluation_ready"])
        self.assertTrue(self.manifest["realized_temporal_evaluation_ready"])
        self.assertTrue(self.manifest["non_temporal_confirmed_plan_evaluation_ready"])
        self.assertEqual(
            self.manifest["temporal_only_assessment_counts"],
            {
                "SUFFICIENT_IF_TEMPORAL_CORRECT": 12,
                "INSUFFICIENT_AFTER_TEMPORAL": 1,
            },
        )
        self.assertEqual(self.manifest["annotator_count"], 1)
        self.assertEqual(
            hashlib.sha256(DATA.read_bytes()).hexdigest(),
            self.manifest["output_sha256"],
        )

    def test_temporal_plans_have_completed_assessment(self):
        temporal = [
            row for row in self.rows
            if any(
                hypothesis["operation_family"] == "SOURCE_ATTRIBUTE_RECOVERY"
                and "TEMPORAL_ALIGNMENT" in hypothesis["target_dimensions"]
                and hypothesis["status"] == "CONFIRMED"
                for hypothesis in row["recovery_hypotheses"]
            )
        ]
        self.assertEqual(len(temporal), 13)
        counts = {}
        for row in temporal:
            self.assertEqual(
                row["potential_sufficiency"]["scope"], "SINGLE_CHUNK_RECOVERY"
            )
            assessment = row["potential_sufficiency"]["temporal_only_assessment"]
            status = assessment["status"]
            counts[status] = counts.get(status, 0) + 1
            self.assertNotEqual(status, "NOT_ASSESSED")
            self.assertTrue(assessment["assessed_dimensions"])
            self.assertTrue(assessment["review_basis"])
            if status == "SUFFICIENT_IF_TEMPORAL_CORRECT":
                self.assertEqual(assessment["remaining_blocking_dimensions"], [])
            else:
                self.assertEqual(status, "INSUFFICIENT_AFTER_TEMPORAL")
                self.assertTrue(assessment["remaining_blocking_dimensions"])
        self.assertEqual(
            counts,
            {
                "SUFFICIENT_IF_TEMPORAL_CORRECT": 12,
                "INSUFFICIENT_AFTER_TEMPORAL": 1,
            },
        )


if __name__ == "__main__":
    unittest.main()
