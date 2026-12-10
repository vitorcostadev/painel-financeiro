from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import(
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

class Families(Base):
    __tablename__ = "families"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    
    users: Mapped[list["Users"]] = relationship(
        back_populates="family",
        cascade="all, delete-orphan"
    )
    
    categories: Mapped[list["Categories"]] = relationship(
        back_populates="family",
        cascade="all, delete-orphan"
    )
    
    releases: Mapped[list["Releases"]] = relationship(
        back_populates="family",
        cascade="all, delete-orphan"
    )

class Users(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(
        ForeignKey(
            "families.id",
            ondelete="CASCADE",
            name="fk_users_family_id_families",
        )
    )
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")
    token_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    
    family: Mapped["Families"] = relationship(back_populates="users")
    releases: Mapped[list["Releases"]] = relationship(back_populates="user")

class Categories(Base):
    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("type IN ('income', 'expense')", name="chk_categories_type"),
        UniqueConstraint(
            "family_id",
            "name",
            "type",
            name="uq_categories_family_id_name_type"
        ),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"))
    
    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(10))
    
    family: Mapped["Families"] = relationship(back_populates="categories")
    releases: Mapped[list["Releases"]] = relationship(back_populates="category")

class Releases(Base):
    __tablename__ = "releases"
    __table_args__ = (
        CheckConstraint("value > 0", name="chk_releases_value_positive"),
        Index("idx_releases_family_data", "family_id", "release_date"),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"))
    description: Mapped[str] = mapped_column(String(255))
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    release_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    
    family: Mapped["Families"] = relationship(back_populates="releases")
    user: Mapped["Users"] = relationship(back_populates="releases")
    category: Mapped["Categories"] = relationship(back_populates="releases")