from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..db import SessionDep
from ..models import Categories
from ..routers.auth import CurrentUserDep
from ..schemas import CategoryCreate, CategoryOut, CategoryUpdate

router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)

@router.get("", response_model=list[CategoryOut])
async def list_categories(
    current_user: CurrentUserDep,
    session: SessionDep,
    type: Literal["income", "expense"] | None = Query(default=None)
):
    stmt = select(Categories).where(Categories.family_id == current_user.family_id)
    if type is not None:
        stmt = stmt.where(Categories.type == type)
    stmt = stmt.order_by(Categories.type, Categories.name)
    
    result = await session.scalars(stmt)
    return list(result.all())

@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: CategoryCreate,
    current_user: CurrentUserDep,
    session: SessionDep
):
    category = Categories(
        family_id=current_user.family_id,
        name=payload.name,
        type=payload.type
    )
    
    session.add(category)
    
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category with this name already exists."
        ) from None
    
    await session.refresh(category)
    return category

@router.patch("/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    payload: CategoryUpdate,
    current_user: CurrentUserDep,
    session: SessionDep
):
    category = await session.scalar(
        select(Categories).where(
            Categories.id == category_id,
            Categories.family_id == current_user.family_id
        )
    )
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found."
        )
    
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    
    for field, value in data.items():
        setattr(category, field, value)
    
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already exists a category name and type in your family."
        ) from None
    
    await session.refresh(category)
    return category

@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_category(
    category_id: int,
    current_user: CurrentUserDep,
    session: SessionDep
):
    category = await session.scalar(
        select(Categories).where(
            Categories.id == category_id,
            Categories.family_id == current_user.family_id
        )
    )
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found."
        )
    
    await session.delete(category)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete category because it is in use."
        ) from None
        
        