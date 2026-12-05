from fastapi.testclient import TestClient

import api.main as api


def test_target_allocation_rejects_duplicate_subjects(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "duplicate-target-subjects.sqlite3")

    subjects = [
        {"subject": "数学", "current_score": 60, "max_score": 100, "weight": 1},
        {"subject": "数学", "current_score": 70, "max_score": 100, "weight": 2},
    ]

    with TestClient(api.app) as client:
        response = client.post(
            "/api/targets/allocate",
            json={"target_total": 150, "subjects": subjects},
        )

    assert response.status_code == 422
    assert any(
        "科目を重複して指定できません" in error["msg"]
        for error in response.json()["detail"]
    )


def test_university_target_allocation_rejects_duplicate_subjects(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(api, "DB", tmp_path / "university-duplicate-target-subjects.sqlite3")
    headers = {"X-Exam-Mode": "university"}
    subjects = [
        {
            "subject": "数学IA",
            "current_score": 120,
            "max_score": 200,
            "weight": 1,
        },
        {
            "subject": "数学IA",
            "current_score": 130,
            "max_score": 200,
            "weight": 2,
        },
    ]

    with TestClient(api.app) as client:
        response = client.post(
            "/api/targets/allocate",
            headers=headers,
            json={"target_total": 250, "subjects": subjects},
        )

    assert response.status_code == 422
    assert any(
        "科目を重複して指定できません" in error["msg"]
        for error in response.json()["detail"]
    )



def test_target_allocation_rejects_duplicates_after_whitespace_normalization(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        api, "DB", tmp_path / "normalized-duplicate-target-subjects.sqlite3"
    )
    subjects = [
        {"subject": "数学", "current_score": 60, "max_score": 100, "weight": 1},
        {"subject": " 数学 ", "current_score": 70, "max_score": 100, "weight": 2},
    ]

    with TestClient(api.app) as client:
        response = client.post(
            "/api/targets/allocate",
            json={"target_total": 150, "subjects": subjects},
        )

    assert response.status_code == 422
    assert any(
        "科目を重複して指定できません" in error["msg"]
        for error in response.json()["detail"]
    )
