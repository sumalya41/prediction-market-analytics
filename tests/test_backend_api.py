from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["mode"] == "synthetic"


def test_metadata_endpoint():
    response = client.get("/api/metadata")
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["mode"] == "synthetic"
    assert payload["meta"]["evidence_level"] == "synthetic"
    assert "platforms" in payload["data"]


def test_overview_endpoint():
    response = client.get("/api/overview")
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["mode"] == "synthetic"
    assert "data" in payload
    assert "country_count" in payload["data"]


def test_geography_countries_endpoint():
    response = client.get("/api/geography/countries?limit=5")
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["evidence_level"] == "synthetic"
    assert len(payload["data"]) <= 5


def test_regulation_endpoint_includes_synthetic_warning():
    response = client.get("/api/regulation?limit=5")
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["evidence_level"] == "synthetic"
    assert payload["data"]
