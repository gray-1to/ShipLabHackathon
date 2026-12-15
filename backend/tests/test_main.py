from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_hello():
    response = client.post(
        "/api/hello",
        json={"name": "Alice"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "こんにちは、Aliceさん！"}


def test_hello_invalid_request():
    response = client.post(
        "/api/hello",
        json={},
    )

    assert response.status_code == 422
