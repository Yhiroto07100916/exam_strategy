import io

import pandas as pd
from fastapi.testclient import TestClient

import api.main as api


def test_excel_unit_analysis_reflects_question_edit(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "excel-analysis.sqlite3")

    with TestClient(api.app) as client:
        first = client.post(
            "/api/questions",
            json={
                "date": "2026-12-01",
                "exam_name": "12月模試",
                "exam_type": "模試",
                "subject": "数学",
                "unit": "二次関数",
                "correct": True,
                "points": 10,
                "earned_points": 5,
            },
        )
        second = client.post(
            "/api/questions",
            json={
                "date": "2026-12-01",
                "exam_name": "12月模試",
                "exam_type": "模試",
                "subject": "数学",
                "unit": "二次関数",
                "correct": False,
                "points": None,
                "earned_points": None,
            },
        )
        assert first.status_code == 201
        assert second.status_code == 201

        before = client.get("/api/reports/excel")
        assert before.status_code == 200
        before_frame = pd.read_excel(
            io.BytesIO(before.content), sheet_name="単元分析"
        )
        assert before_frame.loc[0, "集計方法"] == "正答数ベース"
        assert before_frame.loc[0, "正答率・得点率"] == 50.0

        updated = client.put(
            f"/api/questions/{second.json()['id']}",
            json={
                "date": "2026-12-01",
                "exam_name": "12月模試",
                "exam_type": "模試",
                "subject": "数学",
                "unit": "二次関数",
                "correct": False,
                "points": 10,
                "earned_points": 8,
            },
        )
        assert updated.status_code == 200

        after = client.get("/api/reports/excel")
        assert after.status_code == 200
        after_frame = pd.read_excel(
            io.BytesIO(after.content), sheet_name="単元分析"
        )
        assert len(after_frame) == 1
        assert after_frame.loc[0, "集計方法"] == "配点ベース"
        assert after_frame.loc[0, "正答率・得点率"] == 65.0
