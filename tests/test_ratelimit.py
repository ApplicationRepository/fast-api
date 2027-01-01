"""限流测试：临时开启 limiter（内存存储），验证登录防爆破与 429 统一格式。"""

import pytest
from fastapi.testclient import TestClient
from limits.storage import MemoryStorage

from app.core.ratelimit import limiter


@pytest.fixture()
def limited_client(client: TestClient):
    # 注意：计数走 limiter.limiter（策略对象）内部的 storage，而非 limiter._storage
    strategy = limiter.limiter
    old_storage, old_enabled = strategy.storage, limiter.enabled
    strategy.storage = MemoryStorage()
    limiter.enabled = True
    yield client
    strategy.storage = old_storage
    limiter.enabled = old_enabled


def test_login_success_with_limiter_enabled(limited_client: TestClient):
    # 回归：开启限流时成功登录必须 200（slowapi 头注入与 pydantic 返回值不兼容曾致 500）
    from tests.conftest import TEST_PASSWORD, TEST_USERNAME

    resp = limited_client.post(
        "/api/v1/auth/login", json={"username": TEST_USERNAME, "password": TEST_PASSWORD}
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["accessToken"]


def test_login_brute_force_blocked(limited_client: TestClient):
    for _ in range(5):
        resp = limited_client.post(
            "/api/v1/auth/login", json={"username": "tester", "password": "wrong-pass"}
        )
        assert resp.status_code == 401

    resp = limited_client.post(
        "/api/v1/auth/login", json={"username": "tester", "password": "wrong-pass"}
    )
    assert resp.status_code == 429
    body = resp.json()
    assert body["code"] == 429
    assert body["msg"] == "请求过于频繁，请稍后再试"
    assert body["data"]["retryAfter"] == 60
    assert resp.headers["retry-after"] == "60"


def test_rate_limit_per_ip(limited_client: TestClient):
    # 不同 IP 独立计数：第一个 IP 打满后，第二个 IP 仍可登录
    for _ in range(5):
        limited_client.post(
            "/api/v1/auth/login",
            json={"username": "tester", "password": "wrong-pass"},
            headers={"X-Forwarded-For": "1.1.1.1"},
        )
    resp = limited_client.post(
        "/api/v1/auth/login",
        json={"username": "tester", "password": "wrong-pass"},
        headers={"X-Forwarded-For": "2.2.2.2"},
    )
    assert resp.status_code == 401  # 未被限流（密码错误而非 429）
