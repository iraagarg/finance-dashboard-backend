#!/usr/bin/env python3
"""Create tables and seed demo users and sample financial records."""

from datetime import date, timedelta

from app.database import Base, SessionLocal, engine
from app.models import FinancialRecord, TransactionType, User, UserRole, UserStatus
from app.security import hash_password


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@example.com").first():
            print("Seed already applied (admin@example.com exists). Skipping.")
            return

        admin = User(
            email="admin@example.com",
            hashed_password=hash_password("adminpass12"),
            full_name="System Admin",
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
        )
        analyst = User(
            email="analyst@example.com",
            hashed_password=hash_password("analystpass12"),
            full_name="Sam Analyst",
            role=UserRole.ANALYST,
            status=UserStatus.ACTIVE,
        )
        viewer = User(
            email="viewer@example.com",
            hashed_password=hash_password("viewerpass12"),
            full_name="Victor Viewer",
            role=UserRole.VIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add_all([admin, analyst, viewer])
        db.flush()

        today = date.today()
        samples = [
            FinancialRecord(
                amount=5000.0,
                type=TransactionType.INCOME,
                category="Salary",
                record_date=today.replace(day=1),
                notes="Monthly salary",
                created_by_id=admin.id,
            ),
            FinancialRecord(
                amount=1200.0,
                type=TransactionType.EXPENSE,
                category="Rent",
                record_date=today.replace(day=2),
                notes="Apartment rent",
                created_by_id=admin.id,
            ),
            FinancialRecord(
                amount=350.50,
                type=TransactionType.EXPENSE,
                category="Groceries",
                record_date=today - timedelta(days=3),
                notes="Weekly shopping",
                created_by_id=admin.id,
            ),
            FinancialRecord(
                amount=800.0,
                type=TransactionType.INCOME,
                category="Freelance",
                record_date=today - timedelta(days=10),
                notes="Side project",
                created_by_id=admin.id,
            ),
            FinancialRecord(
                amount=45.99,
                type=TransactionType.EXPENSE,
                category="Subscriptions",
                record_date=today - timedelta(days=1),
                notes="Streaming",
                created_by_id=admin.id,
            ),
        ]
        db.add_all(samples)
        db.commit()
        print("Seeded users:")
        print("  admin@example.com / adminpass12 (admin)")
        print("  analyst@example.com / analystpass12 (analyst)")
        print("  viewer@example.com / viewerpass12 (viewer)")
        print("Sample financial records inserted.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
