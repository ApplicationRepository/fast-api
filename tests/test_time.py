from datetime import datetime

from fastapi.testclient import TestClient


def test_current_time(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/current-time", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["msg"] == "Success"
    # data 应为 "YYYY-MM-DD HH:MM:SS" 格式的当前时间
    parsed = datetime.strptime(body["data"], "%Y-%m-%d %H:%M:%S")
    assert abs((datetime.now() - parsed).total_seconds()) < 60


def test_current_date(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/current-date", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["msg"] == "Success"
    parsed = datetime.strptime(body["data"], "%Y-%m-%d")
    assert parsed.date() == datetime.now().date()
