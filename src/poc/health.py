from datetime import datetime
from fastapi import FastAPI
from sqlalchemy import String, func, select
from sqlalchemy.orm import Mapped, mapped_column

from ..app.db import Base, SessionDep

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), nullable=False
    )

app = FastAPI()

@app.get("/health")
async def check_db(session: SessionDep):
    await session.execute(select(1))
    return {"status": "ok"}