from typing import Generic, TypeVar

from app.schemas.base import CamelModel

T = TypeVar("T")


class Response(CamelModel, Generic[T]):
    """统一响应包装：{code, msg, data}。"""

    code: int = 200
    msg: str = "Success"
    data: T | None = None
