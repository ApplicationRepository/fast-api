from fastapi.testclient import TestClient


def test_404_wrapped(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/items/999", headers=auth_headers)
    assert resp.status_code == 404
    assert resp.json() == {"code": 404, "msg": "Item not found", "data": None}


def test_unknown_route_wrapped(client: TestClient):
    resp = client.get("/api/v1/no-such-route")
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == 404
    assert body["data"] is None


def test_401_wrapped_with_auth_header(client: TestClient):
    resp = client.get("/api/v1/items")
    assert resp.status_code == 401
    assert resp.json()["code"] == 401
    assert resp.headers["www-authenticate"] == "Bearer"


def test_422_wrapped_with_details(client: TestClient, auth_headers: dict):
    resp = client.post("/api/v1/items", json={"name": "", "price": -1}, headers=auth_headers)
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == 422
    assert body["msg"] == "参数校验失败"
    assert isinstance(body["data"], list) and body["data"]  # 校验明细在 data


def test_login_error_wrapped(client: TestClient):
    resp = client.post("/api/v1/auth/login", json={"username": "tester", "password": "bad-pass"})
    assert resp.status_code == 401
    body = resp.json()
    assert body["code"] == 401
    assert body["msg"] == "用户名或密码错误"
