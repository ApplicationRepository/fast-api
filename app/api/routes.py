from datetime import datetime

from fastapi import APIRouter

router = APIRouter(tags=["接口管理"])


@router.get(path="/health")
def health() -> dict:
    """健康检查，供负载均衡 / K8s 探针使用。"""
    return {"code": 200, "msg": "Success", "data": None}


@router.get(path="/current-time")
def current_time():
    return {"code": 200, "msg": "Success", "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


@router.get(path="/current-date")
def current_date():
    return {"code": 200, "msg": "Success", "data": datetime.now().strftime("%Y-%m-%d")}
