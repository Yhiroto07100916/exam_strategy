import io

import pandas as pd
from fastapi.testclient import TestClient

import api.main as api


def test_confirmed_ocr_scores_appear_in_excel_report(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "ocr-excel-report.sqlite3")

    with TestClient(api.app) as client:
        confirmed = client.post(
            "/api/import/ocr-confirm",
            json={
                "scores": [
                    {
                        "date": "2026-12-19",
                        "exam_name": "12月模試",
                        "exam_type": "模試",
                        "subject": "数学",
                        "score": 72,
                        "max_score": 100,
                    },
                    {
                        "date": "2026-12-19",
                        "exam_name": "12月模試",
                        "exam_type": "模試",
                        "subject": "英語",
                        "score": 84,
                        "max_score": 100,
                    },
                ]
            },
        )

        assert confirmed.status_code == 200
        assert confirmed.json() == {"imported": 2, "duplicates": 0}

        report = client.get("/api/reports/excel")
        assert report.status_code == 200

        workbook = io.BytesIO(report.content)
        scores = pd.read_excel(workbook, sheet_name="成績データ")
        workbook.seek(0)
        subjects = pd.read_excel(workbook, sheet_name="科目分析")
        workbook.seek(0)
        exam_types = pd.read_excel(workbook, sheet_name="試験種別分析")

        assert len(scores) == 2
        saved_scores = {
            row["subject"]: (row["score"], row["max_score"])
            for _, row in scores.iterrows()
        }
        assert saved_scores == {"数学": (72, 100), "英語": (84, 100)}

        subject_rates = {
            row["科目"]: row["平均得点率"]
            for _, row in subjects.iterrows()
        }
        assert subject_rates == {"数学": 72.0, "英語": 84.0}

        assert len(exam_types) == 2
        assert set(exam_types["試験種別"]) == {"模試"}
        latest_rates = {
            row["科目"]: row["最新得点率"]
            for _, row in exam_types.iterrows()
        }
        assert latest_rates == {"数学": 72.0, "英語": 84.0}
