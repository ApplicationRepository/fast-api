from fastapi.testclient import TestClient


def _seed(client: TestClient, headers: dict, n: int) -> None:
    for i in range(n):
        resp = client.post("/api/v1/items", json={"name": f"item-{i}", "price": i}, headers=headers)
        assert resp.status_code == 201


def test_pagination_middle_page(client: TestClient, auth_headers: dict):
    _seed(client, auth_headers, 15)
    resp = client.get("/api/v1/items?page=2&size=5", headers=auth_headers)
    page = resp.json()["data"]
    assert len(page["items"]) == 5
    assert page["total"] == 15
    assert page["page"] == 2
    assert page["size"] == 5
    assert page["pages"] == 3
    assert page["items"][0]["name"] == "item-5"


def test_pagination_beyond_last_page(client: TestClient, auth_headers: dict):
    _seed(client, auth_headers, 3)
    resp = client.get("/api/v1/items?page=99&size=10", headers=auth_headers)
    page = resp.json()["data"]
    assert page["items"] == []
    assert page["total"] == 3


def test_pagination_invalid_params(client: TestClient, auth_headers: dict):
    assert client.get("/api/v1/items?page=0", headers=auth_headers).status_code == 422
    assert client.get("/api/v1/items?size=0", headers=auth_headers).status_code == 422
    assert client.get("/api/v1/items?size=101", headers=auth_headers).status_code == 422


def test_users_pagination_reuses_same_format(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/users?page=1&size=10", headers=auth_headers)
    page = resp.json()["data"]
    assert set(page.keys()) == {"items", "total", "page", "size", "pages"}
    assert page["total"] >= 1  # 至少有 tester
