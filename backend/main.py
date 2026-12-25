from datetime import date
from decimal import Decimal
from sqlalchemy import func
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .schemas import AskRequest, AskResponse
from .rag import ask_financial_ai
from .database import Base, engine, get_db
from .models import User, Expense, Budget
from .schemas import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    ExpenseCreate,
    ExpenseResponse,
    BudgetCreate,
    BudgetResponse
)

from .auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


# =====================================
# 1. CREATE FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="AI Expense Tracker API",
    description="Expense Tracking with JWT Authentication",
    version="1.0.0"
)

# Create database tables if they do not exist
Base.metadata.create_all(bind=engine)

# Authentication scheme
security = HTTPBearer(auto_error=False)


# =====================================
# 2. GET CURRENT USER
# =====================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db)
):
    """Verify JWT and return the authenticated user."""

    auth_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise auth_error

    user_id = decode_access_token(
        credentials.credentials
    )

    if user_id is None:
        raise auth_error

    user = db.get(User, user_id)

    if user is None:
        raise auth_error

    return user


# =====================================
# 3. HOME ENDPOINT
# =====================================

@app.get("/")
def home():
    """Confirm that the API is running."""

    return {
        "message": "AI Expense Tracker API is running",
        "version": "1.0.0"
    }


# =====================================
# 4. REGISTER USER
# =====================================

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """Register a new user with a hashed password."""

    normalized_email = str(user_data.email).lower()

    existing_user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    new_user = User(
        email=normalized_email,
        password_hash=hash_password(
            user_data.password
        )
    )

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    db.refresh(new_user)

    return new_user


# =====================================
# 5. LOGIN USER
# =====================================

@app.post(
    "/login",
    response_model=TokenResponse
)
def login(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    """Verify credentials and issue a JWT access token."""

    normalized_email = str(user_data.email).lower()

    user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if not user or not verify_password(
        user_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_access_token(
        user.id
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer"
    )


# =====================================
# 6. GET CURRENT USER INFORMATION
# =====================================

@app.get(
    "/me",
    response_model=UserResponse
)
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    """Return the logged-in user's public information."""

    return current_user


# =====================================
# 7. CREATE EXPENSE
# =====================================

@app.post(
    "/expenses",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_expense(
    expense_data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new expense for the authenticated user."""

    new_expense = Expense(
        user_id=current_user.id,
        amount=expense_data.amount,
        category=expense_data.category,
        description=expense_data.description,
        expense_date=expense_data.expense_date
    )

    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)

    return new_expense



# =====================================
# 8. LIST USER EXPENSES
# =====================================

@app.get(
    "/expenses",
    response_model=list[ExpenseResponse]
)
def list_expenses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return expenses belonging to the logged-in user."""

    expenses = (
        db.query(Expense)
        .filter(Expense.user_id == current_user.id)
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
        .all()
    )

    return expenses


# =====================================
# 9. UPDATE EXPENSE
# =====================================

@app.put(
    "/expenses/{expense_id}",
    response_model=ExpenseResponse
)
def update_expense(
    expense_id: int,
    expense_data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an expense owned by the current user."""

    expense = (
        db.query(Expense)
        .filter(
            Expense.id == expense_id,
            Expense.user_id == current_user.id
        )
        .first()
    )

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    expense.amount = expense_data.amount
    expense.category = expense_data.category
    expense.description = expense_data.description
    expense.expense_date = expense_data.expense_date

    db.commit()
    db.refresh(expense)

    return expense


# =====================================
# 10. DELETE EXPENSE
# =====================================

@app.delete(
    "/expenses/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_expense(
    expense_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an expense owned by the current user."""

    expense = (
        db.query(Expense)
        .filter(
            Expense.id == expense_id,
            Expense.user_id == current_user.id
        )
        .first()
    )

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    db.delete(expense)
    db.commit()

    return None

# =====================================
# 11. CREATE BUDGET
# =====================================

@app.post(
    "/budgets",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED
)
def create_budget(
    budget_data: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a monthly budget for the current user."""

    new_budget = Budget(
        user_id=current_user.id,
        category=budget_data.category,
        monthly_limit=budget_data.monthly_limit
    )

    db.add(new_budget)
    db.commit()
    db.refresh(new_budget)

    return new_budget


# =====================================
# 12. LIST USER BUDGETS
# =====================================

@app.get(
    "/budgets",
    response_model=list[BudgetResponse]
)
def list_budgets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return budgets belonging to the logged-in user."""

    budgets = (
        db.query(Budget)
        .filter(Budget.user_id == current_user.id)
        .order_by(Budget.category.asc())
        .all()
    )

    return budgets


# =====================================
# 13. MONTHLY BUDGET SUMMARY
# =====================================

@app.get("/budgets/summary")
def budget_summary(
    year: int = date.today().year,
    month: int = date.today().month,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate monthly expenses and remaining budgets."""

    if not 1 <= month <= 12:
        raise HTTPException(
            status_code=422,
            detail="Month must be between 1 and 12"
        )

    if not 1 <= year <= 9999:
        raise HTTPException(
            status_code=422,
            detail="Invalid year"
        )

    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1) if year < 9999 else None
    else:
        end_date = date(year, month + 1, 1)

    budgets = (
        db.query(Budget)
        .filter(Budget.user_id == current_user.id)
        .all()
    )

    results = []

    for budget in budgets:
        query = db.query(
            func.sum(Expense.amount)
        ).filter(
            Expense.user_id == current_user.id,
            Expense.category == budget.category,
            Expense.expense_date >= start_date
        )

        if end_date is not None:
            query = query.filter(
                Expense.expense_date < end_date
            )

        spent = Decimal(
            str(query.scalar() or 0)
        )

        limit = Decimal(
            str(budget.monthly_limit)
        )

        remaining = limit - spent

        results.append({
            "category": budget.category,
            "monthly_limit": limit,
            "spent": spent,
            "remaining": remaining,
            "over_budget": spent > limit
        })

    return {
        "year": year,
        "month": month,
        "budgets": results
    }

# =====================================
# AI FINANCIAL ASSISTANT
# =====================================

@app.post(
    "/ask",
    response_model=AskResponse
)
def ask_ai(
    request: AskRequest,
    current_user: User = Depends(get_current_user)
):
    """Answer financial education questions using RAG."""

    try:
        result = ask_financial_ai(
            request.question
        )

        return AskResponse(
            answer=result["answer"],
            sources=[
                chunk["source"]
                for chunk in result["sources"]
            ],
            confidence=result["confidence"]
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable."
        ) from error
