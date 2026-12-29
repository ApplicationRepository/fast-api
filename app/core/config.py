from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置，支持环境变量（前缀 APP_）和 .env 文件。"""

    app_name: str = "fast-api"
    debug: bool = False
    api_prefix: str = "/api/v1"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="APP_")


settings = Settings()
