"""84 additional cases beyond the 81 RQ2 queries. Each checks one explicit contract."""
import pytest
pytest.importorskip("fastapi")
from run_questions import CORPUS, ROOT, RetrievalOptions, loader, read, search
from apps.chatbot.backend.app.conversation import rewrite
from apps.chatbot.backend.app.schemas import ChatMessage
from apps.chatbot.backend.app.web_search import route
from apps.chatbot.backend.app.documents import finance


@pytest.fixture(scope="module")
def ask():
    if not CORPUS.exists():
        pytest.skip("Generate SG-STR corpus first")
    rows = [r for r in read(CORPUS) if r["document_id"].startswith("FPT_Baocaotaichinh_Q1_2026")]
    with loader(rows):
        yield lambda q: search.search_documents(ROOT, q, RetrievalOptions())


@pytest.mark.parametrize("metric", ["doanh thu thuần", "lợi nhuận gộp", "LNST", "LNTT"])
def test_compare(ask, metric):
    r = ask(f"So sánh {metric} FPT Q1/2026 với cùng kỳ")
    assert [u["period"]["label"] for u in r["units"]] == ["2026-Q1", "2025-Q1"]
    assert all(u["status"] == "FULL" for u in r["units"])


@pytest.mark.parametrize("phrase", [
    "Tình hình tài chính", "Sức khỏe tài chính", "Tổng quan tài chính", "Bức tranh tài chính",
    "Hãy đánh giá tình hình tài chính", "Cho biết tổng quan tài chính", "Đánh giá sức khỏe tài chính",
    "Nhận xét bức tranh tài chính", "Tóm tắt tình hình tài chính", "Phân tích tổng quan tài chính",
    "Cung cấp bức tranh tài chính",
])
def test_overview(ask, phrase):
    r = ask(f"{phrase} FPT hợp nhất quý I/2026?")
    assert r["intent"] == "SYNTHESIS"
    units = {u["code"]: u for u in r["units"]}
    assert units["60"]["value"] == "2.476.789.833.481"
    assert units["110"]["period"]["date"] == "2026-03-31"
    assert units["10"]["period"]["start"] == "2026-01-01"
    assert "C20" in units and "400" in units


@pytest.mark.parametrize("codes", [("10","60"), ("110","112"), ("141","142"), ("50","60"),
                                   ("10","20"), ("110","140"), ("40","50"), ("20","60")])
def test_enumerate(ask, codes):
    labels = " và ".join(finance.BY_CODE[k].label for k in codes)
    r = ask(f"Liệt kê {labels} FPT quý 1 năm 2026")
    assert r["intent"] == "ENUMERATION"
    assert {u["code"] for u in r["units"]} == set(codes)


@pytest.mark.parametrize("metric", ["doanh thu thuần", "lợi nhuận trước thuế", "lợi nhuận sau thuế",
                                    "lợi nhuận gộp", "hàng tồn kho", "tiền", "LNST", "giá vốn hàng bán"])
def test_narrative_routing(ask, metric):
    r = ask(f"Vì sao {metric} FPT quý I/2026 thay đổi?")
    assert r["intent"] == "NARRATIVE" and not r["units"]
    assert r["evidence"] and all(e["file_name"].startswith("FPT_") for e in r["evidence"])


@pytest.mark.parametrize("metric", ["doanh thu thuần", "LNST", "lợi nhuận gộp", "giá vốn hàng bán", "LNTT"])
@pytest.mark.parametrize("quarter", ["Q2/2023", "Q4/2024"])
def test_missing_period(ask, metric, quarter):
    r = ask(f"{metric} của FPT trong {quarter}?")
    assert r["notice"] and not r["evidence"]


@pytest.mark.parametrize("scope", ["HPG", "VNM", "FPT công ty mẹ", "FPT riêng", "FPT theo BCTC Q3/2026"])
@pytest.mark.parametrize("metric", ["lợi nhuận gộp", "LNST"])
def test_wrong_document(ask, scope, metric):
    r = ask(f"{metric} của {scope}?")
    assert r["notice"] and not r["evidence"]


@pytest.mark.parametrize("metric", ["Doanh thu thuần", "Lợi nhuận sau thuế", "Hàng tồn kho"])
@pytest.mark.parametrize("follow,token", [("Còn quý trước?", "Q2/2026"), ("Còn HPG?", "HPG"),
                                          ("Số này ở trang nào?", "Q3/2026"), ("Còn Q4/2026?", "Q4/2026")])
def test_followups(metric, follow, token):
    result = rewrite([ChatMessage(role="user", content=f"{metric} FPT Q3/2026?"),
                      ChatMessage(role="assistant", content="9999"),
                      ChatMessage(role="user", content=follow)])
    assert token in result and metric in result and "9999" not in result
    if "HPG" in follow:
        assert "FPT" not in result


@pytest.mark.parametrize("term", ["ROA", "ROE", "EPS", "biên lợi nhuận", "tài sản", "vốn chủ sở hữu",
                                  "tồn kho", "hệ số thanh toán nhanh", "lợi nhuận gộp", "nợ phải trả"])
def test_general_questions(term):
    assert route(f"{term} là gì?", "auto", ["doc"]) == (True, False)


@pytest.mark.parametrize("topic", ["trung bình ngành", "quy định hiện hành", "tin tức", "thị trường",
                                   "nguồn ngoài", "vĩ mô", "mới nhất", "tra cứu web", "internet",
                                   "tìm trên mạng", "chuẩn mực hiện hành"])
def test_hybrid(topic):
    q = f"Đối chiếu báo cáo PDF của FPT với {topic}"
    assert route(q, "auto", ["doc"]) == (True, True)
    assert route(q, "off", ["doc"]) == (False, True)


def test_analysis_adverb_does_not_override_consolidated_scope(ask):
    result = ask("Phân tích riêng biến động doanh thu thuần FPT hợp nhất Q1/2026 so với cùng kỳ và tính phần trăm thay đổi.")
    assert not result.get("notice")
    assert all(unit["scope"] == "CONSOLIDATED" for unit in result["units"])
    assert len(result["units"]) == 2
    assert result["calculations"]
    conflict = ask("Doanh thu thuần FPT vừa hợp nhất vừa riêng Q1/2026?")
    assert conflict.get("notice")
