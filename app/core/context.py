"""请求级上下文：当前用户 ID，供审计字段自动填充与业务代码免参取用。"""

from contextvars import ContextVar

current_user_id_var: ContextVar[int | None] = ContextVar("current_user_id", default=None)


def current_user_id() -> int | None:
    """任意位置获取当前登录用户 ID（认证守卫已保证业务路由内必有值）。"""
    return current_user_id_var.get()
