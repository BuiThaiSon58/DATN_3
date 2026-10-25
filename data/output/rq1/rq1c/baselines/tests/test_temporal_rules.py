from __future__ import annotations

from temporal_rules import recognize_temporal_text
from src.utils.provenance_matching import period_key


def key(text: str) -> tuple[str, ...] | None:
    result = recognize_temporal_text(text)
    assert result.status == "PASS", result
    assert result.period is not None
    return period_key(result.period, reporting=False)


def test_quarter_two_2026() -> None:
    assert key("Quý II 2026") == ("RANGE", "2026-04-01", "2026-06-30")


def test_half_year_2026() -> None:
    assert key("6 tháng đầu năm 2026") == ("RANGE", "2026-01-01", "2026-06-30")


def test_explicit_point_semantics() -> None:
    assert key("Tại ngày 30/06/2026") == ("POINT_IN_TIME", "2026-06-30")


def test_end_date_without_duration_abstains() -> None:
    result = recognize_temporal_text("Kỳ kết thúc ngày 30/06/2026")
    assert result.status == "ABSTAIN"
    assert result.reason == "END_DATE_WITHOUT_DURATION_SEMANTICS"
    assert result.period is None


def test_same_endpoint_quarter_and_half_year_are_different() -> None:
    quarter = key("Quý II kết thúc ngày 30/06/2026")
    half = key("6 tháng kết thúc ngày 30/06/2026")
    assert quarter != half
    assert quarter == ("RANGE", "2026-04-01", "2026-06-30")
    assert half == ("RANGE", "2026-01-01", "2026-06-30")


def test_missing_header_abstains() -> None:
    result = recognize_temporal_text("Đơn vị: VND")
    assert result.status == "ABSTAIN"
    assert result.reason == "NO_TEMPORAL_EXPRESSION"


def test_unicode_and_ocr_spacing_variants() -> None:
    assert key("QUY   II / 2026") == ("RANGE", "2026-04-01", "2026-06-30")
    assert key("6   THANG DAU NAM 2026") == ("RANGE", "2026-01-01", "2026-06-30")

