import importlib

import pytest
from fastapi.testclient import TestClient


def test_api_demo_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("KII_DB_PATH", str(tmp_path / "test.db"))
    import app.main as main
    importlib.reload(main)
    with TestClient(main.app) as client:
        assert client.get("/api/health").status_code == 200
        objects = client.get("/api/objects").json()
        assert objects[0]["name"] == "КС-Тест-01"

        extended_history = client.get("/api/objects/1/assessments?mode=extended").json()
        assert [item["label"] for item in extended_history] == ["T0", "T1", "T2"]
        assert extended_history[1]["score"] < extended_history[0]["score"] < extended_history[2]["score"]

        fstec_history = client.get("/api/objects/1/assessments?mode=fstec").json()
        assert [item["label"] for item in fstec_history] == ["T0", "T1", "T2"]
        assert fstec_history[-1]["score"] == 1.0
        assert fstec_history[-1]["profile_id"] == "fstec_2025"

        extended_metrics = client.get("/api/objects/1/metrics?mode=extended").json()
        fstec_metrics = client.get("/api/objects/1/metrics?mode=fstec").json()
        assert len(extended_metrics) == 30
        assert len(fstec_metrics) == 16

        response = client.post(
            "/api/assessments",
            json={"object_id": 1, "mode": "extended", "label": "Проверка"},
        )
        assert response.status_code == 201
        assert response.json()["recommendations"] is not None

        response = client.post("/api/demo/load/t0?object_id=1&mode=fstec")
        assert response.status_code == 200
        assert response.json()["mode"] == "fstec"


def test_api_import_validates_values(tmp_path, monkeypatch):
    monkeypatch.setenv("KII_DB_PATH", str(tmp_path / "test-import.db"))
    import app.main as main
    importlib.reload(main)
    with TestClient(main.app) as client:
        payload = {
            "object_id": 1,
            "mode": "extended",
            "content": "metric_id,raw_value,status\nr2_mfa,150,observed\n",
            "confirm": False,
        }
        response = client.post("/api/import/csv", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["recognized"] == 0
        assert body["errors"]


@pytest.fixture
def api_app(tmp_path, monkeypatch):
    monkeypatch.setenv("KII_DB_PATH", str(tmp_path / "test.db"))
    import app.main as main
    return importlib.reload(main)


def test_api_demo_missing_replaces_only_selected_mode_and_survives_restart(api_app):
    with TestClient(api_app.app) as client:
        fresh_id = client.post("/api/objects", json={"name": "Контроль", "type": "Тест"}).json()["id"]
        assert client.post(f"/api/demo/load/missing?object_id={fresh_id}").status_code == 200
        direct = client.post("/api/assessments", json={"object_id": fresh_id}).json()

        assert client.post("/api/demo/load/t2?object_id=1&mode=fstec").status_code == 200
        assert client.post("/api/demo/load/t2?object_id=1").status_code == 200
        assert client.post("/api/demo/load/missing?object_id=1").status_code == 200
        result = client.post("/api/assessments", json={"object_id": 1, "label": "Missing"}).json()
        assert (result["score"], result["coverage"]) == (direct["score"], direct["coverage"])
        assert (result["score"], result["coverage"]) == (0.921183, 0.589119)
        assert result["status_label"] == "Недостаточно данных"
        fstec = client.post("/api/assessments", json={"object_id": 1, "mode": "fstec"}).json()
        assert (fstec["score"], fstec["coverage"]) == (1, 1)

    with TestClient(api_app.app) as client:
        result = client.post("/api/assessments", json={"object_id": 1}).json()
        assert (result["score"], result["coverage"]) == (0.921183, 0.589119)


def test_api_demo_replacement_and_import_roll_back_on_write_error(api_app):
    with TestClient(api_app.app, raise_server_exceptions=False) as client:
        snapshot = api_app.repository.get_metric_values(1)
        with api_app.repository.connect() as db:
            db.execute("""
                CREATE TRIGGER fail_metric_write BEFORE INSERT ON metric_values
                WHEN NEW.metric_id = 'r2_mfa'
                BEGIN
                    SELECT RAISE(ABORT, 'simulated write failure');
                END
            """)
        assert client.post("/api/demo/load/missing?object_id=1").status_code == 500
        assert api_app.repository.get_metric_values(1) == snapshot

        response = client.post("/api/import/csv", json={
            "object_id": 1, "confirm": True,
            "content": "metric_id,raw_value\nr2_password_policy,0\nr2_mfa,0\n",
        })
        assert response.status_code == 500
        assert api_app.repository.get_metric_values(1) == snapshot


def test_api_oil_profile_import_and_history_are_isolated(api_app):
    with TestClient(api_app.app) as client:
        profiles = {profile["profile_id"]: profile for profile in client.get("/api/profiles").json()}
        assert "oil_pumping" in profiles
        response = client.post("/api/objects", json={
            "name": "НПС-Тест-01", "type": "Нефтеперекачивающая станция", "profile_id": "oil_pumping",
        })
        assert response.status_code == 201
        obj = response.json()
        object_id = obj["id"]
        assert client.get(f"/api/objects/{object_id}").json() == obj
        assert client.get("/api/objects").json()[-1] == obj
        metrics = client.get(f"/api/objects/{object_id}/metrics").json()
        gas = client.get("/api/objects/1/metrics").json()
        assert len(metrics) == 8
        assert {row["definition"]["metric_id"] for row in metrics}.isdisjoint(
            row["definition"]["metric_id"] for row in gas
        )
        initial = client.post("/api/assessments", json={"object_id": object_id}).json()
        assert initial["status_label"] == "Недостаточно данных"
        payload = {
            "object_id": object_id, "confirm": True,
            "content": "metric_id,raw_value\nnp_r1_pump_asset_register,80\nnp_r1_shift_change_log,1\n",
        }
        assert client.post("/api/import/csv", json=payload).json()["confirmed"]
        payload["content"] = "metric_id,raw_value\nnp_r1_pump_asset_register,90\n"
        assert client.post("/api/import/csv", json=payload).json()["confirmed"]
        assert client.post(f"/api/demo/load/t2?object_id={object_id}").status_code == 400
        updated = client.get(f"/api/objects/{object_id}/metrics").json()
        values = {row["definition"]["metric_id"]: row["value"]["raw_value"] for row in updated}
        assert values["np_r1_pump_asset_register"] == 90
        assert values["np_r1_shift_change_log"] is True
        imported = client.post("/api/assessments", json={"object_id": object_id, "label": "Импорт CSV"}).json()
        fstec = client.post("/api/assessments", json={"object_id": object_id, "mode": "fstec"}).json()
        history_url = f"/api/objects/{object_id}/assessments"
        assert [a["id"] for a in client.get(history_url + "?mode=extended").json()] == [initial["id"], imported["id"]]
        assert [a["id"] for a in client.get(history_url + "?mode=fstec").json()] == [fstec["id"]]
        assert client.get("/api/objects/1/metrics").json() == gas

    with TestClient(api_app.app) as client:
        assert [a["id"] for a in client.get(history_url).json()] == [initial["id"], imported["id"], fstec["id"]]
