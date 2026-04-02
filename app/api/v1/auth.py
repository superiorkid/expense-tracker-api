from typing import Annotated
from fastapi.responses import JSONResponse
from datetime import timedelta
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import APIRouter, Depends, HTTPException, status

from app.utils.response import success_response
from app.schemas.response import APIResponse
from app.api.deps import get_db, get_configs, rate_limit
from app.models.user import User
from app.schemas.user import UserCreate, UserOut
from app.core.config import Config
from app.schemas.token import Token
from app.services.auth import authenticate_user, create_new_user, get_access_token

auth_router_v1 = APIRouter(tags=["Authentication"])


@auth_router_v1.post(
    "/signup",
    summary="Create a new user account",
    description="Registers a new user and returns their profile information.",
    response_model=APIResponse[UserOut],
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserCreate,
    db: Annotated[Session, Depends(get_db)],
    _: dict = Depends(rate_limit(limit=5, window=3600)),
):
    user = create_new_user(db, payload)
    return success_response(data=user, message="User account created successfully")


@auth_router_v1.post(
    "/login",
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and return access token",
    description="Validates user credentials via OAuth2 password flow and returns a JWT access token along with a refresh token.",
    response_model=APIResponse[Token],
)
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
    config: Annotated[Config, Depends(get_configs)],
    _: dict = Depends(rate_limit(limit=10, window=900)),
) -> Token:
    token = get_access_token(db=db, form_data=form_data, config=config)
    return success_response(
        data=token,
        message="Login successful. Use the provided token for subsequent requests.",
    )
