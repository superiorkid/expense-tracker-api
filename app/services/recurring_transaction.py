from dateutil.relativedelta import relativedelta
from typing import Union
from datetime import datetime, date
from fastapi import HTTPException, status
from sqlalchemy import and_
from app.models.recurring_transaction import RecurringTransaction, Frequency
from app.schemas.user import UserOut
from sqlalchemy.orm import Session
from app.schemas.recurring import UpdateRecurring


def update_recurring_service(
    recurring_id: int, payload: UpdateRecurring, db: Session, current_user: UserOut
) -> RecurringTransaction:
    recurring = (
        db.query(RecurringTransaction)
        .filter(
            and_(
                RecurringTransaction.id == recurring_id,
                RecurringTransaction.user_id == current_user.id,
            )
        )
        .first()
    )

    if not recurring:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurring transaction not found",
        )

    try:
        updated_data = payload.model_dump(exclude_unset=True)
        if "end_date" in updated_data:
            end_date = updated_data["end_date"]
            if end_date and end_date < recurring.start_date:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="End date cannot be earlier than start date",
                )

        for key, value in updated_data.items():
            setattr(recurring, key, value)

        if "frequency" in updated_data:
            recurring.next_occurrence = calculate_next_occurrence(
                recurring.next_occurrence,
                recurring.frequency,
            )

        db.commit()
        db.refresh(recurring)
        return recurring
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update recurring transaction",
        )


def delete_recurring_service(recurring_id: int, db: Session, current_user: UserOut):
    recurring = (
        db.query(RecurringTransaction)
        .filter(
            and_(
                RecurringTransaction.id == recurring_id,
                RecurringTransaction.user_id == current_user.id,
            )
        )
        .first()
    )

    if not recurring:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurring transaction not found",
        )

    try:
        recurring.is_active = False
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to deactivate recurring transaction",
        )


def calculate_next_occurrence(current_date: date, frequency: Frequency) -> datetime:
    if frequency == Frequency.DAILY:
        return current_date + relativedelta(days=1)
    if frequency == Frequency.WEEKLY:
        return current_date + relativedelta(weeks=1)
    if frequency == Frequency.MONTHLY:
        return current_date + relativedelta(months=1)
    if frequency == Frequency.YEARLY:
        return current_date + relativedelta(years=1)

    return current_date


def should_generate_transaction(recurring, today):
    if recurring.frequency == "daily":
        return True

    if recurring.frequency == "weekly":
        return today.weekday() == recurring.start_date.weekday()

    if recurring.frequency == "monthly":
        return today.day == recurring.start_date.day

    if recurring.frequency == "yearly":
        return (
            today.day == recurring.start_date.day
            and today.month == recurring.start_date.month
        )

    return False
