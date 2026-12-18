from src.parsing.layout_parser import OCRLine
from src.geometry.parsing.period_parser import detect_relative_period_headers
from src.geometry.schemas.models import OCRWord


def line(texts: list[str]) -> OCRLine:
    words = []
    left = 100
    for index, text in enumerate(texts, 1):
        width = max(24, len(text) * 12)
        words.append(OCRWord(text, 95.0, left, 100, width, 24, 1, 1, 1, index))
        left += width + 16
    return OCRLine(words)


H1_2026 = {
    "label": "2026-H1",
    "type": "HALF_YEAR",
    "year": 2026,
    "start": "2026-01-01",
    "end": "2026-06-30",
}


def test_chunking_detects_but_does_not_resolve_relative_headers() -> None:
    headers = detect_relative_period_headers(
        line(["Chỉ", "tiêu", "Số", "cuối", "kỳ", "Số", "đầu", "năm"]),
        H1_2026,
    )
    assert [(item.relative_semantic, item.normalized, item.period_type) for item in headers] == [
        ("END_PERIOD", "RELATIVE:END_PERIOD", "RELATIVE"),
        ("BEGIN_YEAR", "RELATIVE:BEGIN_YEAR", "RELATIVE"),
    ]
    assert all(item.resolution_source == "SOURCE_HEADER_UNRESOLVED" for item in headers)


def test_current_and_previous_period_remain_unresolved_semantics() -> None:
    headers = detect_relative_period_headers(
        line(["Kỳ", "này", "Kỳ", "trước"]),
        H1_2026,
    )
    assert [item.normalized for item in headers] == [
        "RELATIVE:CURRENT_PERIOD",
        "RELATIVE:PREVIOUS_PERIOD",
    ]


def test_detection_does_not_require_reporting_context() -> None:
    headers = detect_relative_period_headers(
        line(["Số", "cuối", "kỳ", "Số", "đầu", "năm"]),
        None,
    )
    assert [item.relative_semantic for item in headers] == ["END_PERIOD", "BEGIN_YEAR"]


def test_chunking_does_not_validate_reporting_context() -> None:
    headers = detect_relative_period_headers(
        line(["Số", "cuối", "kỳ"]),
        {"start": "2026-06-30", "end": "2026-01-01"},
    )
    assert [item.normalized for item in headers] == ["RELATIVE:END_PERIOD"]
