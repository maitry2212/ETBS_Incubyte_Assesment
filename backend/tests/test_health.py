from fastapi.testclient import TestClient
from app.main import create_app

app = create_app()
client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_not_found_error_format():
    response = client.get("/api/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "NOT_FOUND"


def test_validation_error_format():
    response = client.post("/api/auth/register", json={"name": "", "email": "bad", "password": "123"})
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert len(data["error"]["details"]) >= 1
