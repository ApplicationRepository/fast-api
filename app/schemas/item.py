from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel


class ItemCreate(CamelModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    price: float = Field(ge=0)


class ItemUpdate(CamelModel):
    """部分更新：只传需要修改的字段。"""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    price: float | None = Field(default=None, ge=0)


class ItemOut(CamelModel):
    """字段名与 ORM 一致（下划线），响应序列化时自动转驼峰。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    price: float
    created_at: datetime
    updated_at: datetime
    created_by: int | None
    updated_by: int | None
