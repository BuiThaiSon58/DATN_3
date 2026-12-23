"""Replay the deterministic subset without an LLM or network."""
import json

import pytest

pytest.importorskip("fastapi")
from run_questions import CORPUS, HERE, ROOT, RetrievalOptions, loader, read, search

CASES = json.loads((HERE / "questions.json").read_text(encoding="utf8"))


@pytest.fixture(scope="module")
def corpus():
    if not CORPUS.exists():
        pytest.skip("Generate the SG-STR corpus before running these cases")
    return read(CORPUS)


@pytest.mark.parametrize("case", CASES[5:], ids=lambda c: c[0])
def test_direct_answer(case, corpus):
    key, report, question, page, *expected = case
    subset = [r for r in corpus if r["document_id"].startswith("FPT_Baocaotaichinh_" + report)]
    assert subset
    with loader(subset):
        result = search.search_documents(ROOT, question, RetrievalOptions(document_ids=["doc_" + "a"*64]))
    if not expected:
        assert result.get("notice") and not result["evidence"] and not result["units"]
        return
    sources = {s["chunk_id"]: s for s in result["evidence"]}
    assert len(result["units"]) == len(expected)
    for unit, value in zip(result["units"], expected):
        assert unit["value"] and unit["value"].replace(".", "") == value
        assert unit["unit"] == "VND"
        source = sources[unit["chunk_id"]]
        assert source["page"] == page and not source.get("location_only")
        assert source["document_id"] == subset[0]["document_id"]
