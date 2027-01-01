"""请求日志中间件：结构化字段输出，X-Request-ID 链路追踪。"""

import logging
import time
import uuid

from fastapi import Request
from starlette.responses import Response

logger = logging.getLogger("app.access")


async def request_logging_middleware(request: Request, call_next) -> Response:
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "request",
        extra={
            "rid": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "durationMs": round(duration_ms, 1),
        },
    )
    response.headers["X-Request-ID"] = request_id
    return response
