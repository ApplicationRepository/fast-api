from fastapi import APIRouter

from app.schemas.response import Response
from app.services import time_service

router = APIRouter(tags=["time"])


@router.get(path="/current-time", response_model=Response[str])
def current_time() -> Response[str]:
    """当前时间（YYYY-MM-DD HH:MM:SS）。"""
    return Response(data=time_service.current_time_str())


@router.get(path="/current-date", response_model=Response[str])
def current_date() -> Response[str]:
    """当前日期（YYYY-MM-DD）。"""
    return Response(data=time_service.current_date_str())
