from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app())


def test_health(client: TestClient):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_now(client: TestClient):
    resp = client.get("/api/v1/now")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["msg"] == "Success"
    # data 应为 "YYYY-MM-DD HH:MM:SS" 格式的当前时间
    parsed = datetime.strptime(body["data"], "%Y-%m-%d %H:%M:%S")
    assert abs((datetime.now() - parsed).total_seconds()) < 60


def test_removed_items_endpoints_return_404(client: TestClient):
    assert client.get("/api/v1/items").status_code == 404
