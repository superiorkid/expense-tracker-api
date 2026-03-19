from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import UserUpdate


def update_current_user_profile(db: Session, payload: UserUpdate, user_id: int):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    if payload.username and payload.username != user.username:
        username_exists = (
            db.query(User).filter(User.username == payload.username).first()
        )
        if username_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already in use",
            )
        user.username = payload.username

    db.add(user)
    db.commit()
    db.refresh(user)
    return user
