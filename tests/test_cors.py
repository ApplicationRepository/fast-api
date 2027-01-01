from fastapi.testclient import TestClient

ALLOWED = "http://localhost:5173"


def test_preflight_allowed_origin(client: TestClient):
    resp = client.options(
        "/api/v1/items",
        headers={
            "Origin": ALLOWED,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )
    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == ALLOWED
    assert "Authorization" in resp.headers["access-control-allow-headers"]


def test_preflight_disallowed_origin(client: TestClient):
    resp = client.options(
        "/api/v1/items",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in resp.headers


def test_error_response_has_cors_headers(client: TestClient):
    # 401 错误响应也必须带 CORS 头，否则浏览器读不到错误
    resp = client.get("/api/v1/items", headers={"Origin": ALLOWED})
    assert resp.status_code == 401
    assert resp.headers["access-control-allow-origin"] == ALLOWED


def test_expose_headers(client: TestClient):
    resp = client.get("/api/v1/health", headers={"Origin": ALLOWED})
    assert "x-request-id" in resp.headers["access-control-expose-headers"].lower()
