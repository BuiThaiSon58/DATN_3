from __future__ import annotations

from baseline_common import BASELINE_DIR


def test_b2_modules_do_not_reference_gold_or_sgstr_prediction_interfaces() -> None:
    forbidden_tokens = (
        "data/gold",
        "candidate_provenance",
        "align_header_value_period",
        "rq1c_source_evidence.jsonl",
        "rq1c_final_decisions.jsonl",
        "c7_child_parent_conflict",
        "c8_parent_group_coverage",
        "known_corrected",
        "known_false_correction",
    )
    for name in ("b2_table_structure_reparse.py", "run_b2_development.py"):
        source = (BASELINE_DIR / name).read_text(encoding="utf-8").casefold()
        assert not any(token in source for token in forbidden_tokens), name


def test_b2_inference_does_not_import_b1_or_sgstr() -> None:
    source = (BASELINE_DIR / "b2_table_structure_reparse.py").read_text(encoding="utf-8").casefold()
    assert "b1_ocr_temporal_rules" not in source
    assert "run_rq1c" not in source
    assert "sg-str" not in source

