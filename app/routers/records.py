from datetime import date, datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import FinancialRecord, TransactionType, User, UserRole
from app.schemas import FinancialRecordCreate, FinancialRecordResponse, FinancialRecordUpdate

router = APIRouter(prefix="/records", tags=["records"])

_analyst_or_admin = Depends(require_roles(UserRole.ANALYST, UserRole.ADMIN))
_admin = Depends(require_roles(UserRole.ADMIN))


def _active_records_query(db: Session):
    return db.query(FinancialRecord).filter(FinancialRecord.deleted_at.is_(None))


@router.post("", response_model=FinancialRecordResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    body: FinancialRecordCreate,
    current: Annotated[User, _admin],
    db: Session = Depends(get_db),
):
    rec = FinancialRecord(
        amount=body.amount,
        type=TransactionType(body.type.value),
        category=body.category,
        record_date=body.record_date,
        notes=body.notes,
        created_by_id=current.id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("", response_model=list[FinancialRecordResponse])
def list_records(
    _: Annotated[User, _analyst_or_admin],
    db: Session = Depends(get_db),
    date_from: Optional[date] = Query(None, description="Inclusive start date filter"),
    date_to: Optional[date] = Query(None, description="Inclusive end date filter"),
    category: Optional[str] = Query(None, max_length=128),
    transaction_type: Optional[TransactionType] = Query(None, alias="type"),
    search: Optional[str] = Query(None, max_length=200, description="Search in category and notes"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    q = _active_records_query(db)
    if date_from is not None:
        q = q.filter(FinancialRecord.record_date >= date_from)
    if date_to is not None:
        q = q.filter(FinancialRecord.record_date <= date_to)
    if category is not None:
        q = q.filter(FinancialRecord.category.ilike(category.strip()))
    if transaction_type is not None:
        q = q.filter(FinancialRecord.type == transaction_type)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                FinancialRecord.category.ilike(term),
                FinancialRecord.notes.ilike(term),
            )
        )
    q = q.order_by(FinancialRecord.record_date.desc(), FinancialRecord.id.desc())
    return q.offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=FinancialRecordResponse)
def get_record(
    record_id: int,
    _: Annotated[User, _analyst_or_admin],
    db: Session = Depends(get_db),
):
    rec = _active_records_query(db).filter(FinancialRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return rec


@router.patch("/{record_id}", response_model=FinancialRecordResponse)
def update_record(
    record_id: int,
    body: FinancialRecordUpdate,
    _: Annotated[User, _admin],
    db: Session = Depends(get_db),
):
    rec = _active_records_query(db).filter(FinancialRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if body.amount is not None:
        rec.amount = body.amount
    if body.type is not None:
        rec.type = TransactionType(body.type.value)
    if body.category is not None:
        rec.category = body.category
    if body.record_date is not None:
        rec.record_date = body.record_date
    if body.notes is not None:
        rec.notes = body.notes
    rec.updated_at = datetime.now(timezone.utc)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    _: Annotated[User, _admin],
    db: Session = Depends(get_db),
):
    rec = _active_records_query(db).filter(FinancialRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    rec.deleted_at = datetime.now(timezone.utc)
    db.add(rec)
    db.commit()
    return None
