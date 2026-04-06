from datetime import date
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import FinancialRecord, TransactionType, User, UserRole
from app.schemas import (
    CategoryTotal,
    DashboardSummary,
    RecentActivityItem,
    TransactionTypeEnum,
    TrendPoint,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_any_role = Depends(require_roles(UserRole.VIEWER, UserRole.ANALYST, UserRole.ADMIN))


def _base_filters(date_from: Optional[date], date_to: Optional[date]):
    filters = [FinancialRecord.deleted_at.is_(None)]
    if date_from is not None:
        filters.append(FinancialRecord.record_date >= date_from)
    if date_to is not None:
        filters.append(FinancialRecord.record_date <= date_to)
    return filters


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    _: Annotated[User, _any_role],
    db: Session = Depends(get_db),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    bf = _base_filters(date_from, date_to)
    total_income = (
        db.query(func.coalesce(func.sum(FinancialRecord.amount), 0.0))
        .filter(*bf, FinancialRecord.type == TransactionType.INCOME)
        .scalar()
    )
    total_expenses = (
        db.query(func.coalesce(func.sum(FinancialRecord.amount), 0.0))
        .filter(*bf, FinancialRecord.type == TransactionType.EXPENSE)
        .scalar()
    )
    count = db.query(func.count(FinancialRecord.id)).filter(*bf).scalar()
    ti = float(total_income or 0)
    te = float(total_expenses or 0)
    return DashboardSummary(
        total_income=ti,
        total_expenses=te,
        net_balance=ti - te,
        record_count=int(count or 0),
    )


@router.get("/category-totals", response_model=list[CategoryTotal])
def category_totals(
    _: Annotated[User, _any_role],
    db: Session = Depends(get_db),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    bf = _base_filters(date_from, date_to)
    rows = (
        db.query(
            FinancialRecord.category,
            FinancialRecord.type,
            func.sum(FinancialRecord.amount).label("total"),
        )
        .filter(*bf)
        .group_by(FinancialRecord.category, FinancialRecord.type)
        .order_by(FinancialRecord.type, func.sum(FinancialRecord.amount).desc())
        .all()
    )
    return [
        CategoryTotal(
            category=r.category,
            type=TransactionTypeEnum(r.type.value),
            total=float(r.total),
        )
        for r in rows
    ]


@router.get("/trends", response_model=list[TrendPoint])
def trends(
    _: Annotated[User, _any_role],
    db: Session = Depends(get_db),
    granularity: Literal["weekly", "monthly"] = Query("monthly"),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    bf = _base_filters(date_from, date_to)
    if granularity == "monthly":
        period_key = func.strftime("%Y-%m", FinancialRecord.record_date)
    else:
        period_key = func.strftime("%Y-W%W", FinancialRecord.record_date)

    income_sum = func.sum(
        case(
            (FinancialRecord.type == TransactionType.INCOME, FinancialRecord.amount),
            else_=0.0,
        )
    )
    expense_sum = func.sum(
        case(
            (FinancialRecord.type == TransactionType.EXPENSE, FinancialRecord.amount),
            else_=0.0,
        )
    )

    rows = (
        db.query(
            period_key.label("period_key"),
            func.min(FinancialRecord.record_date).label("period_start"),
            income_sum.label("income"),
            expense_sum.label("expense"),
        )
        .filter(*bf)
        .group_by(period_key)
        .order_by(period_key)
        .all()
    )
    out: list[TrendPoint] = []
    for r in rows:
        inc = float(r.income or 0)
        exp = float(r.expense or 0)
        out.append(
            TrendPoint(
                period_start=r.period_start,
                income=inc,
                expense=exp,
                net=inc - exp,
            )
        )
    return out


@router.get("/recent", response_model=list[RecentActivityItem])
def recent_activity(
    _: Annotated[User, _any_role],
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=100),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    bf = _base_filters(date_from, date_to)
    rows = (
        db.query(FinancialRecord)
        .filter(*bf)
        .order_by(FinancialRecord.record_date.desc(), FinancialRecord.id.desc())
        .limit(limit)
        .all()
    )
    return [
        RecentActivityItem(
            id=r.id,
            amount=r.amount,
            type=TransactionTypeEnum(r.type.value),
            category=r.category,
            record_date=r.record_date,
            notes=r.notes,
        )
        for r in rows
    ]
