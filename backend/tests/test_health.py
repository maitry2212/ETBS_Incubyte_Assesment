from fastapi.testclient import TestClient
from app.main import create_app
from pydantic import BaseModel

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
    assert "error" in data
    assert data["error"]["code"] == "NOT_FOUND"

def test_validation_error_format():
    # We can add a test route or check validation error on invalid post if needed
    # For now, let's test a sample validation handler with a test endpoint or app override
    pass
