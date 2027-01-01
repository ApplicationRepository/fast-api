"""接口限流（slowapi + Redis，计数 key 复用项目前缀规范）。

策略：登录 5/分（按 IP，防爆破）；写 30/分、读 120/分（按用户）；全局兜底 60/分（按 IP）。
超限返回 429 统一 {code, msg, data} 格式 + Retry-After 头。
Redis 不可用时 fail-open（swallow_errors），不影响业务。
"""

from urllib.parse import quote_plus

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.context import current_user_id_var

LOGIN_LIMIT = "5/minute"
WRITE_LIMIT = "30/minute"
READ_LIMIT = "120/minute"
DEFAULT_LIMIT = "60/minute"  # 无专项限额的接口（如 health）显式使用


def get_client_ip(request: Request) -> str:
    """真实客户端 IP：流量经 OpenResty 反代，取 X-Forwarded-For 第一跳。"""
    xff = request.headers.get("X-Forwarded-For")
    if xff:
        return xff.split(",")[0].strip()
    return get_remote_address(request)


def user_or_ip(request: Request) -> str:
    """已认证按用户计数，未认证按 IP。"""
    user_id = current_user_id_var.get()
    return f"user:{user_id}" if user_id is not None else f"ip:{get_client_ip(request)}"


def _storage_uri() -> str:
    return (
        f"redis://:{quote_plus(settings.redis_password)}"
        f"@{settings.redis_host}:{settings.redis_port}/{settings.redis_db}"
    )


limiter = Limiter(
    key_func=get_client_ip,
    default_limits=[DEFAULT_LIMIT],
    storage_uri=_storage_uri(),
    # 项目前缀放最前：fast-api:环境:LIMITS:LIMITER/...（便于按项目 scan）
    storage_options={"key_prefix": f"{settings.cache_prefix}:LIMITS"},
    key_prefix="",  # LIMITS 命名空间已表明用途，不再加冗余段
    # 必须关闭：slowapi 头注入不兼容 pydantic 返回值与嵌套路由（会 500）；
    # Retry-After 由 429 统一处理器提供
    headers_enabled=False,
    retry_after="60",
    enabled=settings.rate_limit_enabled,
    swallow_errors=True,
)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"code": 429, "msg": "请求过于频繁，请稍后再试", "data": {"retryAfter": 60}},
        headers={"Retry-After": "60"},
    )
