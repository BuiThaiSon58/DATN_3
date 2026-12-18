"""Synthetic-only tests for the colocated RQ2 sufficiency metric foundation."""

from __future__ import annotations

import unittest

from experiments.rq2.metrics.rq2_sufficiency import (
    OfficialEvaluationBlockedError,
    RQ2ValidationError,
    UnresolvedSupportError,
    aggregate_rq2_metrics,
    aggregate_usable_rq2_metrics,
    compute_first_sufficient_rank,
    compute_pool_sufficiency,
    compute_query_coverage_at_k,
    compute_query_sufficiency_at_k,
    compute_query_usable_coverage_at_k,
    is_source_set_effective,
    is_unit_covered,
    is_unit_usable,
    normalize_candidate_value_rows,
    normalize_method_effective_period_rows,
    normalize_ranking_rows,
    normalize_source_eligibility_rows,
    normalize_support_rows,
    validate_official_evaluation_ready,
    validate_official_usable_evaluation_ready,
    validate_support_sets,
)


class CoreMetricTests(unittest.TestCase):
    def test_single_chunk_support(self):
        self.assertTrue(is_unit_covered([["A"]], ["A", "B"]))

    def test_multi_chunk_and_support(self):
        self.assertTrue(is_unit_covered([["A", "B"]], ["B", "A"]))

    def test_alternative_or_support(self):
        self.assertTrue(is_unit_covered([["A"], ["B", "C"]], ["C", "B"]))

    def test_partial_and_set_is_not_covered(self):
        self.assertFalse(is_unit_covered([["A", "B"]], ["A"]))

    def test_one_chunk_can_cover_multiple_units(self):
        units = ["U1", "U2"]
        support = {"U1": [["A"]], "U2": [["A"]]}
        self.assertEqual(compute_query_coverage_at_k(units, support, ["A"], 1), 1.0)
        self.assertEqual(compute_query_sufficiency_at_k(units, support, ["A"], 1), 1)

    def test_query_is_sufficient_only_when_all_units_are_covered(self):
        units = ["U1", "U2"]
        support = {"U1": [["A"]], "U2": [["B"]]}
        self.assertEqual(compute_query_sufficiency_at_k(units, support, ["A", "B"], 2), 1)

    def test_query_missing_one_unit_is_not_sufficient(self):
        units = ["U1", "U2"]
        support = {"U1": [["A"]], "U2": [["B"]]}
        self.assertEqual(compute_query_coverage_at_k(units, support, ["A"], 1), 0.5)
        self.assertEqual(compute_query_sufficiency_at_k(units, support, ["A"], 1), 0)

    def test_empty_support_sets_means_no_complete_set(self):
        self.assertFalse(is_unit_covered([], ["A"]))

    def test_null_support_sets_is_unresolved(self):
        with self.assertRaises(UnresolvedSupportError):
            is_unit_covered(None, ["A"])

    def test_short_hard_ranking_is_not_backfilled(self):
        support = {"U1": [["B"]]}
        self.assertEqual(compute_query_coverage_at_k(["U1"], support, ["A"], 5), 0.0)

    def test_pool_insufficient(self):
        support = {"U1": [["A", "B"]]}
        self.assertEqual(compute_pool_sufficiency(["U1"], support, ["A"]), 0)

    def test_pool_sufficient_but_top_k_insufficient(self):
        support = {"U1": [["A", "B"]]}
        self.assertEqual(compute_pool_sufficiency(["U1"], support, ["A", "B"]), 1)
        self.assertEqual(compute_query_sufficiency_at_k(["U1"], support, ["A", "B"], 1), 0)

    def test_duplicate_ranking_ids_are_rejected(self):
        with self.assertRaises(RQ2ValidationError):
            is_unit_covered([["A"]], ["A", "A"])

    def test_k_larger_than_ranking_uses_available_items(self):
        support = {"U1": [["A"]]}
        self.assertEqual(compute_query_sufficiency_at_k(["U1"], support, ["A"], 10), 1)

    def test_k_one_and_empty_ranking_edges(self):
        support = {"U1": [["A"]]}
        self.assertEqual(compute_query_coverage_at_k(["U1"], support, [], 1), 0.0)
        self.assertIsNone(compute_first_sufficient_rank(["U1"], support, []))

    def test_first_sufficient_rank(self):
        units = ["U1", "U2"]
        support = {"U1": [["A"], ["B", "C"]], "U2": [["A"]]}
        self.assertEqual(compute_first_sufficient_rank(units, support, ["B", "C", "A"]), 3)

    def test_invalid_k_is_rejected(self):
        support = {"U1": [["A"]]}
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value), self.assertRaises(RQ2ValidationError):
                compute_query_coverage_at_k(["U1"], support, ["A"], value)  # type: ignore[arg-type]

    def test_invalid_inner_support_sets_are_rejected(self):
        with self.assertRaises(RQ2ValidationError):
            validate_support_sets([[]])
        with self.assertRaises(RQ2ValidationError):
            validate_support_sets([["A", "A"]])
        with self.assertRaises(RQ2ValidationError):
            validate_support_sets([["A"], ["A"]])

    def test_support_chunk_outside_pool_is_rejected(self):
        with self.assertRaises(RQ2ValidationError):
            validate_support_sets([["OUTSIDE"]], allowed_chunk_ids=["A"])


class AggregateMetricTests(unittest.TestCase):
    def setUp(self):
        self.required = {
            "Q1": ("U1", "U2"),
            "Q2": ("U1",),
            "Q3": ("U1",),
        }
        self.support = {
            ("Q1", "U1"): [["A"], ["B", "C"]],
            ("Q1", "U2"): [["A"]],
            ("Q2", "U1"): [],
            ("Q3", "U1"): [["X", "Y"]],
        }
        self.pools = {
            "Q1": ["A", "B", "C", "D"],
            "Q2": ["E", "F"],
            "Q3": ["X", "Y"],
            "QX": ["Z"],
        }
        self.rankings = {
            "Q1": ["B", "C", "A", "D"],
            "Q2": ["E", "F"],
            "Q3": ["X"],
            "QX": ["Z"],
        }

    def result(self):
        return aggregate_rq2_metrics(
            method="synthetic_method",
            ks=[1, 2, 5],
            eligible_query_ids=["Q1", "Q2", "Q3"],
            excluded_query_ids=["QX"],
            required_units_by_query=self.required,
            support_sets_by_query_unit=self.support,
            rankings_by_query=self.rankings,
            candidate_pools_by_query=self.pools,
        )

    def test_output_interface_and_pool_diagnostics(self):
        result = self.result()
        self.assertEqual(
            set(result),
            {"per_query_metrics", "aggregate_metrics", "pool_diagnostics", "validation_report"},
        )
        self.assertEqual(result["validation_report"]["status"], "PASS")
        self.assertEqual(result["pool_diagnostics"]["pool_sufficient_query_count"], 2)
        self.assertEqual(result["pool_diagnostics"]["pool_insufficient_query_count"], 1)
        self.assertAlmostEqual(result["pool_diagnostics"]["pool_sufficiency_rate"], 2 / 3)

    def test_excluded_queries_do_not_enter_aggregate(self):
        result = self.result()
        self.assertNotIn("QX", {row["query_id"] for row in result["per_query_metrics"]})
        all_k1 = next(
            row for row in result["aggregate_metrics"]
            if row["population"] == "ALL_ELIGIBLE" and row["k"] == 1
        )
        self.assertEqual(all_k1["query_count"], 3)

    def test_pool_sufficient_population_is_separate(self):
        result = self.result()
        pool_k1 = next(
            row for row in result["aggregate_metrics"]
            if row["population"] == "POOL_SUFFICIENT_ONLY" and row["k"] == 1
        )
        self.assertEqual(pool_k1["query_count"], 2)

    def test_first_sufficient_rank_does_not_drop_failures(self):
        result = self.result()
        rows = result["pool_diagnostics"]["per_query"]
        first = {row["query_id"]: row["first_sufficient_rank"] for row in rows}
        self.assertEqual(first["Q1"], 3)
        self.assertIsNone(first["Q2"])
        self.assertIsNone(first["Q3"])

    def test_null_support_blocks_aggregate(self):
        self.support[("Q1", "U1")] = None
        with self.assertRaises(UnresolvedSupportError):
            self.result()

    def test_ranking_outside_pool_is_rejected(self):
        self.rankings["Q1"] = ["OUTSIDE"]
        with self.assertRaises(RQ2ValidationError):
            self.result()


class GateAndAdapterTests(unittest.TestCase):
    def test_official_evaluation_fails_closed(self):
        manifest = {
            "query_requirements_final": True,
            "exclusions_final": True,
            "support_mapping_final": False,
            "evaluation_ready": False,
            "whole_RQ2_gold_final": False,
        }
        with self.assertRaises(OfficialEvaluationBlockedError):
            validate_official_evaluation_ready(manifest)

    def test_official_evaluation_accepts_complete_synthetic_manifest(self):
        manifest = {
            "query_requirements_final": True,
            "exclusions_final": True,
            "support_mapping_final": True,
            "evaluation_ready": True,
            "whole_RQ2_gold_final": True,
            "eligible_query_ids": ["Q1"],
            "excluded_query_ids": ["QX"],
        }
        validate_official_evaluation_ready(
            manifest, eligible_query_ids=["Q1"], excluded_query_ids=["QX"]
        )

    def test_bm25_and_hard_soft_ranking_adapters(self):
        bm25 = [{"query_id": "Q1", "candidates": [
            {"rank": 1, "chunk_id": "A"}, {"rank": 2, "chunk_id": "B"}
        ]}]
        reranked = [{"query_id": "Q1", "ranking": [
            {"final_rank": 1, "chunk_id": "B"}, {"final_rank": 2, "chunk_id": "A"}
        ]}]
        self.assertEqual(
            normalize_ranking_rows(bm25, items_field="candidates", rank_field="rank")["Q1"],
            ("A", "B"),
        )
        self.assertEqual(
            normalize_ranking_rows(reranked, items_field="ranking", rank_field="final_rank")["Q1"],
            ("B", "A"),
        )

    def test_support_adapter_requires_explicit_field_and_rejects_null(self):
        rows = [{"query_id": "Q1", "unit_id": "U1", "human_support_sets": [["A"]]}]
        normalized = normalize_support_rows(rows, support_field="human_support_sets")
        self.assertEqual(normalized[("Q1", "U1")], [["A"]])
        with self.assertRaises(RQ2ValidationError):
            normalize_support_rows(rows, support_field="support_sets")
        rows[0]["human_support_sets"] = None
        with self.assertRaises(UnresolvedSupportError):
            normalize_support_rows(rows, support_field="human_support_sets")


class SourceGroundedUsabilityTests(unittest.TestCase):
    def setUp(self):
        self.period = {
            "type": "RANGE", "label": "2026-Q2",
            "start": "2026-04-01", "end": "2026-06-30",
        }
        self.source_set = {
            "query_id": "Q1", "unit_id": "U1", "source_set_id": "S1",
            "chunk_ids": ["C19"], "source_verified": True,
            "source_eligible": True, "eligibility_type": "TEMPORAL_RECONSTRUCTION",
            "adjudication_status": "HUMAN_CONFIRMED",
            "conditions": [{
                "chunk_id": "C19", "condition_type": "VALUE_PERIOD_MAPPING",
                "required_value_claims": [{
                    "value_index": 0, "raw_value": "100", "required_period": self.period,
                }],
            }],
        }
        self.correct = {"C19": [{
            "value_index": 0, "raw_value": "100", "period": self.period,
        }]}

    def test_correct_value_level_recovery_becomes_effective_full(self):
        self.assertTrue(is_source_set_effective(self.source_set, ["C19"], self.correct))
        self.assertTrue(is_unit_usable([], [self.source_set], ["C19"], self.correct))

    def test_representation_full_does_not_require_recovery(self):
        self.assertTrue(is_unit_usable([["A"]], [], ["A"], {}))

    def test_right_period_on_wrong_value_index_is_rejected(self):
        wrong = {"C19": [{"value_index": 1, "raw_value": "100", "period": self.period}]}
        self.assertFalse(is_source_set_effective(self.source_set, ["C19"], wrong))

    def test_wrong_period_or_raw_value_is_rejected(self):
        wrong_period = dict(self.period, start="2026-01-01")
        self.assertFalse(is_source_set_effective(
            self.source_set, ["C19"], {"C19": [{
                "value_index": 0, "raw_value": "100", "period": wrong_period,
            }]}
        ))
        self.assertFalse(is_source_set_effective(
            self.source_set, ["C19"], {"C19": [{
                "value_index": 0, "raw_value": "999", "period": self.period,
            }]}
        ))

    def test_recovered_chunk_must_be_in_selected_prefix(self):
        self.assertFalse(is_source_set_effective(self.source_set, ["OTHER"], self.correct))

    def test_multi_chunk_set_may_condition_only_the_incomplete_chunk(self):
        source_set = dict(self.source_set, chunk_ids=["C19", "CONTEXT"])
        self.assertTrue(
            is_source_set_effective(source_set, ["C19", "CONTEXT"], self.correct)
        )

    def test_sparse_source_mapping_and_usable_query_coverage(self):
        coverage = compute_query_usable_coverage_at_k(
            ["U1", "U2"], {"U1": [], "U2": [["A"]]},
            {"U1": [self.source_set]}, ["C19", "A"], 2, self.correct,
        )
        self.assertEqual(coverage, 1.0)

    def test_source_eligibility_normalizer(self):
        normalized = normalize_source_eligibility_rows(
            [self.source_set], allowed_chunk_ids_by_query={"Q1": ["C19"]}
        )
        self.assertEqual(len(normalized[("Q1", "U1")]), 1)
        duplicate = [self.source_set, dict(self.source_set)]
        with self.assertRaises(RQ2ValidationError):
            normalize_source_eligibility_rows(duplicate)

    def test_method_adapter_never_promotes_abstain(self):
        candidates = normalize_candidate_value_rows([{
            "chunk_id": "C19", "context": {"values": [{"raw_value": "100"}]},
        }])
        rows = [{
            "chunk_id": "C19", "decision": "ABSTAIN", "effective_periods": [self.period],
        }]
        self.assertEqual(normalize_method_effective_period_rows(rows, candidates)["C19"], ())
        rows[0]["decision"] = "RECONCILE"
        self.assertEqual(
            normalize_method_effective_period_rows(rows, candidates)["C19"][0]["value_index"], 0
        )

    def test_usable_aggregate_reports_newly_recovered_unit(self):
        result = aggregate_usable_rq2_metrics(
            method="synthetic", ks=[1], eligible_query_ids=["Q1"], excluded_query_ids=[],
            required_units_by_query={"Q1": ["U1"]},
            representation_sets_by_query_unit={("Q1", "U1"): []},
            source_sets_by_query_unit={("Q1", "U1"): [self.source_set]},
            rankings_by_query={"Q1": ["C19"]}, candidate_pools_by_query={"Q1": ["C19"]},
            effective_mappings_by_chunk=self.correct,
        )
        row = result["per_query_metrics"][0]
        self.assertEqual(row["newly_recovered_unit_count"], 1)
        self.assertEqual(row["usable_sufficiency_at_k"], 1)

    def test_official_usable_gate_requires_new_flags(self):
        base = {
            "query_requirements_final": True, "exclusions_final": True,
            "support_mapping_final": True, "evaluation_ready": True,
            "whole_RQ2_gold_final": True,
        }
        with self.assertRaises(OfficialEvaluationBlockedError):
            validate_official_usable_evaluation_ready(base)
        complete = dict(base, source_eligibility_final=True, usable_evaluation_ready=True)
        validate_official_usable_evaluation_ready(complete)


if __name__ == "__main__":
    unittest.main()
