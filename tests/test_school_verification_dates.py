from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

import api.main as api


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", tmp_path / "school-verification-date.sqlite3")
    return TestClient(api.app)


def verified_rule_payload(verified_on):
    return {
        "admission_year": 2027,
        "course": "普通科",
        "selection_type": "一般選抜",
        "verification_status": "確認済み",
        "official_source_url": (
            "https://www.kyoiku.metro.tokyo.lg.jp/admission/"
            "high_school/exam/release20260917_r9yoko"
        ),
        "verified_on": verified_on,
        "rule_data": {
            "scoring_model": {
                "model_version": "weighted_components_v1",
                "exam_subjects": [
                    {
                        "subject": "数学",
                        "raw_max_score": 100,
                        "contribution_max_score": 100,
                        "source_page": 1,
                    }
                ],
                "fixed_components": [],
            }
        },
    }


def japan_today():
    return datetime.now(timezone(timedelta(hours=9))).date()


def test_future_school_verification_date_is_rejected_without_mutating_rule(
    tmp_path, monkeypatch
):
    today = japan_today().isoformat()
    future = (japan_today() + timedelta(days=1)).isoformat()

    with make_client(tmp_path, monkeypatch) as client:
        school = client.post(
            "/api/schools",
            json={
                "name": "確認日検証高校",
                "prefecture": "東京都",
                "school_type": "公立",
            },
        )
        assert school.status_code == 201
        school_id = school.json()["id"]

        rejected_create = client.post(
            f"/api/schools/{school_id}/rules",
            json=verified_rule_payload(future),
        )
        assert rejected_create.status_code == 422
        assert client.get("/api/schools").json()[0]["rules"] == []

        created = client.post(
            f"/api/schools/{school_id}/rules",
            json=verified_rule_payload(today),
        )
        assert created.status_code == 201
        rule_id = created.json()["id"]

        rejected_update = client.put(
            f"/api/school-rules/{rule_id}",
            json=verified_rule_payload(future),
        )
        assert rejected_update.status_code == 422

        saved = client.get("/api/schools").json()[0]["rules"]
        assert len(saved) == 1
        assert saved[0]["id"] == rule_id
        assert saved[0]["verified_on"] == today
        assert saved[0]["verification_status"] == "確認済み"


def test_backup_restore_rejects_future_school_verification_date_before_replacement(
    tmp_path, monkeypatch
):
    today = japan_today().isoformat()
    future = (japan_today() + timedelta(days=1)).isoformat()

    with make_client(tmp_path, monkeypatch) as client:
        school = client.post(
            "/api/schools",
            json={
                "name": "復元保護テスト高校",
                "prefecture": "神奈川県",
                "school_type": "公立",
            },
        )
        assert school.status_code == 201
        school_id = school.json()["id"]

        created = client.post(
            f"/api/schools/{school_id}/rules",
            json=verified_rule_payload(today),
        )
        assert created.status_code == 201
        rule_id = created.json()["id"]

        backup = client.get("/api/backup").json()
        backup["confirm_replace"] = True
        backup["school_rules"][0]["verified_on"] = future

        restored = client.post("/api/backup/restore", json=backup)
        assert restored.status_code == 422

        saved_schools = client.get("/api/schools").json()
        assert len(saved_schools) == 1
        assert saved_schools[0]["id"] == school_id
        assert len(saved_schools[0]["rules"]) == 1
        assert saved_schools[0]["rules"][0]["id"] == rule_id
        assert saved_schools[0]["rules"][0]["verified_on"] == today
