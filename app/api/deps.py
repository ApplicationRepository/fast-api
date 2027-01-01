"""公共依赖注入：跨路由共享的依赖放这里（DB session、当前用户、分页参数等）。"""

from collections.abc import Generator

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.core.context import current_user_id_var
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User

# Swagger Authorize 手动粘贴 accessToken（无需 OAuth2 自动授权流程）
bearer_scheme = HTTPBearer(auto_error=False, description="粘贴登录接口返回的 data.accessToken")


def get_settings() -> Settings:
    """示例依赖：注入应用配置。"""
    return settings


def get_db() -> Generator[Session, None, None]:
    """每请求一个 DB session，结束自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> int:
    """解析 JWT 返回当前用户 ID（审计字段来源）；无效/过期/禁用返回 401。

    必须是 async：同步依赖在线程池执行，ContextVar 设置无法传回请求上下文。
    """
    credentials_error = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise credentials_error
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise credentials_error from None
    user = db.get(entity=User, ident=user_id)
    if user is None or not user.is_active:
        raise credentials_error
    current_user_id_var.set(user.id)  # 供审计字段自动填充
    return user.id
