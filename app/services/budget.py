from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import and_, func
from typing import Optional, Tuple, List
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.budget import Budget
from app.schemas.user import UserOut
from app.models.transaction import Transaction, TransactionType
from app.schemas.budget import CreateBudget, UpdateBudget


def create_budget_service(
    payload: CreateBudget, db: Session, current_user: UserOut
) -> Budget:
    data = payload.model_dump()
    new_budget = Budget(**data, user_id=current_user.id)

    try:
        db.add(new_budget)
        db.commit()
        db.refresh(new_budget)
        return new_budget
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error (possibly invalid foreign key or duplicate data)",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong. Failed to create budget",
        )


def list_budgets_service(
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> Tuple[List[Budget], int]:
    query = (
        db.query(Budget)
        .join(Budget.category, isouter=True)
        .filter(Budget.user_id == current_user.id)
    )

    if search:
        search_filter = f"%{search}%"
        query = query.where(Budget.category.ilike(search_filter))

    total_budgets = query.count()

    offset = (page - 1) * size
    budgets = (
        query.options(joinedload(Budget.category))
        .order_by(Budget.period.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    return budgets, total_budgets


def detail_budget_service(
    budget_id: int,
    db: Session,
    current_user: UserOut,
) -> Budget:
    budget = (
        db.query(Budget)
        .filter(and_(Budget.id == budget_id, Budget.user_id == current_user.id))
        .options(joinedload(Budget.category), joinedload(Budget.user))
        .first()
    )
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Budget with ID {budget_id} not found or access denied.",
        )

    return budget


def update_budget_service(
    db: Session, current_user: UserOut, budget_id: int, payload: UpdateBudget
):
    budget = (
        db.query(Budget)
        .filter(and_(Budget.id == budget_id, Budget.user_id == current_user.id))
        .first()
    )
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found or you do not have permission to edit it.",
        )

    updated_data = payload.model_dump(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(budget, key, value)

    try:
        db.add(budget)
        db.commit()
        db.refresh(budget)
        return budget
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error (possibly invalid foreign key or duplicate data)",
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while updating the budget.",
        )


def delete_budget_service(budget_id: int, db: Session, current_user: UserOut):
    budget = db.query(Budget).filter(Budget.id == budget_id).first()
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found",
        )

    if budget.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this transaction",
        )

    try:
        db.delete(budget)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete budget due to related data",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred while deleting budget",
        )


# def budget_summary_service():
#     pass


def budget_transactions_service(
    budget_id: int,
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> Tuple[List[Transaction], int]:
    budget = (
        db.query(Budget)
        .filter(
            and_(
                Budget.id == budget_id,
                Budget.user_id == current_user.id,
            )
        )
        .first()
    )

    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found or access denied",
        )

    print("budget category", budget.category_id)

    year = budget.period.year
    month = budget.period.month

    query = (
        db.query(Transaction)
        .filter(
            and_(
                Transaction.user_id == current_user.id,
                Transaction.category_id == budget.category_id,
                func.extract("year", Transaction.transaction_date) == year,
                func.extract("month", Transaction.transaction_date) == month,
            )
        )
        .options(joinedload(Transaction.category))
    )

    if search:
        search_filter = f"%{search}%"
        query = query.where(Transaction.description.ilike(search_filter))

    total_transactions = query.count()

    offset = (page - 1) * size
    transactions = (
        query.order_by(Transaction.transaction_date.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    return transactions, total_transactions


def calculate_budget_spent(db: Session, budget) -> Decimal:
    now = datetime.now(timezone.utc)

    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    spent = (
        db.query(func.coalesce(func.sum(Transaction.amount), 0))
        .filter(
            Transaction.user_id == budget.user_id,
            Transaction.category_id == budget.category_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start_of_month,
        )
        .scalar()
    )

    return Decimal(spent)
