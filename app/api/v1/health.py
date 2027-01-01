from fastapi import APIRouter

from app.schemas.response import Response

router = APIRouter(tags=["health"])


@router.get(path="/health", response_model=Response[None])
def health() -> Response[None]:
    """健康检查，供负载均衡 / K8s 探针使用。"""
    return Response()
