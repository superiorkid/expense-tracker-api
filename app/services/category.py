from typing import Optional, List
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Config
from app.models.category import Category
from app.schemas.user import UserOut
from app.schemas.category import CreateCategory, CategoryOut


def new_category_service(
    payload: CreateCategory, db: Session, config: Config, current_user: UserOut
) -> Category:
    existing_category = (
        db.query(Category)
        .filter(
            Category.name == payload.name,
            (Category.user_id == current_user.id) | (Category.user_id.is_(None)),
        )
        .first()
    )

    if existing_category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with name '{payload.name}' already exists",
        )

    db_category = Category(
        name=payload.name,
        type=payload.type,
        color=payload.color or config.default_category_color,
        user_id=current_user.id,
    )

    try:
        db.add(db_category)
        db.commit()
        db.refresh(db_category)
        return db_category
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Integrity constraint violation: Category name must be unique.",
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while saving the category. Please try again later.",
        )


def list_categories_service(
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> List[Category]:
    query = db.query(Category).filter(
        (Category.user_id == current_user.id) | (Category.user_id.is_(None))
    )

    if search:
        query = query.filter(Category.name.ilike(f"%{search}%"))

    offset = (page - 1) * size
    categories = (
        query.order_by(Category.user_id.isnot(None), Category.name.asc())
        .offset(offset)
        .limit(size)
        .all()
    )
    return categories


def detail_category_service(
    db: Session, current_user: UserOut, category_id: int
) -> Category:
    category = (
        db.query(Category)
        .filter(
            Category.id == category_id,
            (Category.user_id == current_user.id) | (Category.name.is_(None)),
        )
        .first()
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID {category_id} not found or access denied.",
        )

    return category
