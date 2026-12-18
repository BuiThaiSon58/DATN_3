"""Shared-master integration checks. Only temporary copies are mutated."""
import tempfile
import unittest
import shutil
from pathlib import Path
from unittest.mock import patch

import experiments.rq2.annotation.support.rq2_support_batch as batch


@unittest.skipUnless(all((batch.SUPPORT / name).exists() for name in batch.FILES),
                     'Legacy shared masters retired; current layout is tested by test_validate_rq2_annotation.py')
class SharedMasterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        for name in batch.FILES:
            shutil.copyfile(batch.SUPPORT / name, self.directory / name)
        self.audit_patch = patch.object(batch, "AUDIT", self.directory)
        self.audit_patch.start()

    def tearDown(self):
        self.audit_patch.stop()
        self.temp.cleanup()

    def check_result(self):
        return batch.validate(self.directory, "result.json", allow_unannotated=False)

    def test_complete_draft_is_technical_pass_not_gold(self):
        result = self.check_result()
        self.assertEqual(result["machine_status"], "PASS")
        self.assertEqual(result["status"], "HUMAN_REVIEW_REQUIRED")
        self.assertEqual((result["population"], result["units"], result["worklist_count"]), (81, 155, 4650))

    def test_display_id_mismatch_is_blocking(self):
        path = self.directory / "pair_support_review.jsonl"
        rows = batch.load(path)
        rows[0]["display_id"] = "C99"
        batch.dump(path, rows)
        result = self.check_result()
        self.assertEqual(result["machine_status"], "FAIL")
        self.assertTrue(any(r["category"] == "DISPLAY_ALIGNMENT" for r in result["issues"]))

    def test_unresolved_pair_without_specific_issue_is_blocking(self):
        path = self.directory / "pair_support_review.jsonl"
        rows = batch.load(path)
        candidate = next(r for r in rows if r["query_id"] == "Q028")
        candidate.update(proposed_label="NEEDS_REVIEW", support_type="NEEDS_REVIEW")
        batch.dump(path, rows)
        result = self.check_result()
        self.assertEqual(result["machine_status"], "FAIL")
        self.assertTrue(any(r["category"] == "PAIR_PENDING_LINK" for r in result["issues"]))


if __name__ == "__main__":
    unittest.main()
