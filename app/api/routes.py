from datetime import datetime

from fastapi import APIRouter

router = APIRouter(tags=['接口管理'])


@router.get(path="/health")
def health() -> dict[str, str]:
    """健康检查，供负载均衡 / K8s 探针使用。"""
    return {"status": "ok"}


@router.get(path="/now")
def current_time():
    return {"code": 200, "msg": "Success", "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
