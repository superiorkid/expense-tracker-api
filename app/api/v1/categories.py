from app.services.cache import CacheService
from sqlalchemy.orm import Session
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, status, Query

from app.core.config import Config, get_configs
from app.utils.response import success_response
from app.services.category import (
    new_category_service,
    list_categories_service,
    detail_category_service,
    update_category_service,
    delete_category_service,
)
from app.schemas.user import UserOut
from app.schemas.response import APIResponse
from app.schemas.category import CreateCategory, CategoryOut, UpdateCategory
from app.api.deps import get_db, get_current_active_user, rate_limit, get_cache
from app.utils.pagination import build_pagination_meta


categories_router_v1 = APIRouter(tags=["Categories"])


@categories_router_v1.post(
    "/",
    response_model=APIResponse[CategoryOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new category",
    description=(
        "Creates a new transaction category for the current user. "
        "The category name must be unique within the user's scope."
    ),
)
async def create_category(
    payload: CreateCategory,
    config: Annotated[Config, Depends(get_configs)],
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=10, window=60)),
):
    category = new_category_service(
        payload=payload, current_user=current_user, config=config, db=db
    )
    await cache.flush_pattern(f"cat_list:{current_user.id}:*")
    return success_response(data=category, message="Category created successfully")


@categories_router_v1.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[CategoryOut]],
    summary="List available categories",
    description=(
        "Retrieves a paginated list of transaction categories. "
        "The results include both system-wide global categories and your personal custom categories. "
        "Supports filtering by name via the search parameter."
    ),
)
async def list_categories(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    search: Annotated[
        Optional[str], Query(description="Search by category name")
    ] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=60, window=60)),
):
    cache_key = f"cat_list:{current_user.id}:p{page}:s{size}:q{search or 'none'}"

    def fetch():
        cats, total = list_categories_service(db, current_user, search, page, size)
        return {"categories": cats, "total": total}

    result = await cache.remember(cache_key, 3600, fetch)
    meta = build_pagination_meta(page=page, limit=size, total=result["total"])
    return success_response(data=result["categories"], meta=meta)


@categories_router_v1.get(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[CategoryOut],
    summary="Get category details",
    description="Retrieves full details for a specific category by its ID. Users can access global categories or their own custom categories.",
)
async def detail_category(
    category_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=100, window=60)),
):
    cache_key = f"cat_detail:{current_user.id}:{category_id}"

    category = await cache.remember(
        cache_key, 3600, lambda: detail_category_service(db, current_user, category_id)
    )
    return success_response(
        data=category, message="Category details retrieved successfully"
    )


@categories_router_v1.put(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[CategoryOut],
    summary="Update a category",
    description=(
        "Updates an existing category. Note: You can only update categories "
        "that you created. Global system categories cannot be modified."
    ),
)
async def update_category(
    category_id: int,
    payload: UpdateCategory,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=15, window=60)),
):
    category = update_category_service(
        db=db, payload=payload, category_id=category_id, current_user=current_user
    )

    await cache.delete(f"cat_detail:{current_user.id}:{category_id}")
    await cache.flush_pattern(f"cat_list:{current_user.id}:*")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    return success_response(data=category, message="Category updated successfully")


@categories_router_v1.delete(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[None],
    summary="Delete a category",
    description=(
        "Permanently removes a custom category. "
        "Global system categories cannot be deleted."
    ),
)
async def delete_category(
    category_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    cache: CacheService = Depends(get_cache),
    _: dict = Depends(rate_limit(limit=15, window=60)),
):
    delete_category_service(db=db, category_id=category_id, current_user=current_user)

    await cache.delete(f"cat_detail:{current_user.id}:{category_id}")
    await cache.flush_pattern(f"cat_list:{current_user.id}:*")
    await cache.flush_pattern(f"tx_list:{current_user.id}:*")

    return success_response(data=None, message="Category deleted successfully")
