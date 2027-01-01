from anyio.to_thread import run_sync
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.cache import cached, invalidate
from app.core.context import current_user_id
from app.core.ratelimit import READ_LIMIT, WRITE_LIMIT, limiter, user_or_ip
from app.crud import user as crud_user
from app.models.user import User
from app.schemas.page import Page, PageParams
from app.schemas.response import Response
from app.schemas.user import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


def _get_or_404(db: Session, user_id: int) -> User:
    user = crud_user.get_user(db=db, user_id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get(path="", response_model=Response[Page[UserOut]])
@limiter.limit(limit_value=READ_LIMIT, key_func=user_or_ip)
@cached(key="users:list:{params.page}:{params.size}")
async def list_users(
    request: Request,
    params: PageParams = Depends(),
    db: Session = Depends(get_db),
) -> Response[Page[UserOut]]:
    rows, total = await run_sync(crud_user.list_users, db, params)
    return Response[Page[UserOut]](
        data=Page[UserOut].create(items=rows, total=total, params=params)
    )


@router.post(path="", response_model=Response[UserOut], status_code=201)
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def create_user(
    request: Request, payload: UserCreate, db: Session = Depends(get_db)
) -> Response[UserOut]:
    exists = await run_sync(crud_user.get_by_username, db, payload.username)
    if exists is not None:
        raise HTTPException(status_code=409, detail="用户名已存在")
    user = await run_sync(crud_user.create_user, db, payload)
    await invalidate("users:*")
    return Response[UserOut](data=user)


@router.get(path="/{userId}", response_model=Response[UserOut])
@limiter.limit(limit_value=READ_LIMIT, key_func=user_or_ip)
@cached(key="users:{userId}")
async def get_user(
    request: Request,
    userId: int,
    db: Session = Depends(get_db),
) -> Response[UserOut]:
    user = await run_sync(_get_or_404, db, userId)
    return Response[UserOut](data=user)


@router.patch(path="/{userId}", response_model=Response[UserOut])
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def update_user(
    request: Request, userId: int, payload: UserUpdate, db: Session = Depends(get_db)
) -> Response[UserOut]:
    user = await run_sync(_get_or_404, db, userId)
    if payload.username is not None and payload.username != user.username:
        exists = await run_sync(crud_user.get_by_username, db, payload.username)
        if exists is not None:
            raise HTTPException(status_code=409, detail="用户名已存在")
    user = await run_sync(crud_user.update_user, db, user, payload)
    await invalidate("users:*")
    return Response[UserOut](data=user)


@router.delete(path="/{userId}", response_model=Response[None])
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def delete_user(
    request: Request,
    userId: int,
    db: Session = Depends(get_db),
) -> Response[None]:
    # 免参取当前用户：路由级认证守卫已写入请求上下文
    if userId == current_user_id():
        raise HTTPException(status_code=400, detail="不能删除当前登录账号")
    user = await run_sync(_get_or_404, db, userId)
    await run_sync(crud_user.delete_user, db, user)
    await invalidate("users:*")
    return Response()
