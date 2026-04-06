from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RoleEnum(str, Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class StatusEnum(str, Enum):
    active = "active"
    inactive = "inactive"


class TransactionTypeEnum(str, Enum):
    income = "income"
    expense = "expense"


# --- Auth ---


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    exp: Optional[int] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


# --- Users ---


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    role: RoleEnum = RoleEnum.viewer
    status: StatusEnum = StatusEnum.active


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    role: Optional[RoleEnum] = None
    status: Optional[StatusEnum] = None
    password: Optional[str] = Field(None, min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: RoleEnum
    status: StatusEnum
    created_at: datetime


# --- Financial records ---


class FinancialRecordBase(BaseModel):
    amount: float = Field(..., gt=0, description="Positive amount; type distinguishes income vs expense")
    type: TransactionTypeEnum
    category: str = Field(..., min_length=1, max_length=128)
    record_date: date
    notes: Optional[str] = Field(None, max_length=4000)

    @field_validator("category")
    @classmethod
    def category_strip(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("category cannot be blank")
        return s


class FinancialRecordCreate(FinancialRecordBase):
    pass


class FinancialRecordUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    type: Optional[TransactionTypeEnum] = None
    category: Optional[str] = Field(None, min_length=1, max_length=128)
    record_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=4000)

    @field_validator("category")
    @classmethod
    def category_strip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("category cannot be blank")
        return s


class FinancialRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    type: TransactionTypeEnum
    category: str
    record_date: date
    notes: Optional[str]
    created_by_id: Optional[int]
    created_at: datetime
    updated_at: datetime


# --- Dashboard ---


class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    net_balance: float
    record_count: int


class CategoryTotal(BaseModel):
    category: str
    type: TransactionTypeEnum
    total: float


class TrendPoint(BaseModel):
    period_start: date
    income: float
    expense: float
    net: float


class RecentActivityItem(BaseModel):
    id: int
    amount: float
    type: TransactionTypeEnum
    category: str
    record_date: date
    notes: Optional[str]


# --- Errors (documented responses) ---


class ErrorDetail(BaseModel):
    detail: str
