from app.services.user import update_current_user_profile
from websockets import PayloadTooBig
from sqlalchemy.orm import Session
from app.utils.response import success_response
from app.api.deps import get_current_active_user, get_db
from typing import Annotated
from app.schemas.user import UserOut, UserUpdate
from app.schemas.response import APIResponse
from fastapi import APIRouter, status, Depends

users_router_v1 = APIRouter(tags=["Users"])


@users_router_v1.get(
    "/me",
    response_model=APIResponse[UserOut],
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Retrieves the profile information of the currently authenticated and active user.",
)
def read_profile(
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
):
    return success_response(
        data=current_user, message="User profile retrieved successfully"
    )


@users_router_v1.put(
    "/me",
    response_model=APIResponse[UserOut],
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Update the profile information for the currently authenticated user. Only provided fields will be modified.",
)
def update_profile(
    payload: UserUpdate,
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    user = update_current_user_profile(db=db, payload=payload, user_id=current_user.id)
    return success_response(data=user, message="Profile updated successfully")
