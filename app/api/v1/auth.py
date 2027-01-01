from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.ratelimit import LOGIN_LIMIT, limiter
from app.core.security import create_access_token
from app.crud import user as crud_user
from app.schemas.response import Response
from app.schemas.user import LoginRequest, Token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(path="/login", response_model=Response[Token])
@limiter.limit(limit_value=LOGIN_LIMIT)  # 按 IP 5 次/分钟，防暴力破解
def login(
    request: Request, payload: LoginRequest, db: Session = Depends(get_db)
) -> Response[Token]:
    """用户名密码登录（JSON），返回统一包装的驼峰字段 accessToken/tokenType。"""
    user = crud_user.authenticate(db=db, username=payload.username, password=payload.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已禁用")
    return Response(data=Token(access_token=create_access_token(user.id)))
