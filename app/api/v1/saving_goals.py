from app.services.cache import CacheService
from sqlalchemy.orm import Session
from fastapi import APIRouter, status, Depends, Query
from typing import Annotated, List, Optional

from app.services.saving_transaction import (
    create_saving_transaction_service,
    list_saving_transactions_service,
)
from app.schemas.saving_transaction import SavingTransactionOut, CreateSavingTransaction
from app.utils.pagination import build_pagination_meta
from app.utils.response import success_response
from app.services.saving_goal import (
    create_goal_service,
    list_goals_service,
    detail_goal_service,
    update_goal_service,
    delete_goal_service,
)
from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache
from app.schemas.saving_goal import SavingGoalOut, CreateSavingGoal, UpdateSavingGoal
from app.schemas.response import APIResponse

saving_goals_router_v1 = APIRouter(tags=["Saving Goals"])


@saving_goals_router_v1.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SavingGoalOut],
    summary="",
    description="",
)
async def create_saving_goal(
    payload: CreateSavingGoal,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    new_goal = create_goal_service(payload=payload, db=db, current_user=current_user)
    await cache.flush_pattern(f"goals_list:{current_user.id}:*")
    return success_response(data=new_goal, message="")


@saving_goals_router_v1.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[SavingGoalOut]],
    summary="",
    description="",
)
async def list_goals(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    search: Annotated[Optional[str], Query(description="Search by name")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=40, window=60)),
):
    cache_key = f"goals_list:{current_user.id}:p{page}:s{size}:q{search or 'none'}"

    def fetch():
        goals, total = list_goals_service(db, current_user, search, page, size)
        return {"goals": goals, "total": total}

    result = await cache.remember(cache_key, 600, fetch)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(data=result["goals"], message="", meta=meta)


@saving_goals_router_v1.get(
    "/{goal_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SavingGoalOut],
    summary="",
    description="",
)
async def detail_goal(
    goal_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=40, window=60)),
):
    cache_key = f"goal_detail:{current_user.id}:{goal_id}"
    goal = await cache.remember(
        cache_key,
        600,
        lambda: detail_goal_service(current_user=current_user, db=db, goal_id=goal_id),
    )
    return success_response(data=goal, message="")


@saving_goals_router_v1.put(
    "/{goal_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SavingGoalOut],
    summary="",
    description="",
)
async def update_goal(
    goal_id: int,
    payload: UpdateSavingGoal,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    goal = update_goal_service(
        db=db, current_user=current_user, goal_id=goal_id, payload=payload
    )

    await cache.delete(f"goal_detail:{current_user.id}:{goal_id}")
    await cache.flush_pattern(f"goals_list:{current_user.id}:*")

    return success_response(data=goal, message="")


@saving_goals_router_v1.delete(
    "/{goal_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[None],
    summary="",
    description="",
)
async def delete_goal(
    goal_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    delete_goal_service(goal_id=goal_id, db=db, current_user=current_user)

    await cache.delete(f"goal_detail:{current_user.id}:{goal_id}")
    await cache.flush_pattern(f"goals_list:{current_user.id}:*")
    await cache.flush_pattern(f"goal_txs:{current_user.id}:{goal_id}:*")

    return success_response(data=None, message="")


@saving_goals_router_v1.post(
    "/{goal_id}/transactions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SavingTransactionOut],
    summary="",
    description="",
)
async def add_saving_transaction(
    goal_id: int,
    payload: CreateSavingTransaction,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=10, window=60)),
):
    saving_transaction = create_saving_transaction_service(
        db=db, current_user=current_user, goal_id=goal_id, payload=payload
    )

    await cache.delete(f"goal_detail:{current_user.id}:{goal_id}")
    await cache.flush_pattern(f"goals_list:{current_user.id}:*")
    await cache.flush_pattern(f"goal_txs:{current_user.id}:{goal_id}:*")

    return success_response(data=saving_transaction, message="")


@saving_goals_router_v1.get(
    "/{goal_id}/transactions",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[SavingTransactionOut]],
    summary="",
    description="",
)
async def list_saving_transactions(
    goal_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    search: Annotated[Optional[str], Query(description="")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=30, window=60)),
):
    cache_key = f"goal_txs:{current_user.id}:{goal_id}:p{page}:s{size}"

    def fetch():
        txs, total = list_saving_transactions_service(
            goal_id, db, current_user, search, page, size
        )
        return {"transactions": txs, "total": total}

    result = await cache.remember(cache_key, 600, fetch)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(data=result["transactions"], message="", meta=meta)
