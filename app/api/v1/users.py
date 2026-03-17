from sqlalchemy.sql.functions import current_user
from sqlalchemy.util.typing import Annotated
from app.services.auth import get_current_active_user
from app.schemas.user import UserOut, UserCreate, UserUpdate
from app.database import get_db
from datetime import datetime, timezone
from typing import List
from sqlalchemy.exc import IntegrityError
from app.models.user import User
from sqlalchemy.orm import Session
from fastapi import APIRouter, status, HTTPException, Depends


users_router = APIRouter()


@users_router.get("/me")
def read_users_me(
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
) -> UserOut:
    return current_user


@users_router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    try:
        # create new user
        user = User(
            email=payload.email,
            username=payload.username,
            hashed_password=payload.password,  # plain password
        )
        db.add(user)  # stage for INSERT
        db.commit()  # Execute INSERT
        db.refresh(user)  # Reload from DB(get auto-generated ID)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username already exists",
        )


@users_router.get("/", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()


@users_router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)  # Fast lookup by primary key
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user


@users_router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    if payload.email and payload.email != user.email:
        if db.query(User).filter(User.email == payload.email).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already in use",
            )

        user.username = payload.username or ""

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@users_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    db.delete(user)
    db.commit()
    return None


@users_router.post("/{user_id}/login")
def record_login(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Login recorded"}
