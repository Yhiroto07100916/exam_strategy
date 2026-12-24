import io

import pandas as pd
from fastapi.testclient import TestClient

import api.main as api


def test_score_delete_refreshes_excel_score_and_analysis_sheets(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "score-delete-excel-report.sqlite3")

    with TestClient(api.app) as client:
        first = client.post(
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
        second = client.post(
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
        assert first.status_code == 201
        assert second.status_code == 201

        deleted = client.delete(f"/api/scores/{second.json()['id']}")
        assert deleted.status_code == 204
        assert len(client.get("/api/scores").json()) == 1

        report = client.get("/api/reports/excel")
        assert report.status_code == 200

        workbook = io.BytesIO(report.content)
        scores = pd.read_excel(workbook, sheet_name="成績データ")
        workbook.seek(0)
        subjects = pd.read_excel(workbook, sheet_name="科目分析")
        workbook.seek(0)
        exam_types = pd.read_excel(workbook, sheet_name="試験種別分析")

        assert len(scores) == 1
        assert scores.iloc[0]["exam_name"] == "10月模試"
        assert scores.iloc[0]["score"] == 60

        assert len(subjects) == 1
        subject = subjects.iloc[0]
        assert subject["科目"] == "数学"
        assert subject["平均得点率"] == 60.0
        assert subject["最高得点率"] == 60.0
        assert subject["最低得点率"] == 60.0

        assert len(exam_types) == 1
        exam = exam_types.iloc[0]
        assert exam["最新試験"] == "10月模試"
        assert exam["最新得点率"] == 60.0
