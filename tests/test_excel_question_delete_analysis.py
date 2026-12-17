import io

import pandas as pd
from fastapi.testclient import TestClient

import api.main as api


def test_excel_unit_analysis_reflects_question_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "excel-question-delete.sqlite3")

    with TestClient(api.app) as client:
        common = {
            "date": "2026-12-10",
            "exam_name": "12月模試",
            "exam_type": "模試",
            "subject": "数学",
            "unit": "二次関数",
        }
        correct = client.post(
            "/api/questions",
            json={
                **common,
                "correct": True,
                "points": 4,
                "earned_points": 4,
            },
        )
        incorrect = client.post(
            "/api/questions",
            json={
                **common,
                "correct": False,
                "points": 6,
                "earned_points": 0,
            },
        )
        assert correct.status_code == 201
        assert incorrect.status_code == 201

        before_response = client.get("/api/reports/excel")
        assert before_response.status_code == 200
        before_analysis = pd.read_excel(
            io.BytesIO(before_response.content), sheet_name="単元分析"
        )
        before_trends = pd.read_excel(
            io.BytesIO(before_response.content), sheet_name="単元推移"
        )
        assert len(before_analysis) == 1
        assert before_analysis.loc[0, "問題数"] == 2
        assert before_analysis.loc[0, "集計方法"] == "配点ベース"
        assert before_analysis.loc[0, "正答率・得点率"] == 40.0
        assert len(before_trends) == 1
        assert before_trends.loc[0, "問題数"] == 2
        assert before_trends.loc[0, "正答率・得点率"] == 40.0

        deleted = client.delete(f"/api/questions/{incorrect.json()['id']}")
        assert deleted.status_code == 204

        after_response = client.get("/api/reports/excel")
        assert after_response.status_code == 200
        after_analysis = pd.read_excel(
            io.BytesIO(after_response.content), sheet_name="単元分析"
        )
        after_trends = pd.read_excel(
            io.BytesIO(after_response.content), sheet_name="単元推移"
        )
        assert len(after_analysis) == 1
        assert after_analysis.loc[0, "問題数"] == 1
        assert after_analysis.loc[0, "集計方法"] == "配点ベース"
        assert after_analysis.loc[0, "正答率・得点率"] == 100.0
        assert len(after_trends) == 1
        assert after_trends.loc[0, "問題数"] == 1
        assert after_trends.loc[0, "正答率・得点率"] == 100.0
        assert len(client.get("/api/questions").json()) == 1

        deleted_last = client.delete(f"/api/questions/{correct.json()['id']}")
        assert deleted_last.status_code == 204

        empty_response = client.get("/api/reports/excel")
        assert empty_response.status_code == 200
        empty_analysis = pd.read_excel(
            io.BytesIO(empty_response.content), sheet_name="単元分析"
        )
        empty_trends = pd.read_excel(
            io.BytesIO(empty_response.content), sheet_name="単元推移"
        )
        assert empty_analysis.empty
        assert empty_trends.empty
