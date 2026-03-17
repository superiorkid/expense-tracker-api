from app.models.user import User
from app.schemas.user import UserCreate
from app.core.config import Config, get_configs
from datetime import timedelta
from app.database import get_db
from sqlalchemy.orm import Session
from app.schemas.token import Token
from app.services.auth import authenticate_user, create_access_token, get_password_hash
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.util.typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

auth_router = APIRouter()


@auth_router.post("/register")
def register(payload: UserCreate, db: Annotated[Session, Depends(get_db)]):
    existing_email = db.query(User).filter(User.email == payload.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    existing_username = db.query(User).filter(User.username == payload.username).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@auth_router.post("/login")
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
    config: Annotated[Config, Depends(get_configs)],
) -> Token:
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=config.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")
