from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.v1.router import api_router
from app.core.cache import setup_cache
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import request_logging_middleware
from app.core.ratelimit import limiter, rate_limit_exceeded_handler
from app.db import audit  # noqa: F401  注册审计字段自动填充事件


def create_app() -> FastAPI:
    setup_logging()
    setup_cache()
    application = FastAPI(title=settings.app_name, debug=settings.debug)
    application.state.limiter = limiter
    application.add_middleware(SlowAPIMiddleware)
    application.add_exception_handler(
        exc_class_or_status_code=RateLimitExceeded, handler=rate_limit_exceeded_handler
    )
    application.middleware("http")(request_logging_middleware)
    application.include_router(api_router, prefix=settings.api_prefix)
    register_exception_handlers(application)
    # CORS 最后添加 = 最外层：预检 OPTIONS 先于认证/限流应答，错误响应也带 CORS 头
    if settings.cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID", "Retry-After"],
            max_age=600,
        )
    return application


app = create_app()
