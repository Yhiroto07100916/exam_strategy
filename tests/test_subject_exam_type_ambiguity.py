from fastapi.testclient import TestClient

import api.main as api


def test_same_subject_and_exam_name_across_exam_types_is_ambiguous_for_target_gap(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(api, "DB", tmp_path / "exam-type-ambiguity.sqlite3")

    with TestClient(api.app) as client:
        for exam_type, score in (("模試", 72), ("定期考査", 85)):
            response = client.post(
                "/api/scores",
                json={
                    "date": "2026-11-01",
                    "exam_name": "11月確認テスト",
                    "exam_type": exam_type,
                    "subject": "数学",
                    "score": score,
                    "max_score": 100,
                },
            )
            assert response.status_code == 201

        settings = client.put(
            "/api/settings",
            json={
                "profile": {},
                "target": {
                    "subjects": {
                        "数学": {"target_score": 80, "max_score": 100}
                    }
                },
            },
        )
        assert settings.status_code == 200

        analysis = client.get("/api/analysis").json()
        math = next(
            item for item in analysis["summary"] if item["subject"] == "数学"
        )

        assert math["latest_ambiguous"] is True
        assert math["latest_score"] is None
        assert math["latest_max"] is None
        assert math["latest_rate"] is None
        assert analysis["target_gaps"] == []

        by_type = {
            item["exam_type"]: item
            for item in analysis["exam_type_summary"]
        }
        assert by_type["模試"]["latest_score"] == 72
        assert by_type["定期考査"]["latest_score"] == 85
