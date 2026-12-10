import os
import ssl
from collections.abc import AsyncGenerator
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

load_dotenv()

DB_URL = os.getenv("DATABASE_URL", "")
DATABASE_SSL = os.getenv("DATABASE_SSL", "false").lower() == "true"
DATABASE_SSL_CA = os.getenv("DATABASE_SSL_CA") or None


def create_database_ssl_context(ca_file: str | None = DATABASE_SSL_CA) -> ssl.SSLContext:
    """Create a verifying TLS context, optionally trusting a custom CA file."""
    return ssl.create_default_context(cafile=ca_file)


connect_args = {"ssl": create_database_ssl_context()} if DATABASE_SSL else {}
engine_options: dict[str, object] = {
    "connect_args": connect_args,
    "pool_pre_ping": True,
}

if DB_URL.startswith("mysql"):
    engine_options.update({"pool_size": 10, "max_overflow": 5})

engine = create_async_engine(DB_URL, **engine_options)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
