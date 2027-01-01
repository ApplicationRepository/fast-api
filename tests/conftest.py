import asyncio

import pytest
from cashews import cache as cashews_cache
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import settings
from app.crud import user as crud_user
from app.db.session import Base
from app.main import create_app
from app.schemas.user import UserCreate

settings.cache_enabled = False  # 测试用进程内存缓存，不碰真实 Redis

from app.core.ratelimit import limiter  # noqa: E402

limiter.enabled = False  # 常规测试不限流；限流测试用专用 fixture 临时开启

TEST_USERNAME = "tester"
TEST_PASSWORD = "test-pass-123"


@pytest.fixture()
def client():
    """测试用 SQLite 内存库，覆盖 get_db 依赖，与真实 MySQL 隔离。"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with testing_session() as db:
        crud_user.create_user(db, UserCreate(username=TEST_USERNAME, password=TEST_PASSWORD))

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    application = create_app()
    application.dependency_overrides[get_db] = override_get_db
    application.state.testing_session = testing_session
    with TestClient(application) as c:
        yield c
    asyncio.run(cashews_cache.clear())
    engine.dispose()


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['accessToken']}"}
