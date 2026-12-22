from fastapi.testclient import TestClient

import api.main as api


def test_target_allocation_keeps_current_total_when_every_subject_is_at_maximum(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        api, "DB", tmp_path / "target-allocation-all-at-maximum.sqlite3"
    )

    subjects = [
        {
            "subject": "数学",
            "current_score": 100,
            "max_score": 100,
            "weight": 3,
        },
        {
            "subject": "英語",
            "current_score": 80,
            "max_score": 80,
            "weight": 1,
        },
    ]

    with TestClient(api.app) as client:
        response = client.post(
            "/api/targets/allocate",
            json={"target_total": 150, "subjects": subjects},
        )

    assert response.status_code == 200
    result = response.json()

    assert result["already_at_or_above_goal"] is True
    assert result["current_total"] == 180
    assert result["planned_total"] == 180
    assert result["maximum_total"] == 180
    assert result["planned_total"] == sum(
        item["target_score"] for item in result["subjects"]
    )

    for item in result["subjects"]:
        assert item["current_score"] == item["target_score"]
        assert item["target_score"] == item["max_score"]
        assert item["increase"] == 0
