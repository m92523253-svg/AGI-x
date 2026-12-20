from fastapi.testclient import TestClient
from app.main import app
from app.config import settings

def test_bearer_token_is_enforced(monkeypatch):
    monkeypatch.setattr(settings, "api_access_token", "test-secret")
    client = TestClient(app)
    assert client.get("/health").status_code == 401
    assert client.get("/health", headers={"Authorization":"Bearer wrong"}).status_code == 401
    assert client.get("/health", headers={"Authorization":"Bearer test-secret"}).status_code == 200

def test_production_fails_closed_without_token(monkeypatch):
    monkeypatch.setattr(settings, "api_access_token", None)
    monkeypatch.setattr(settings, "app_environment", "production")
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 503
    monkeypatch.setattr(settings, "app_environment", "development")
