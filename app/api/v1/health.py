from fastapi import APIRouter, Request

from app.core.ratelimit import DEFAULT_LIMIT, limiter
from app.schemas.response import Response

router = APIRouter(tags=["system"])


@router.get(path="/health", response_model=Response[None])
@limiter.limit(limit_value=DEFAULT_LIMIT)
def health(request: Request) -> Response[None]:
    """健康检查，供负载均衡 / K8s 探针使用。"""
    return Response()
