from app.services.cache import CacheService
from sqlalchemy.orm import Session
from typing import Annotated
from fastapi import APIRouter, status, Depends

from app.services.saving_transaction import (
    delete_saving_transaction_service,
    detail_saving_transaction_service,
)
from app.utils.response import success_response
from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache
from app.schemas.saving_transaction import SavingTransactionOut
from app.schemas.response import APIResponse

saving_transaction_router_v1 = APIRouter(tags=["Saving Goals"])


@saving_transaction_router_v1.get(
    "/{transaction_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SavingTransactionOut],
    summary="",
    description="",
)
async def detail_saving_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=60, window=60)),
):
    cache_key = f"sv_tx_detail:{current_user.id}:{transaction_id}"
    saving_transaction = await cache.remember(
        key=cache_key,
        ttl=600,  # 10 minutes
        callback=lambda: detail_saving_transaction_service(
            transaction_id=transaction_id, db=db, current_user=current_user
        ),
    )
    return success_response(data=saving_transaction, message="")


@saving_transaction_router_v1.delete(
    "/{transaction_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[None],
    summary="",
    description="",
)
async def delete_saving_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=10, window=60)),
):
    delete_saving_transaction_service(
        db=db, transaction_id=transaction_id, current_user=current_user
    )

    await cache.delete(f"sv_tx_detail:{current_user.id}:{transaction_id}")
    await cache.flush_pattern(f"goals_list:{current_user.id}:*")
    await cache.flush_pattern(f"goal_txs:{current_user.id}:*")
    await cache.flush_pattern(f"goal_detail:{current_user.id}:*")

    return success_response(data=None, message="")
