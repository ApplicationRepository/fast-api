from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """应用配置，支持环境变量（前缀 APP_）和 .env 文件。"""

    app_name: str = "fast-api"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # 数据库：本地默认走 SSH 隧道（127.0.0.1:3306），k3s 内走 172.18.0.1:3306
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "fast_api"
    db_password: str = ""
    db_name: str = "fast_api"

    # JWT 认证：生产必须通过 APP_SECRET_KEY 注入强随机密钥
    secret_key: str = "dev-only-insecure-secret"
    access_token_expire_minutes: int = 30

    log_level: str = "INFO"

    # Redis 缓存：本地走 SSH 隧道（127.0.0.1:6379），k3s 内走 172.18.0.1:6379
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0
    cache_enabled: bool = True
    cache_ttl_seconds: int = 60
    # 多项目共用 Redis 的 key 前缀：项目名:环境:（k8s 注入 fast-api:prod）
    cache_prefix: str = "fast-api:dev"
    # 缓存版本段：响应结构变更时 bump（如 v2），旧缓存自然全部失效
    cache_version: str = "v1"

    rate_limit_enabled: bool = True

    # CORS 白名单：本地默认放行常见前端开发端口，线上通过 APP_CORS_ORIGINS 注入正式域名（JSON 数组）
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = SettingsConfigDict(env_file=".env", env_prefix="APP_")

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="mysql+pymysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


settings = Settings()
