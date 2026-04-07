from app.services.cache import CacheService
from app.schemas.attachment import AttachmentOut
from fastapi import APIRouter, status, Depends, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import Annotated, List, Optional

from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache
from app.schemas.transaction import CreateTransaction, TransactionOut, UpdateTransaction
from app.schemas.response import APIResponse
from app.utils.pagination import build_pagination_meta
from app.models.transaction import Transaction
from app.utils.response import success_response
from app.services.transaction import (
    create_transaction_service,
    list_transactions_service,
    detail_transaction_service,
    update_transaction_service,
    delete_transaction_service,
    upload_transaction_attachments_service,
)


transactions_router_v1 = APIRouter(tags=["Transactions"])


@transactions_router_v1.post(
    "/",
    response_model=APIResponse[TransactionOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new transaction",
    description="Creates a single transaction and links any provided attachment IDs.",
)
async def create_transaction(
    payload: CreateTransaction,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=20, window=60)),
):
    transaction = create_transaction_service(
        payload=payload, db=db, current_user=current_user
    )
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")
    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    await cache.delete(f"budget_detail:{current_user.id}:*")
    return success_response(data=transaction, message="Create transaction successfully")


@transactions_router_v1.get(
    "/",
    response_model=APIResponse[List[TransactionOut]],
    status_code=status.HTTP_200_OK,
    summary="List transactions",
    description="Retrieves a paginated list of transactions with category and attachment details.",
)
async def list_transactions(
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
    cache_key = f"tx_list:{current_user.id}:p{page}:s{size}:q{search or 'none'}"

    def fetch_data():
        transactions, total = list_transactions_service(
            db=db, current_user=current_user, search=search, page=page, size=size
        )
        return {"transactions": transactions, "total": total}

    result = await cache.remember(key=cache_key, ttl=300, callback=fetch_data)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(
        data=result["transactions"],
        message="Transactions retrieved successfully",
        meta=meta,
    )


@transactions_router_v1.post(
    "/attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[List[AttachmentOut]],
    summary="",
    description="",
)
def upload_transaction_attachment(
    db: Annotated[Session, Depends(get_db)],
    _current_user: Annotated[UserOut, Depends(get_current_active_user)],
    files: Annotated[List[UploadFile], File(...)],
    _: dict = Depends(rate_limit(limit=5, window=60)),
):
    attachments = upload_transaction_attachments_service(files=files, db=db)
    return success_response(
        data=attachments, message="Attachments uploaded successfully"
    )


@transactions_router_v1.get(
    "/{transaction_id}",
    response_model=APIResponse[TransactionOut],
    status_code=status.HTTP_200_OK,
    summary="Get transaction details",
    description="Retrieves full details for a specific transaction by ID.",
)
async def detail_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=60, window=60)),
):
    cache_key = f"tx_detail:{current_user.id}:{transaction_id}"

    def fetch_detail():
        return detail_transaction_service(
            transaction_id=transaction_id, db=db, current_user=current_user
        )

    transaction = await cache.remember(key=cache_key, ttl=600, callback=fetch_detail)
    return success_response(
        data=transaction, message="Transaction details retrieved successfully"
    )


@transactions_router_v1.put(
    "/{transaction_id}",
    response_model=APIResponse[TransactionOut],
    status_code=status.HTTP_200_OK,
    summary="Update transaction",
    description="Updates an existing transaction's details and attachments.",
)
async def update_transaction(
    transaction_id: int,
    payload: UpdateTransaction,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=20, window=60)),
):
    transaction = update_transaction_service(
        transaction_id=transaction_id, payload=payload, db=db, current_user=current_user
    )

    await cache.delete(f"tx_detail:{current_user.id}:{transaction_id}")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    await cache.delete(f"budget_detail:{current_user.id}:*")

    return success_response(data=transaction, message="")


@transactions_router_v1.delete(
    "/{transaction_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[None],
    summary="Delete transaction",
    description="Permanently deletes a transaction and removes its associations.",
)
async def delete_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=20, window=60)),
):
    delete_transaction_service(
        db=db, transaction_id=transaction_id, current_user=current_user
    )

    await cache.delete(f"tx_detail:{current_user.id}:{transaction_id}")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    await cache.flush_pattern(f"budget_list:{current_user.id}:*")
    await cache.delete(f"budget_detail:{current_user.id}:*")

    return success_response(data=None, message="Transaction deleted successfully")
