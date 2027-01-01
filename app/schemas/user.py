from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel


class UserCreate(CamelModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(CamelModel):
    """部分更新：只传需要修改的字段。"""

    username: str | None = Field(
        default=None, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_-]+$"
    )
    password: str | None = Field(default=None, min_length=8, max_length=128)
    is_active: bool | None = None


class UserOut(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: int | None
    updated_by: int | None


class LoginRequest(CamelModel):
    username: str
    password: str


class Token(CamelModel):
    access_token: str
    token_type: str = "bearer"
