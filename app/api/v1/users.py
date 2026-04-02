from app.services.cache import CacheService
from sqlalchemy.orm import Session
from typing import Annotated
from fastapi import APIRouter, status, Depends

from app.services.user import update_current_user_profile
from app.utils.response import success_response
from app.api.deps import get_current_active_user, get_db, rate_limit, get_cache
from app.schemas.response import APIResponse
from app.schemas.user import UserOut, UserUpdate

users_router_v1 = APIRouter(tags=["Users"])


@users_router_v1.get(
    "/me",
    response_model=APIResponse[UserOut],
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Retrieves the profile information of the currently authenticated and active user.",
)
async def read_profile(
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=60, window=60)),
):
    cache_key = f"user_profile:{current_user.id}"
    user_data = await cache.remember(
        key=cache_key,
        ttl=1800,  # 30 minutes
        callback=lambda: current_user,
    )
    return success_response(
        data=user_data, message="User profile retrieved successfully"
    )


@users_router_v1.put(
    "/me",
    response_model=APIResponse[UserOut],
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Update the profile information for the currently authenticated user. Only provided fields will be modified.",
)
async def update_profile(
    payload: UserUpdate,
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=900)),
):
    user = update_current_user_profile(db=db, payload=payload, user_id=current_user.id)
    await cache.delete(f"user_profile:{current_user.id}")
    return success_response(data=user, message="Profile updated successfully")
