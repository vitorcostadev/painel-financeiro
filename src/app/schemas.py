from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, EmailStr

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: int | None = None
    
class UserRegister(BaseModel):
    family_name: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    family_id: int
    name: str
    email: EmailStr
    role: Literal["user", "admin"]
    created_at: datetime
    
class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    type: Literal["income", "expense"]

class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    family_id: int
    name: str
    type: Literal["income", "expense"]

class ReleaseCreate(BaseModel):
    category_id: int = Field(gt=0)
    description: str = Field(min_length=2, max_length=255)
    value: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    release_date: date

class ReleaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    family_id: int
    user_id: int
    category_id: int
    description: str
    value: Decimal
    release_date: date
    created_at: datetime

class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    type: Literal["income", "expense"] | None = None

class ReleaseUpdate(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    value: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    release_date: date | None = None

class SummaryPerCategory(BaseModel):
    category_id: int
    category_name: str
    type: Literal["income", "expense"]
    total: Decimal

class MonthlySummaryOut(BaseModel):
    year: int
    month: int
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    per_category: list[SummaryPerCategory]
