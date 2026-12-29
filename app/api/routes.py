from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    price: float = Field(ge=0)


class Item(ItemCreate):
    id: int


# 示例用内存存储，实际项目请替换为数据库
_items: dict[int, Item] = {}
_next_id = 1


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """健康检查，供负载均衡 / K8s 探针使用。"""
    return {"status": "ok"}


@router.get("/items", response_model=list[Item], tags=["items"])
def list_items() -> list[Item]:
    return list(_items.values())


@router.post("/items", response_model=Item, status_code=201, tags=["items"])
def create_item(payload: ItemCreate) -> Item:
    global _next_id
    item = Item(id=_next_id, **payload.model_dump())
    _items[_next_id] = item
    _next_id += 1
    return item


@router.get("/items/{item_id}", response_model=Item, tags=["items"])
def get_item(item_id: int) -> Item:
    if item_id not in _items:
        raise HTTPException(status_code=404, detail="Item not found")
    return _items[item_id]


@router.delete("/items/{item_id}", status_code=204, tags=["items"])
def delete_item(item_id: int) -> None:
    if item_id not in _items:
        raise HTTPException(status_code=404, detail="Item not found")
    del _items[item_id]
