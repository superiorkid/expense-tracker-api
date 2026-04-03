from app.services.cache import CacheService
from app.utils.response import success_response
from app.services.recurring_transaction import (
    update_recurring_service,
    delete_recurring_service,
)
from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache
from sqlalchemy.orm import Session
from typing import Annotated
from app.schemas.recurring import RecurringOut, UpdateRecurring
from app.schemas.response import APIResponse
from fastapi import APIRouter, status, Depends

recurring_transaction_router_v1 = APIRouter(tags=["Recurring Transaction"])


@recurring_transaction_router_v1.put(
    "/{recurring_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[RecurringOut],
)
async def update_recurring(
    recurring_id: int,
    payload: UpdateRecurring,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    recurring = update_recurring_service(
        db=db, payload=payload, current_user=current_user, recurring_id=recurring_id
    )

    await cache.delete(f"recurring_detail:{current_user.id}:{recurring_id}")
    await cache.flush_pattern(f"recurring_list:{current_user.id}:*")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    return success_response(data=recurring, message="")


@recurring_transaction_router_v1.delete(
    "/{recurring_id}", status_code=status.HTTP_200_OK, response_model=APIResponse[None]
)
async def delete_recurring(
    recurring_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    delete_recurring_service(
        recurring_id=recurring_id, db=db, current_user=current_user
    )

    await cache.delete(f"recurring_detail:{current_user.id}:{recurring_id}")
    await cache.flush_pattern(f"recurring_list:{current_user.id}:*")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    return success_response(data=None, message="")
