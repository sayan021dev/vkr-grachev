import importlib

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
