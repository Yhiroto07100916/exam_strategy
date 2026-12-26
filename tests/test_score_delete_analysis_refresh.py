from fastapi.testclient import TestClient

import api.main as api


def test_score_delete_refreshes_api_analysis_and_target_gap(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "score-delete-analysis.sqlite3")

    with TestClient(api.app) as client:
        older = client.post(
            "/api/scores",
            json={
                "date": "2026-10-01",
                "exam_name": "10月模試",
                "exam_type": "模試",
                "subject": "数学",
                "score": 60,
                "max_score": 100,
            },
        )
        latest = client.post(
            "/api/scores",
            json={
                "date": "2026-11-01",
                "exam_name": "11月模試",
                "exam_type": "模試",
                "subject": "数学",
                "score": 90,
                "max_score": 100,
            },
        )
        assert older.status_code == 201
        assert latest.status_code == 201

        settings = client.put(
            "/api/settings",
            json={
                "profile": {},
                "target": {
                    "subjects": {
                        "数学": {"target_score": 75, "max_score": 100}
                    }
                },
            },
        )
        assert settings.status_code == 200

        before = client.get("/api/analysis").json()
        before_math = next(
            row for row in before["summary"] if row["subject"] == "数学"
        )
        assert before_math["latest_score"] == 90
        assert len(before["target_gaps"]) == 1
        assert before["target_gaps"][0]["subject"] == "数学"
        assert before["target_gaps"][0]["gap"] == -15

        deleted = client.delete(f"/api/scores/{latest.json()['id']}")
        assert deleted.status_code == 204

        after = client.get("/api/analysis").json()
        after_math = next(
            row for row in after["summary"] if row["subject"] == "数学"
        )
        assert after_math["latest_score"] == 60
        assert after_math["latest_date"] == "2026-10-01"
        assert after_math["latest_rate"] == 60
        assert after["latest_exam"]["name"] == "10月模試"
        assert after["latest_exam"]["total"] == 60
        assert after["target_gaps"] == [
            {
                "subject": "数学",
                "current": 60.0,
                "current_max_score": 100.0,
                "current_rate": 60.0,
                "comparable_current": 60.0,
                "target": 75.0,
                "target_max_score": 100.0,
                "gap": 15.0,
                "max_score": 100.0,
            }
        ]
