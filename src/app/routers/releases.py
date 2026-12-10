from datetime import date
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import extract, func, select

from ..db import SessionDep
from ..models import Categories, Releases
from ..routers.auth import CurrentUserDep
from ..schemas import (
    MonthlySummaryOut,
    ReleaseCreate,
    ReleaseOut,
    ReleaseUpdate,
    SummaryPerCategory,
)

router = APIRouter(prefix="/releases", tags=["Releases"])


async def validate_category_for_family(
    session: SessionDep,
    category_id: int,
    family_id: int,
) -> Categories:
    category = await session.scalar(
        select(Categories).where(
            Categories.id == category_id,
            Categories.family_id == family_id,
        )
    )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found for this family.",
        )
    return category


@router.get("", response_model=list[ReleaseOut])
async def list_releases(
    current_user: CurrentUserDep,
    session: SessionDep,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category_id: int | None = Query(default=None, gt=0),
    user_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    statement = select(Releases).where(
        Releases.family_id == current_user.family_id
    )
    if start_date is not None:
        statement = statement.where(Releases.release_date >= start_date)
    if end_date is not None:
        statement = statement.where(Releases.release_date <= end_date)
    if category_id is not None:
        statement = statement.where(Releases.category_id == category_id)
    if user_id is not None:
        statement = statement.where(Releases.user_id == user_id)

    statement = (
        statement.order_by(Releases.release_date.desc(), Releases.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.scalars(statement)
    return list(result.all())


@router.get("/summary", response_model=MonthlySummaryOut)
async def get_monthly_summary(
    current_user: CurrentUserDep,
    session: SessionDep,
    year: int = Query(ge=2000, le=2100),
    month: int = Query(ge=1, le=12),
):
    statement = (
        select(
            Categories.id.label("category_id"),
            Categories.name.label("category_name"),
            Categories.type.label("type"),
            func.coalesce(func.sum(Releases.value), Decimal("0.00")).label(
                "total"
            ),
        )
        .join(Releases, Releases.category_id == Categories.id)
        .where(
            Categories.family_id == current_user.family_id,
            Releases.family_id == current_user.family_id,
            extract("year", Releases.release_date) == year,
            extract("month", Releases.release_date) == month,
        )
        .group_by(Categories.id, Categories.name, Categories.type)
        .order_by(Categories.type, Categories.name)
    )
    rows = (await session.execute(statement)).all()
    per_category = [
        SummaryPerCategory(
            category_id=row.category_id,
            category_name=row.category_name,
            type=row.type,
            total=row.total,
        )
        for row in rows
    ]

    total_income = sum(
        (item.total for item in per_category if item.type == "income"),
        Decimal("0.00"),
    )
    total_expense = sum(
        (item.total for item in per_category if item.type == "expense"),
        Decimal("0.00"),
    )
    return MonthlySummaryOut(
        year=year,
        month=month,
        total_income=total_income,
        total_expense=total_expense,
        balance=total_income - total_expense,
        per_category=per_category,
    )


@router.get("/{release_id}", response_model=ReleaseOut)
async def get_release(
    release_id: int,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    release = await session.scalar(
        select(Releases).where(
            Releases.id == release_id,
            Releases.family_id == current_user.family_id,
        )
    )
    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found.",
        )
    return release


@router.post(
    "",
    response_model=ReleaseOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_release(
    payload: ReleaseCreate,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    await validate_category_for_family(
        session,
        payload.category_id,
        current_user.family_id,
    )
    release = Releases(
        family_id=current_user.family_id,
        user_id=current_user.id,
        category_id=payload.category_id,
        description=payload.description.strip(),
        value=payload.value,
        release_date=payload.release_date,
    )
    session.add(release)
    await session.commit()
    await session.refresh(release)
    return release


@router.patch("/{release_id}", response_model=ReleaseOut)
async def update_release(
    release_id: int,
    payload: ReleaseUpdate,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    release = await session.scalar(
        select(Releases).where(
            Releases.id == release_id,
            Releases.family_id == current_user.family_id,
        )
    )
    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found.",
        )

    data = payload.model_dump(exclude_unset=True)
    if any(value is None for value in data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Release fields cannot be null.",
        )
    if "category_id" in data:
        await validate_category_for_family(
            session,
            data["category_id"],
            current_user.family_id,
        )
    if "description" in data:
        data["description"] = data["description"].strip()

    for field, value in data.items():
        setattr(release, field, value)
    await session.commit()
    await session.refresh(release)
    return release


@router.delete(
    "/{release_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_release(
    release_id: int,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    release = await session.scalar(
        select(Releases).where(
            Releases.id == release_id,
            Releases.family_id == current_user.family_id,
        )
    )
    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found.",
        )
    await session.delete(release)
    await session.commit()
