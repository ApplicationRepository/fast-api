"""审计字段自动填充：任何继承 AuditMixin 的模型，flush 时自动写操作人。

操作人来自请求上下文（get_current_user_id 认证后设置）；
脚本/后台任务等无请求上下文的场景为 NULL。
"""

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.context import current_user_id_var
from app.models.base import AuditMixin


@event.listens_for(Session, "before_flush")
def fill_audit_fields(session: Session, flush_context, instances) -> None:
    user_id = current_user_id_var.get()
    for obj in session.new:
        if isinstance(obj, AuditMixin):
            if obj.created_by is None:
                obj.created_by = user_id
            obj.updated_by = user_id
    for obj in session.dirty:
        if isinstance(obj, AuditMixin) and session.is_modified(obj):
            obj.updated_by = user_id
