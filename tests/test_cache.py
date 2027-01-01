"""缓存行为测试：命中缓存 + 写接口联动失效（内存后端，逻辑与 Redis 一致）。"""

import asyncio

from cashews import cache as cashews_cache
from fastapi.testclient import TestClient

from app.core.cache import cached
from app.crud import item as crud_item
from app.schemas.item import ItemCreate


def test_cached_global_prefix_and_override(client: TestClient):
    @cached(key="demo:{x}")  # 不传 prefix → 全局前缀
    async def global_fn(x: int) -> int:
        return x

    @cached(key="demo:{x}", prefix="custom")  # 显式 prefix → 覆盖全局
    async def custom_fn(x: int) -> int:
        return x

    async def run():
        await global_fn(1)
        await custom_fn(1)
        assert await cashews_cache.get("fast-api:dev:CACHE:v1:demo:1") == 1
        assert await cashews_cache.get("custom:demo:1") == 1

    asyncio.run(run())


def _create(client: TestClient, headers: dict, name: str = "a", price: float = 1) -> dict:
    resp = client.post("/api/v1/items", json={"name": name, "price": price}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["data"]


def test_list_cache_hit_and_write_invalidation(client: TestClient, auth_headers: dict):
    _create(client, auth_headers)
    assert client.get("/api/v1/items", headers=auth_headers).json()["data"]["total"] == 1

    # 绕过 API 直接写库：缓存未失效，列表应仍是旧值（证明命中缓存）
    with client.app.state.testing_session() as db:
        crud_item.create_item(db, ItemCreate(name="direct", price=2))
    assert client.get("/api/v1/items", headers=auth_headers).json()["data"]["total"] == 1

    # 走 API 写入：触发失效，列表应反映全部数据
    _create(client, auth_headers, "via-api", 3)
    assert client.get("/api/v1/items", headers=auth_headers).json()["data"]["total"] == 3


def test_detail_cache_hit_and_patch_invalidation(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    url = f"/api/v1/items/{item['id']}"
    assert client.get(url, headers=auth_headers).json()["data"]["price"] == 1

    with client.app.state.testing_session() as db:
        obj = crud_item.get_item(db, item["id"])
        obj.price = 99
        db.commit()
    assert client.get(url, headers=auth_headers).json()["data"]["price"] == 1  # 缓存旧值

    client.patch(url, json={"price": 5}, headers=auth_headers)
    assert client.get(url, headers=auth_headers).json()["data"]["price"] == 5  # 已失效


def test_delete_invalidates_list(client: TestClient, auth_headers: dict):
    item = _create(client, auth_headers)
    assert client.get("/api/v1/items", headers=auth_headers).json()["data"]["total"] == 1
    client.delete(f"/api/v1/items/{item['id']}", headers=auth_headers)
    assert client.get("/api/v1/items", headers=auth_headers).json()["data"]["total"] == 0


def test_users_write_invalidates_cache(client: TestClient, auth_headers: dict):
    assert client.get("/api/v1/users", headers=auth_headers).json()["data"]["total"] == 1
    client.post(
        "/api/v1/users",
        json={"username": "cache-user", "password": "cache-pass-123"},
        headers=auth_headers,
    )
    assert client.get("/api/v1/users", headers=auth_headers).json()["data"]["total"] == 2
