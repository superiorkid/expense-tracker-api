from typing import Optional, Tuple, List
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.saving_goal import SavingGoal
from app.models.saving_transaction import SavingTransaction
from app.schemas.user import UserOut
from app.schemas.saving_transaction import CreateSavingTransaction


def create_saving_transaction_service(
    goal_id: int, payload: CreateSavingTransaction, db: Session, current_user: UserOut
) -> SavingTransaction:
    goal = (
        db.query(SavingGoal)
        .filter(and_(SavingGoal.id == goal_id, SavingGoal.user_id == current_user.id))
        .first()
    )

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saving goal not found or you do not have permission to access it.",
        )

    if not goal.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This saving goal is currently inactive.",
        )

    data = payload.model_dump(exclude={"goal_id"}, exclude_unset=True)
    new_saving_transaction = SavingTransaction(
        **data, goal_id=goal.id, user_id=current_user.id
    )

    try:
        db.add(new_saving_transaction)

        goal.current_amount += payload.amount

        db.commit()
        db.refresh(new_saving_transaction)
        return new_saving_transaction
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
            detail="Failed to record saving transaction and update goal balance.",
        )


def list_saving_transactions_service(
    goal_id: int,
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> Tuple[List[SavingTransaction], int]:
    goal = (
        db.query(SavingGoal)
        .filter(and_(SavingGoal.id == goal_id, SavingGoal.user_id == current_user.id))
        .first()
    )

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saving goal not found or access denied.",
        )

    query = db.query(SavingTransaction).filter(
        and_(
            SavingTransaction.goal_id == goal.id,
            SavingTransaction.user_id == current_user.id,
        )
    )

    if search:
        search_query = f"%{search}%"
        query = query.filter(SavingTransaction.note.ilike(search_query))

    total_saving_transactions = query.count()

    offset = (page - 1) * size
    saving_transactions = (
        query.order_by(
            SavingTransaction.transaction_date.desc(),
            SavingTransaction.created_at.desc(),
        )
        .offset(offset)
        .limit(size)
        .all()
    )

    return saving_transactions, total_saving_transactions


def detail_saving_transaction_service(
    transaction_id: int, db: Session, current_user: UserOut
) -> SavingTransaction:
    saving_transaction = (
        db.query(SavingTransaction)
        .filter(
            and_(
                SavingTransaction.id == transaction_id,
                SavingTransaction.user_id == current_user.id,
            )
        )
        .first()
    )

    if not saving_transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saving transaction not found or you do not have permission to access it.",
        )

    return saving_transaction


def delete_saving_transaction_service(
    transaction_id: int, db: Session, current_user: UserOut
) -> None:
    saving_transaction = (
        db.query(SavingTransaction)
        .filter(
            SavingTransaction.id == transaction_id,
            SavingTransaction.user_id == current_user.id,
        )
        .first()
    )

    if not saving_transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saving transaction not found or access denied.",
        )

    goal = (
        db.query(SavingGoal).filter(SavingGoal.id == saving_transaction.goal_id).first()
    )

    try:
        if goal:
            goal.current_amount -= saving_transaction.amount

        db.delete(saving_transaction)
        db.commit()

    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete this transaction because it is being referenced by other records.",
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while updating the goal balance.",
        )
