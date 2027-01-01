"""统一异常处理：正常与异常响应一律 {code, msg, data} 格式。"""

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def _error_response(
    status_code: int, msg: str, data: object = None, headers: dict | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": status_code, "msg": msg, "data": data},
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    # HTTPException（含 404/405 等）；保留原响应头（如 401 的 WWW-Authenticate）
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _error_response(exc.status_code, str(exc.detail), headers=exc.headers)

    # 请求参数校验失败：明细放 data，便于前端定位字段
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(422, "参数校验失败", data=jsonable_encoder(exc.errors()))

    # 兜底：未处理异常统一 500，细节只进日志不外泄
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("未处理异常: %s %s", request.method, request.url.path)
        return _error_response(500, "服务器内部错误")
