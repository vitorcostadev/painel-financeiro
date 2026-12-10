from datetime import timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select

from ..db import SessionDep
from ..models import Users, Families
from ..schemas import Token, UserOut, UserRegister
from ..security import (
    EXPIRE_MINUTES,
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    DUMMY_HASH,
    get_password_hash,
    verify_password
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED
)
async def register(payload: UserRegister, session: SessionDep):
    exists = await session.scalar(
        select(Users).where(Users.email == payload.email)
    ) 
    if exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    family = Families(name=payload.family_name)
    session.add(family)
    await session.flush()
    
    user = Users(
        family_id=family.id,
        name=payload.name,
        email=payload.email,
        password=get_password_hash(payload.password),
        role="admin"
    )
    
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    response: Response
):
    user = await session.scalar(
        select(Users).where(Users.email == form_data.username)
    )
    
    if not user:
        verify_password(form_data.password, DUMMY_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    if not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    expires = timedelta(minutes=EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=f"user:{user.id}",
        expires_delta=expires,
        token_version=user.token_version,
    )
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=EXPIRE_MINUTES * 60
    )
    
    return Token(access_token=access_token, token_type="bearer")


async def get_current_user(
    request: Request,
    token: Annotated[str | None, Depends(oauth2_scheme)],
    session: SessionDep
) -> Users:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if not token:
        token = request.cookies.get("access_token")

    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        subject: str | None = payload.get("sub")
        
        if subject is None or not subject.startswith("user:"):
            raise credentials_exception

        user_id = int(subject.removeprefix("user:"))
    except (InvalidTokenError, ValueError):
        raise credentials_exception
    
    user = await session.get(Users, user_id)
    
    if user is None or payload.get("ver") != user.token_version:
        raise credentials_exception
    
    return user

CurrentUserDep = Annotated[Users, Depends(get_current_user)]


@router.post("/logout")
async def logout(
    response: Response,
    current_user: CurrentUserDep,
    session: SessionDep,
):
    current_user.token_version += 1
    await session.commit()
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=True,
        samesite="lax",
    )
    return {"detail": "Successfully logged out"}

        