import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app


@pytest.fixture
def client():
    settings = Settings(cors_origins=["http://localhost:5173"])
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ecosim-api"}


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [("http://localhost:5173", True), ("https://other.example", False)],
)
def test_cors(client, origin, allowed):
    response = client.get("/api/health", headers={"Origin": origin})
    assert response.headers.get("access-control-allow-origin") == (
        origin if allowed else None
    )

    preflight = client.options("/api/health", headers={
        "Origin": origin, "Access-Control-Request-Method": "GET",
    })
    assert preflight.status_code == (200 if allowed else 400)


@pytest.mark.parametrize(("origin", "method", "header", "allowed"), [
    ("http://localhost:5173", "PATCH", "content-type", True),
    ("http://localhost:5173", "DELETE", "content-type", True),
    ("https://other.example", "POST", "content-type", False),
    ("http://localhost:5173", "PUT", "content-type", False),
    ("http://localhost:5173", "PATCH", "authorization", False),
])
def test_write_preflight_policy(client, origin, method, header, allowed):
    response = client.options("/api/scenarios", headers={
        "Origin": origin, "Access-Control-Request-Method": method,
        "Access-Control-Request-Headers": header,
    })
    assert response.status_code == (200 if allowed else 400)
    assert "access-control-allow-credentials" not in response.headers
