import pytest

import api.ocr as ocr


@pytest.mark.parametrize(
    "line",
    [
        "数学 120/100",
        "数学 10/0",
        "数学 80 90",
    ],
)
def test_ocr_parser_rejects_invalid_or_ambiguous_score_candidates(line):
    assert ocr.parse_ocr_candidates([line], mode="high_school") == []


def test_ocr_parser_keeps_valid_score_candidate():
    candidates = ocr.parse_ocr_candidates(
        ["数学 80/100"],
        mode="high_school",
    )

    assert len(candidates) == 1
    assert candidates[0]["subject"] == "数学"
    assert candidates[0]["score_candidate"] == 80
    assert candidates[0]["max_score_candidate"] == 100
