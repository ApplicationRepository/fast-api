from fastapi.testclient import TestClient


def test_request_id_generated(client: TestClient):
    resp = client.get("/api/v1/health")
    assert resp.headers["x-request-id"]


def test_request_id_echoed(client: TestClient):
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "trace-abc-123"})
    assert resp.headers["x-request-id"] == "trace-abc-123"


def test_response_fields_camel_case(client: TestClient, auth_headers: dict):
    resp = client.post("/api/v1/items", json={"name": "camel", "price": 1}, headers=auth_headers)
    data = resp.json()["data"]
    assert "createdAt" in data and "created_at" not in data
    assert "createdBy" in data and "updatedBy" in data
