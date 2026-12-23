from copy import deepcopy

from experiments.rq1_rq2.metrics import _stable_supports, evaluate_rq1, value_mappings
from experiments.rq1_rq2.run import rank_pair
from src.sgstr.integration import apply_sgstr


def point(date):
    return {"type": "POINT_IN_TIME", "date": date}


def data():
    row = {"chunk_id": "row", "chunk_type": "table_row", "document_id": "doc", "source_file": "doc.pdf",
           "page": 1, "text": "Tai san", "document_metadata": {},
           "context": {"values": [{"raw_value": "100", "period": point("2025-01-01")},
                                  {"raw_value": "200", "period": point("2026-01-01")}],
                       "evidence_periods": [point("2025-01-01"), point("2026-01-01")]}}
    decision = {"source_file": "doc.pdf", "source_page": 1, "decision": "RECONCILE",
                "final_period_keys": [["POINT_IN_TIME", "2025-12-31"], ["POINT_IN_TIME", "2026-12-31"]]}
    align = [{"value_index": 1, "raw_value": "200", "published_period": point("2026-12-31")},
             {"value_index": 0, "raw_value": "100", "published_period": point("2025-12-31")}]
    return row, {"row": decision}, {"row": {"e2": {"status": "PASS", "alignment_evidence": align}}}


def test_publish_by_value_index_and_keep_original_identity():
    row, decisions, evidence = data()
    original = deepcopy(row)
    on, audit = apply_sgstr([row], decisions, evidence)
    assert row == original and audit[0]["applied"]
    assert [v["raw_value"] for v in on[0]["context"]["values"]] == ["100", "200"]
    assert [v["period"] for v in on[0]["context"]["values"]] == [point("2025-12-31"), point("2026-12-31")]
    assert on[0]["text"] == row["text"] and on[0]["chunk_id"] == row["chunk_id"]


def test_missing_publication_keeps_whole_original_row():
    row, decisions, evidence = data()
    evidence["row"]["e2"]["alignment_evidence"].pop()
    on, audit = apply_sgstr([row], decisions, evidence)
    assert on == [row]
    assert audit[0]["adapter_rejection"] == "INCOMPLETE_OR_INCONSISTENT_PUBLICATION"


def test_abstention_does_not_use_proposals():
    row, decisions, evidence = data()
    decisions["row"]["decision"] = "ABSTAIN"
    on, audit = apply_sgstr([row], decisions, evidence)
    assert on == [row] and not audit[0]["applied"]


def test_retrieval_is_shared_and_hard_filter_has_no_backfill():
    row, decisions, evidence = data()
    on, _ = apply_sgstr([row], decisions, evidence)
    queries = [{"query_id": "q", "query": "Tai san", "required_fields": ["evidence_periods"],
                "gold_query_provenance": {"evidence_periods": [point("2025-12-31")]}}]
    _, rankings, _ = rank_pair([row], on, queries)
    assert rankings["bm25"] == {"q": ["row"]}
    assert rankings["hard_off"] == {"q": []}
    assert rankings["hard_on"] == {"q": ["row"]}


def test_rq2_withholds_edited_representation_in_both_arms():
    row, decisions, evidence = data()
    on, _ = apply_sgstr([row], decisions, evidence)
    known = {("q", "u"): [("row",), ("text",)]}
    new, withheld = _stable_supports(known, value_mappings([row]), value_mappings(on))
    assert known[("q", "u")] == [("row",), ("text",)]
    assert new[("q", "u")] == [("text",)]
    assert len(withheld) == 1


def test_common_support_excludes_edits_from_either_version():
    row, decisions, evidence = data()
    on, _ = apply_sgstr([row], decisions, evidence)
    before = value_mappings([row])
    after = value_mappings(on)
    groups = {("q", "u"): [("row",), ("text",)]}
    unchanged, _ = _stable_supports(groups, before, before)
    common, withheld = _stable_supports(groups, before, before, after)
    assert unchanged == groups
    assert common == {("q", "u"): [("text",)]}
    assert (common, withheld) == _stable_supports(groups, before, after, before)


def test_smaller_bm25_pool_is_exact_prefix_for_both_arms():
    first, _, _ = data()
    chunks = [first, {**first, "chunk_id": "second"}]
    queries = [{"query_id": "q", "query": "Tai san", "required_fields": ["evidence_periods"],
                "gold_query_provenance": {"evidence_periods": [point("2025-01-01")]}}]
    full, _, _ = rank_pair(chunks, chunks, queries)
    small, ranks, _ = rank_pair(chunks, chunks, queries, bm25_depth=1)
    assert len(full[0]["candidates"]) == 2
    assert small[0]["candidates"] == full[0]["candidates"][:1]
    assert all(r["q"] == ranks["bm25"]["q"] for r in ranks.values())


def test_rq1_unjudged_candidate_is_reported_without_assigning_relevance():
    pool = {"q": ["known", "unjudged"]}
    rankings = {"hard_off": {"q": ["known"]}, "hard_on": {"q": ["unjudged", "known"]},
                "soft_off": pool, "soft_on": pool}
    annotations = [{"query_id": "q", "chunk_id": "known", "relevance": 1, "annotation_status": "ANNOTATED"}]
    metrics, worklist = evaluate_rq1(rankings, pool, annotations)
    assert metrics["aggregate"]["hard_on"]["1"]["unjudged"] == 1
    assert metrics["aggregate"]["hard_on"]["1"]["known_hit"] == 0
    assert metrics["paired"]["hard"]["1"]["known_hit"]["regressed_queries"] == 1
    assert worklist == [{"query_id": "q", "chunk_id": "unjudged", "bm25_rank": 2,
                         "selected_by": ["hard_on", "soft_off", "soft_on"]}]


def test_evidence_interval_types_are_normalized_for_both_rankers():
    row, _, _ = data()
    bounds = {"start": "2025-01-01", "end": "2025-12-31"}
    row["context"]["evidence_periods"] = [{"type": "YEAR", **bounds}]
    queries = [{"query_id": "q", "query": "Tai san", "required_fields": ["evidence_periods"],
                "gold_query_provenance": {"evidence_periods": [{"type": "RANGE", **bounds}]}}]
    _, rankings, rows = rank_pair([row], [row], queries)
    assert rankings["hard_off"] == rankings["hard_on"] == {"q": ["row"]}
    assert rows["soft_off"][0]["ranking"][0]["field_matches"] == {"evidence_periods": 1.0}
    assert rows["soft_on"][0]["ranking"][0]["field_matches"] == {"evidence_periods": 1.0}
