from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(
    url=settings.database_url,
    pool_pre_ping=True,  # 取连接前探活，避免 MySQL 断连报错
    pool_recycle=3600,  # 连接回收，小于 MySQL wait_timeout
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """所有 ORM 模型的声明式基类。"""
