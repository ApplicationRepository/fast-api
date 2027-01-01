from fastapi.testclient import TestClient


def _create_user(client: TestClient, headers: dict, username: str = "alice") -> dict:
    resp = client.post(
        "/api/v1/users",
        json={"username": username, "password": "alice-pass-123"},
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()["data"]


def test_create_user_no_password_leak(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    assert user["username"] == "alice"
    assert user["isActive"] is True
    assert "password" not in user
    assert "hashedPassword" not in user
    assert "hashed_password" not in user


def test_user_audit_fields(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    assert user["createdBy"] == 1  # tester 创建
    assert user["updatedBy"] == 1
    assert user["createdAt"] and user["updatedAt"]

    resp = client.patch(
        f"/api/v1/users/{user['id']}", json={"isActive": False}, headers=auth_headers
    )
    data = resp.json()["data"]
    assert data["createdBy"] == 1  # 创建人不变
    assert data["updatedBy"] == 1


def test_create_duplicate_username_409(client: TestClient, auth_headers: dict):
    _create_user(client, auth_headers)
    resp = client.post(
        "/api/v1/users",
        json={"username": "alice", "password": "another-pass-123"},
        headers=auth_headers,
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == 409


def test_get_user(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    resp = client.get(f"/api/v1/users/{user['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "alice"


def test_get_missing_user_404(client: TestClient, auth_headers: dict):
    assert client.get("/api/v1/users/999", headers=auth_headers).status_code == 404


def test_update_password_then_login(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    resp = client.patch(
        f"/api/v1/users/{user['id']}",
        json={"password": "new-pass-456"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    login = client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "new-pass-456"}
    )
    assert login.status_code == 200


def test_update_is_active(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    resp = client.patch(
        f"/api/v1/users/{user['id']}", json={"isActive": False}, headers=auth_headers
    )
    assert resp.json()["data"]["isActive"] is False
    # 禁用后登录被拒
    login = client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "alice-pass-123"}
    )
    assert login.status_code == 403


def test_delete_user(client: TestClient, auth_headers: dict):
    user = _create_user(client, auth_headers)
    resp = client.delete(f"/api/v1/users/{user['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert client.get(f"/api/v1/users/{user['id']}", headers=auth_headers).status_code == 404


def test_cannot_delete_self(client: TestClient, auth_headers: dict):
    resp = client.delete("/api/v1/users/1", headers=auth_headers)  # tester 自己
    assert resp.status_code == 400


def test_users_requires_auth(client: TestClient):
    assert client.get("/api/v1/users").status_code == 401
