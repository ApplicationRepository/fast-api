from typing import Generic, TypeVar

from pydantic import Field

from app.schemas.base import CamelModel

T = TypeVar("T")


class PageParams(CamelModel):
    """分页查询参数（query），所有列表接口复用。"""

    page: int = Field(default=1, ge=1, description="页码，从 1 开始")
    size: int = Field(default=10, ge=1, le=100, description="每页条数，1-100")


class Page(CamelModel, Generic[T]):
    """统一分页响应结构，data 内嵌 items/total/page/size/pages。"""

    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    @classmethod
    def create(cls, items: list[T], total: int, params: PageParams) -> "Page[T]":
        pages = (total + params.size - 1) // params.size
        return cls(items=items, total=total, page=params.page, size=params.size, pages=pages)
