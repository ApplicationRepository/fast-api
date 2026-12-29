import pytest
from fastapi.testclient import TestClient

from app.api import routes
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_store():
    """每个用例前清空内存存储，保证用例隔离。"""
    routes._items.clear()
    routes._next_id = 1
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app())


def test_health(client: TestClient):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_get_item(client: TestClient):
    resp = client.post("/api/v1/items", json={"name": "apple", "price": 3.5})
    assert resp.status_code == 201
    item = resp.json()
    assert item["id"] == 1
    assert item["name"] == "apple"

    resp = client.get(f"/api/v1/items/{item['id']}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "apple"


def test_list_items(client: TestClient):
    client.post("/api/v1/items", json={"name": "a", "price": 1})
    client.post("/api/v1/items", json={"name": "b", "price": 2})
    resp = client.get("/api/v1/items")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_get_missing_item_returns_404(client: TestClient):
    assert client.get("/api/v1/items/999").status_code == 404


def test_delete_item(client: TestClient):
    item = client.post("/api/v1/items", json={"name": "a", "price": 1}).json()
    assert client.delete(f"/api/v1/items/{item['id']}").status_code == 204
    assert client.get(f"/api/v1/items/{item['id']}").status_code == 404


def test_create_invalid_item_returns_422(client: TestClient):
    resp = client.post("/api/v1/items", json={"name": "", "price": -1})
    assert resp.status_code == 422
