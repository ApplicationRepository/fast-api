from fastapi.testclient import TestClient


def _create(client: TestClient, headers: dict, name: str = "apple", price: float = 3.5) -> dict:
    resp = client.post("/api/v1/items", json={"name": name, "price": price}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["data"]


def test_create_item(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    assert item["id"] == 1
    assert item["name"] == "apple"
    assert item["price"] == 3.5
    assert item["createdAt"] is not None


def test_list_items(client: TestClient, auth_headers: dict):
    _create(client, auth_headers, "a", 1)
    _create(client, auth_headers, "b", 2)
    resp = client.get("/api/v1/items", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    page = body["data"]
    assert len(page["items"]) == 2
    assert page["total"] == 2
    assert page["page"] == 1
    assert page["pages"] == 1


def test_get_item(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    resp = client.get(f"/api/v1/items/{item['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "apple"


def test_get_missing_item_returns_404(client: TestClient, auth_headers: dict):
    assert client.get("/api/v1/items/999", headers=auth_headers).status_code == 404


def test_update_item(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    resp = client.patch(f"/api/v1/items/{item['id']}", json={"price": 9.9}, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["price"] == 9.9
    assert data["name"] == "apple"  # 未传字段保持不变


def test_delete_item(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    resp = client.delete(f"/api/v1/items/{item['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert client.get(f"/api/v1/items/{item['id']}", headers=auth_headers).status_code == 404


def test_create_invalid_item_returns_422(client: TestClient, auth_headers: dict):
    resp = client.post("/api/v1/items", json={"name": "", "price": -1}, headers=auth_headers)
    assert resp.status_code == 422


def test_audit_fields_filled_with_current_user(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    assert item["createdBy"] == 1  # tester 是测试库第一个用户
    assert item["updatedBy"] == 1

    resp = client.patch(f"/api/v1/items/{item['id']}", json={"price": 5.0}, headers=auth_headers)
    data = resp.json()["data"]
    assert data["createdBy"] == 1  # 创建人不随更新变化
    assert data["updatedBy"] == 1


def test_audit_fields_with_overridden_user(client: TestClient):
    from app.api.deps import get_current_user_id
    from app.core.context import current_user_id_var

    async def fake_user() -> int:
        current_user_id_var.set(42)
        return 42

    client.app.dependency_overrides[get_current_user_id] = fake_user
    item = _create(client, {})
    assert item["createdBy"] == 42
    assert item["updatedBy"] == 42
