
from datetime import date, datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    Date,
    DateTime,
    ForeignKey
)

from sqlalchemy.orm import relationship

from .database import Base


# =====================================
# USERS TABLE
# =====================================

class User(Base):
    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    email = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    expenses = relationship(
        "Expense",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    budgets = relationship(
        "Budget",
        back_populates="owner",
        cascade="all, delete-orphan"
    )


# =====================================
# EXPENSES TABLE
# =====================================

class Expense(Base):
    __tablename__ = "expenses"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False
    )

    category = Column(
        String(100),
        nullable=False
    )

    description = Column(
        String(500),
        default=""
    )

    expense_date = Column(
        Date,
        default=date.today,
        nullable=False
    )

    owner = relationship(
        "User",
        back_populates="expenses"
    )


# =====================================
# BUDGETS TABLE
# =====================================

class Budget(Base):
    __tablename__ = "budgets"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    category = Column(
        String(100),
        nullable=False
    )

    monthly_limit = Column(
        Numeric(12, 2),
        nullable=False
    )

    owner = relationship(
        "User",
        back_populates="budgets"
    )
