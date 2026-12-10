import os
from collections.abc import AsyncGenerator

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)

from src.app.db import (
    Base,
    DATABASE_SSL,
    DATABASE_SSL_CA,
    create_database_ssl_context,
    get_session,
)
from src.main import app

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL") or "sqlite+aiosqlite:///:memory:"
TEST_DATABASE_SSL = (
    os.getenv("TEST_DATABASE_SSL") or str(DATABASE_SSL)
).lower() == "true"
TEST_DATABASE_SSL_CA = os.getenv("TEST_DATABASE_SSL_CA") or DATABASE_SSL_CA

@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    connect_args: dict[str, object] = {}
    if TEST_DATABASE_SSL and TEST_DATABASE_URL.startswith("mysql"):
        connect_args["ssl"] = create_database_ssl_context(TEST_DATABASE_SSL_CA)

    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)

        test_session_local = async_sessionmaker(
            engine,
            expire_on_commit=False,
            class_=AsyncSession,
        )
        async with test_session_local() as session:
            yield session
    finally:
        await engine.dispose()

@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
