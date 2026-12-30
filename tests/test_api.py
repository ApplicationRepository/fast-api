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
    assert resp.json() == {"code": 200, "msg": "Success", "data": None}


def test_current_time(client: TestClient):
    resp = client.get("/api/v1/current-time")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["msg"] == "Success"
    # data 应为 "YYYY-MM-DD HH:MM:SS" 格式的当前时间
    parsed = datetime.strptime(body["data"], "%Y-%m-%d %H:%M:%S")
    assert abs((datetime.now() - parsed).total_seconds()) < 60


def test_current_date(client: TestClient):
    resp = client.get("/api/v1/current-date")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["msg"] == "Success"
    parsed = datetime.strptime(body["data"], "%Y-%m-%d")
    assert parsed.date() == datetime.now().date()


def test_removed_items_endpoints_return_404(client: TestClient):
    assert client.get("/api/v1/items").status_code == 404
