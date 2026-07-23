"""Smoke tests for the dashboard API against a mock hub."""

from fastapi.testclient import TestClient

from skillwaggle.api.main import app

client = TestClient(app)


class TestWithRegisteredHub:
    def test_index(self, registered_hub):
        response = client.get("/")
        assert response.status_code == 200
        assert "<html" in response.text.lower() or "<!doctype" in response.text.lower()

    def test_skills_listing(self, registered_hub):
        response = client.get("/api/skills")
        assert response.status_code == 200
        skills = response.json()
        assert [s["name"] for s in skills] == ["demo-skill"]
        assert skills[0]["installed"] is False
        assert skills[0]["version"] == "0.1.0"

    def test_status(self, registered_hub):
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["registered_root"] == str(registered_hub)
        assert data["hub_exists"] is True
        assert data["platform_version"]

    def test_clients(self, registered_hub):
        response = client.get("/api/clients")
        assert response.status_code == 200
        ids = [c["id"] for c in response.json()]
        assert "acme" in ids
        assert "_TEMPLATE" not in ids

    def test_static_assets(self, registered_hub):
        assert client.get("/static/app.js").status_code == 200


class TestUnregistered:
    def test_skills_returns_503_with_hint(self, isolated_home):
        response = client.get("/api/skills")
        assert response.status_code == 503
        assert "skillwaggle init" in response.json()["error"]

    def test_status_reports_unregistered(self, isolated_home):
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["registered_root"] == ""
        assert data["hub_exists"] is False
