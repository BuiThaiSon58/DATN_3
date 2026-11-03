import json
import unittest
from pathlib import Path

from recovery_evaluator import (
    is_recovery_plan_realized,
    validate_recovery_records,
)

HERE = Path(__file__).resolve().parent


class RecoveryEvaluatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in (HERE / "recovery_eligibility_annotation.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_bundle_contract(self):
        result = validate_recovery_records(self.rows)
        self.assertEqual(result["record_count"], 146)
        self.assertEqual(result["confirmed_hypothesis_count"], 17)
        self.assertEqual(result["confirmed_plan_count"], 16)

    def test_not_assessed_and_negative_fail_closed(self):
        rows = [row for row in self.rows if row["potential_sufficiency"]["status"] != "RECOVERABLE_IF_ALL_CONDITIONS_MET"]
        self.assertTrue(rows)
        for row in rows:
            self.assertFalse(is_recovery_plan_realized(row, [row["chunk_id"]], {}))

    def test_temporal_requires_actual_mapping(self):
        row = next(
            row for row in self.rows
            if row.get("potential_sufficiency", {}).get(
                "temporal_only_assessment", {}
            ).get("status") == "SUFFICIENT_IF_TEMPORAL_CORRECT"
        )
        self.assertFalse(is_recovery_plan_realized(row, [row["chunk_id"]], {}))
        condition = row["recovery_hypotheses"][0]["conditions"][0]
        output = {"value_period_mappings_by_chunk": {row["chunk_id"]: [{
            "value_index": condition["value_index"],
            "raw_value": condition["raw_value"],
            "period": condition["source_period"],
        }]}}
        self.assertTrue(is_recovery_plan_realized(row, [row["chunk_id"]], output))

    def test_temporal_insufficient_remains_fail_closed_after_correct_mapping(self):
        row = next(
            row for row in self.rows
            if row.get("potential_sufficiency", {}).get(
                "temporal_only_assessment", {}
            ).get("status") == "INSUFFICIENT_AFTER_TEMPORAL"
        )
        condition = row["recovery_hypotheses"][0]["conditions"][0]
        output = {"value_period_mappings_by_chunk": {row["chunk_id"]: [{
            "value_index": condition["value_index"],
            "raw_value": condition["raw_value"],
            "period": condition["source_period"],
        }]}}
        self.assertFalse(is_recovery_plan_realized(row, [row["chunk_id"]], output))

    def test_q026_u2_requires_rule_and_normalization(self):
        row = next(row for row in self.rows if (row["query_id"], row["unit_id"], row["display_id"]) == ("Q026", "U2", "C27"))
        rule = row["recovery_hypotheses"][0]["conditions"][0]
        outputs = {"rule_applications": [{
            "status": "SUCCESS", "application_id": rule["application_id"],
            "rule_id": rule["rule_id"], "rule_version": rule["rule_version"],
            "chunk_ids": [row["chunk_id"]],
        }]}
        self.assertFalse(is_recovery_plan_realized(row, [row["chunk_id"]], outputs))
        outputs["normalizations_by_chunk"] = {row["chunk_id"]: [{
            "status": "SUCCESS", "normalization_type": "DIGIT_PRESERVING_NORMALIZATION",
        }]}
        self.assertTrue(is_recovery_plan_realized(row, [row["chunk_id"]], outputs))


if __name__ == "__main__":
    unittest.main()
