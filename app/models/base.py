"""模型基类与混入：所有新表必须继承 AuditMixin 获得审计字段。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class AuditMixin:
    """审计字段混入（created_at/updated_at 自动维护，created_by/updated_by 事件自动填充）。

    新模型写法：class Xxx(AuditMixin, Base): ...
    """

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    created_by: Mapped[int | None] = mapped_column(BigInteger, default=None)
    updated_by: Mapped[int | None] = mapped_column(BigInteger, default=None)
