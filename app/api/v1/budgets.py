from app.services.cache import CacheService
from app.schemas.transaction import TransactionOut
from sqlalchemy.orm import Session
from typing import Annotated, List, Optional
from fastapi import APIRouter, status, Depends, Query

from app.schemas.budget import (
    BudgetDetailOut,
    BudgetListOut,
    CreateBudget,
    UpdateBudget,
)
from app.schemas.response import APIResponse
from app.utils.pagination import build_pagination_meta
from app.utils.response import success_response
from app.services.budget import (
    create_budget_service,
    list_budgets_service,
    detail_budget_service,
    update_budget_service,
    delete_budget_service,
    budget_transactions_service,
)
from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache


budgets_router_v1 = APIRouter(tags=["Budgets"])


@budgets_router_v1.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[BudgetDetailOut],
    summary="Create a new budget",
    description="Sets up a spending limit for a specific category and time period.",
)
async def create_budget(
    payload: CreateBudget,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=10, window=60)),
):
    budget = create_budget_service(payload=payload, db=db, current_user=current_user)
    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    return success_response(data=budget, message="Budget created successfully")


@budgets_router_v1.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[BudgetListOut]],
    summary="List all budgets",
    description="Retrieves a paginated list of all active and past budgets for the user.",
)
async def list_budgets(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    search: Annotated[
        Optional[str], Query(description="Search by category name")
    ] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=40, window=60)),
):
    cache_key = f"budget_list:{current_user.id}:p{page}:s{size}:q{search or 'none'}"

    def fetch():
        budgets, total = list_budgets_service(db, current_user, search, page, size)
        return {"budgets": budgets, "total": total}

    result = await cache.remember(cache_key, 300, fetch)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(
        data=result["budgets"], message="Budgets retrieved successfully", meta=meta
    )


# @budgets_router_v1.get("/summary")
# def budget_summary():
#     pass


@budgets_router_v1.get(
    "/{budget_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[BudgetDetailOut],
    summary="Get budget details",
    description="Retrieves full details for a specific budget, including current spending progress.",
)
async def detail_budget(
    budget_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=40, window=60)),
):
    cache_key = f"budget_detail:{current_user.id}:{budget_id}"
    budget = await cache.remember(
        cache_key, 300, lambda: detail_budget_service(budget_id, db, current_user)
    )
    return success_response(
        data=budget, message="Budget details retrieved successfully"
    )


@budgets_router_v1.put(
    "/{budget_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[BudgetDetailOut],
    summary="Update a budget",
    description="Updates the limit amount or time period of an existing budget.",
)
async def update_budget(
    budget_id: int,
    payload: UpdateBudget,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=10, window=60)),
):
    budget = update_budget_service(
        db=db, current_user=current_user, budget_id=budget_id, payload=payload
    )
    await cache.delete(f"budget_detail:{current_user.id}:{budget_id}")
    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    return success_response(data=budget, message="Budget updated successfully")


@budgets_router_v1.delete(
    "/{budget_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[None],
    summary="Delete a budget",
    description="Permanently removes a budget record. Historical transactions are not deleted.",
)
async def delete_budget(
    budget_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    delete_budget_service(budget_id=budget_id, db=db, current_user=current_user)

    await cache.delete(f"budget_detail:{current_user.id}:{budget_id}")
    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    await cache.flush_pattern(f"budget_txs:{current_user.id}:{budget_id}:*")

    return success_response(data=None, message="Budget deleted successfully")


@budgets_router_v1.get(
    "/{budget_id}/transactions",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[TransactionOut]],
    summary="Get transactions for a budget",
    description="Lists all individual transactions that are currently consuming this budget.",
)
async def budget_transactions(
    budget_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    search: Annotated[
        Optional[str], Query(description="Search within budget transactions")
    ] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=30, window=60)),
):
    cache_key = f"budget_txs:{current_user.id}:{budget_id}:p{page}:s{size}"

    def fetch():
        txs, total = budget_transactions_service(
            budget_id, db, current_user, search, page, size
        )
        return {"transactions": txs, "total": total}

    result = await cache.remember(cache_key, 300, fetch)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(
        data=result["transactions"],
        message="Budget transactions retrieved successfully",
        meta=meta,
    )
