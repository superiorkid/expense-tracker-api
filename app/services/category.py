from typing import Optional, List, Tuple
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Config
from app.models.category import Category
from app.schemas.user import UserOut
from app.schemas.category import CreateCategory, CategoryOut, UpdateCategory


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
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Integrity constraint violation: Category name must be unique.",
        )
    except Exception:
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
) -> Tuple[List[Category], int]:
    query = db.query(Category).filter(
        (Category.user_id == current_user.id) | (Category.user_id.is_(None))
    )

    if search:
        query = query.filter(Category.name.ilike(f"%{search}%"))

    total_categories = query.count()

    offset = (page - 1) * size
    categories = (
        query.order_by(Category.user_id.isnot(None), Category.name.asc())
        .offset(offset)
        .limit(size)
        .all()
    )

    return categories, total_categories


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


def update_category_service(
    db: Session, category_id: int, payload: UpdateCategory, current_user: UserOut
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    if category.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System-wide global categories cannot be modified.",
        )

    if category.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this category.",
        )

    updated_data = payload.model_dump(
        exclude_unset=True  # exclude_unset=True to ignore missing JSON keys
    )
    for key, value in updated_data.items():
        setattr(category, key, value)

    try:
        db.commit()
        db.refresh(category)
        return category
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
            detail="An error occurred while updating the category.",
        )


def delete_category_service(db: Session, category_id: int, current_user: UserOut):
    db_category = db.query(Category).filter(Category.id == category_id).first()

    if not db_category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found."
        )

    if db_category.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System-wide global categories cannot be deleted.",
        )

    if db_category.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this category.",
        )

    try:
        db.delete(db_category)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while deleting the category.",
        )
