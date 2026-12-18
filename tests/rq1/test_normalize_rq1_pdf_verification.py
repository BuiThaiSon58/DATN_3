import unittest

from experiments.rq1.annotation.normalize_rq1_pdf_verification import FLAG, normalize, rows


class PdfVerificationTests(unittest.TestCase):
    def test_only_false_flag_changes(self):
        value = {"pdf_verified": False, "score": 0.8, "kept": False,
                 "period": {"year": 2025}, "rank": 1}
        self.assertEqual(normalize(value), dict(value, pdf_verified=None))

    def test_true_unknown_and_nested_flags(self):
        value = [{"pdf_verified": True}, {"pdf_verified": None},
                 {"evidence": [{"audit_only": {"pdf_verified": False}}]}]
        self.assertEqual(normalize(value), [value[0], value[1],
                         {"evidence": [{"audit_only": {"pdf_verified": None}}]}])

    def test_raw_replacement_preserves_every_other_value(self):
        raw = b'{"pdf_verified": false,"score":0.15,"note":"pdf_verified: false","kept":false}\n'
        output = FLAG.sub(rb'\1null', raw)
        self.assertEqual(rows(output), normalize(rows(raw)))
        self.assertIn(b'"score":0.15', output)
        self.assertIn(b'"kept":false', output)
        self.assertEqual(FLAG.sub(rb'\1null', output), output)


if __name__ == "__main__":
    unittest.main()
