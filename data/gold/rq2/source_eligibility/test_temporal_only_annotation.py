import json
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent


def read_jsonl(name):
    return [
        json.loads(line)
        for line in (HERE / name).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class TemporalOnlyAnnotationPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.worklist = read_jsonl("temporal_only_assessment_worklist.jsonl")
        cls.decisions = read_jsonl("temporal_only_adjudication.jsonl")
        cls.temporal = [
            row for row in read_jsonl("temporal_source_adjudication.jsonl")
            if row["decision"] == "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING"
        ]

    def test_exact_identity_linkage(self):
        self.assertEqual(len(self.worklist), 13)
        self.assertEqual(len(self.decisions), 13)
        expected = {row["blind_id"] for row in self.temporal}
        self.assertEqual({row["blind_id"] for row in self.worklist}, expected)
        self.assertEqual({row["blind_id"] for row in self.decisions}, expected)

    def test_human_decisions_are_complete(self):
        counts = {}
        for row in self.decisions:
            assessment = row["temporal_only_assessment"]
            status = assessment["status"]
            counts[status] = counts.get(status, 0) + 1
            self.assertNotEqual(status, "NOT_ASSESSED")
            self.assertTrue(assessment["assessed_dimensions"])
            self.assertTrue(assessment["review_basis"])
            self.assertIsNotNone(row["adjudicator_note"])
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
        self.assertEqual(
            sum(len(row["observation_updates"]) for row in self.decisions), 1
        )

    def test_worklist_contains_no_method_output(self):
        serialized = json.dumps(self.worklist, ensure_ascii=False).lower()
        for forbidden in ("sg-str", "sgstr", "method_output", "ranking_result"):
            self.assertNotIn(forbidden, serialized)


if __name__ == "__main__":
    unittest.main()
