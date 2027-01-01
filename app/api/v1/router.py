from fastapi import APIRouter, Depends

from app.api.deps import get_current_user_id
from app.api.v1 import auth, health, items, time, users

api_router = APIRouter()
# 公开：健康检查、登录
api_router.include_router(router=health.router)
api_router.include_router(router=auth.router)
# 需认证：其余全部业务路由（router 级统一守卫）
api_router.include_router(router=time.router, dependencies=[Depends(get_current_user_id)])
api_router.include_router(router=items.router, dependencies=[Depends(get_current_user_id)])
api_router.include_router(router=users.router, dependencies=[Depends(get_current_user_id)])
