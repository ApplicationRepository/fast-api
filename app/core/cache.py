"""缓存初始化与统一注解（cashews + Redis）。

用法（类 Java @Cacheable）：
    @cached(key="items:{current_user_id}:{item_id}")          # 全局前缀 + 全局 TTL
    @cached(key="...", prefix="other", ttl=300)               # 按需覆盖
写接口失效：await invalidate("items:*")                        # 自动带全局前缀
注意：cashews 装饰器仅支持 async 函数；同步 CRUD 用 anyio.to_thread.run_sync 执行。
"""

from urllib.parse import quote_plus

from cashews import cache

from app.core.config import settings


def setup_cache() -> None:
    if not settings.cache_enabled:
        cache.setup("mem://")  # 测试/无 Redis 环境退化为进程内存缓存
        return
    url = (
        f"redis://:{quote_plus(settings.redis_password)}"
        f"@{settings.redis_host}:{settings.redis_port}/{settings.redis_db}"
    )
    cache.setup(url)


def cached(key: str, ttl: int | None = None, prefix: str | None = None):
    """统一缓存注解：默认全局前缀/全局 TTL，注解参数可覆盖。

    key 规范：项目:环境:CACHE:版本:业务key（项目前缀永远在最前，便于按项目 scan）。
    """
    return cache(
        ttl=ttl if ttl is not None else settings.cache_ttl_seconds,
        key=key,
        prefix=prefix
        if prefix is not None
        else f"{settings.cache_prefix}:CACHE:{settings.cache_version}",
    )


async def invalidate(pattern: str) -> None:
    """按模式失效缓存，自动拼全局前缀+版本（如 invalidate("items:*")）。"""
    await cache.delete_match(f"{settings.cache_prefix}:CACHE:{settings.cache_version}:{pattern}")
