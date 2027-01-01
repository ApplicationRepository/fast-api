"""通用 CRUD 辅助：分页等可复用逻辑。"""

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.schemas.page import PageParams


def paginate(db: Session, stmt: Select, params: PageParams) -> tuple[list, int]:
    """对任意 select 语句分页，返回 (当页记录, 总数)。"""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.offset((params.page - 1) * params.size).limit(params.size)).all()
    return list(rows), total
