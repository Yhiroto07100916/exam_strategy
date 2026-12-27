import api.main as api
import api.ocr as ocr
from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "ocr-preview-mode.sqlite3")
    return TestClient(api.app)


def test_ocr_preview_endpoint_passes_selected_exam_mode(tmp_path, monkeypatch):
    received_modes = []

    def fake_preview(content, mode="high_school"):
        received_modes.append(mode)
        return {
            "mode": mode,
            "requires_manual_confirmation": True,
            "candidates": [],
        }

    monkeypatch.setattr(api, "preview_pdf_ocr", fake_preview)

    with make_client(tmp_path, monkeypatch) as client:
        high_school = client.post(
            "/api/import/pdf/ocr-preview",
            files={"file": ("scores.pdf", b"%PDF-test", "application/pdf")},
        )
        university = client.post(
            "/api/import/pdf/ocr-preview",
            headers={"X-Exam-Mode": "university"},
            files={"file": ("scores.pdf", b"%PDF-test", "application/pdf")},
        )

    assert high_school.status_code == 200
    assert university.status_code == 200
    assert high_school.json()["mode"] == "high_school"
    assert university.json()["mode"] == "university"
    assert received_modes == ["high_school", "university"]


def test_ocr_candidate_parser_uses_exam_mode_specific_subject_aliases():
    text = ["数学ⅠA 72/100"]

    high_school_candidates = ocr.parse_ocr_candidates(text, mode="high_school")
    university_candidates = ocr.parse_ocr_candidates(text, mode="university")

    assert high_school_candidates == []
    assert len(university_candidates) == 1
    assert university_candidates[0]["subject"] == "数学IA"
    assert university_candidates[0]["score_candidate"] == 72
    assert university_candidates[0]["max_score_candidate"] == 100
