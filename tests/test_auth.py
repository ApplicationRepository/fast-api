from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.core.config import settings
from tests.conftest import TEST_PASSWORD, TEST_USERNAME


def test_login_success(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["data"]["tokenType"] == "bearer"
    assert body["data"]["accessToken"]


def test_login_wrong_password(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": "wrong-pass"},
    )
    assert resp.status_code == 401


def test_login_unknown_user(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "nobody", "password": "whatever-123"},
    )
    assert resp.status_code == 401


def test_login_missing_fields_422(client: TestClient):
    resp = client.post("/api/v1/auth/login", json={"username": TEST_USERNAME})
    assert resp.status_code == 422


def test_protected_endpoint_without_token(client: TestClient):
    assert client.get("/api/v1/items").status_code == 401
    assert client.get("/api/v1/current-time").status_code == 401


def test_protected_endpoint_with_invalid_token(client: TestClient):
    resp = client.get("/api/v1/items", headers={"Authorization": "Bearer not-a-jwt"})
    assert resp.status_code == 401


def test_expired_token_rejected(client: TestClient):
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.secret_key,
        algorithm="HS256",
    )
    resp = client.get("/api/v1/items", headers={"Authorization": f"Bearer {expired}"})
    assert resp.status_code == 401


def test_health_stays_public(client: TestClient):
    assert client.get("/api/v1/health").status_code == 200
