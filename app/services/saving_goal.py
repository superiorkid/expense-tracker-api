from sqlalchemy import and_
from typing import Optional, Tuple, List
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.saving_goal import SavingGoal
from app.schemas.user import UserOut
from app.schemas.saving_goal import CreateSavingGoal, UpdateSavingGoal


def create_goal_service(
    payload: CreateSavingGoal, db: Session, current_user: UserOut
) -> SavingGoal:
    data = payload.model_dump()
    new_goal = SavingGoal(**data, user_id=current_user.id)

    try:
        db.add(new_goal)
        db.commit()
        db.refresh(new_goal)
        return new_goal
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
            detail="Something went wrong. Failed to create transaction",
        )


def list_goals_service(
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> Tuple[List[SavingGoal], int]:
    query = db.query(SavingGoal).filter(SavingGoal.user_id == current_user.id)

    if search:
        search_query = f"%{search}%"
        query = query.filter(SavingGoal.name.ilike(search_query))

    total_goals = query.count()

    offset = (page - 1) * size
    goals = query.order_by(SavingGoal.due_date.desc()).offset(offset).limit(size).all()

    return goals, total_goals


def detail_goal_service(goal_id: int, db: Session, current_user=UserOut) -> SavingGoal:
    goal = (
        db.query(SavingGoal)
        .filter(and_(SavingGoal.user_id == current_user.id, SavingGoal.id == goal_id))
        .first()
    )

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Saving goal with ID {goal_id} not found or access denied.",
        )

    return goal


def update_goal_service(
    goal_id: int, payload: UpdateSavingGoal, db: Session, current_user: UserOut
) -> SavingGoal:
    goal = (
        db.query(SavingGoal)
        .filter(and_(SavingGoal.user_id == current_user.id, SavingGoal.id == goal_id))
        .first()
    )

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Saving goal with ID {goal_id} not found or access denied.",
        )

    updated_data = payload.model_dump(exclude_unset=True)

    for key, value in updated_data.items():
        setattr(goal, key, value)

    try:
        db.commit()
        db.refresh(goal)
        return goal
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A category with the name '{payload.name}' already exists.",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while updating the goal.",
        )


def delete_goal_service(goal_id: int, db: Session, current_user: UserOut):
    goal = (
        db.query(SavingGoal)
        .filter(and_(SavingGoal.user_id == current_user.id, SavingGoal.id == goal_id))
        .first()
    )

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Saving goal with ID {goal_id} not found or access denied.",
        )

    try:
        db.delete(goal)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while deleting the saving goal.",
        )
