import pytest

import api.ocr as ocr


@pytest.mark.parametrize(
    "line",
    [
        "数学 -5/100",
        "数学 +5/100",
        "数学 80/-100",
        "数学 80/+100",
        "数学 - 5/100",
        "数学 + 5/100",
        "数学 80/- 100",
        "数学 80/+ 100",
        "数学 − 5/100",
        "数学 80/− 100",
        "数学 －5/100",
        "数学 ＋5/100",
        "数学 80/－100",
        "数学 80/＋100",
        "数学 -5",
        "数学 + 5",
        "数学 − 5",
        "数学 － 5",
        "数学 ＋ 5",
    ],
)
def test_ocr_parser_rejects_signed_score_fractions(line):
    assert ocr.parse_ocr_candidates([line], mode="high_school") == []


def test_ocr_parser_keeps_zero_score_with_positive_maximum():
    candidates = ocr.parse_ocr_candidates(
        ["数学 0/100"],
        mode="high_school",
    )

    assert len(candidates) == 1
    assert candidates[0]["score_candidate"] == 0
    assert candidates[0]["max_score_candidate"] == 100


def test_ocr_parser_keeps_unsigned_standalone_score():
    candidates = ocr.parse_ocr_candidates(
        ["数学 75"],
        mode="high_school",
    )

    assert len(candidates) == 1
    assert candidates[0]["score_candidate"] == 75
    assert candidates[0]["max_score_candidate"] == 100
