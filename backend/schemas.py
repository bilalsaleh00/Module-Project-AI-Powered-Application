
from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field
)


# =====================================
# USER SCHEMAS
# =====================================

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128
    )


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


# =====================================
# AUTHENTICATION SCHEMAS
# =====================================

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# =====================================
# EXPENSE SCHEMAS
# =====================================

class ExpenseCreate(BaseModel):
    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    category: str = Field(
        min_length=1,
        max_length=100
    )

    description: str = Field(
        default="",
        max_length=500
    )

    expense_date: date = Field(
        default_factory=date.today
    )


class ExpenseResponse(ExpenseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int


# =====================================
# BUDGET SCHEMAS
# =====================================

class BudgetCreate(BaseModel):
    category: str = Field(
        min_length=1,
        max_length=100
    )

    monthly_limit: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )


class BudgetResponse(BudgetCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int


# =====================================
# AI QUESTION SCHEMAS
# =====================================

class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )


class AskResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)
    confidence: str
