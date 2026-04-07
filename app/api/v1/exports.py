from app.services.export import (
    export_transactions_service,
    export_category_summary_service,
    export_monthly_summary_service,
    export_budget_service,
    export_recurring_transactions_service,
)
from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, rate_limit
from sqlalchemy.orm import Session
from typing import Annotated
from datetime import date
from fastapi import APIRouter, Query, Depends

exports_router_v1 = APIRouter(tags=["Exports"])


@exports_router_v1.get("/transactions")
async def export_transactions(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    _: dict = Depends(rate_limit(limit=3, window=60)),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category_id: int | None = Query(default=None),
    type: str | None = Query(default=None),
    format: str = Query(default="csv"),
):
    return export_transactions_service(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        type=type,
        format=format,
    )


@exports_router_v1.get("/category-summary")
async def export_category_summary(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    _: dict = Depends(rate_limit(limit=3, window=60)),
    month: str | None = Query(default=None),
    format: str = Query(default="csv"),
):
    return export_category_summary_service(
        db=db, user_id=current_user.id, month=month, format=format
    )


@exports_router_v1.get("/monthly-summary")
async def export_monthly_summary(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    _: dict = Depends(rate_limit(limit=3, window=60)),
    year: int | None = Query(default=None),
    format: str = Query(default="csv"),
):
    return export_monthly_summary_service(
        db=db, user_id=current_user.id, year=year, format=format
    )


@exports_router_v1.get("/budgets")
async def export_budgets(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    _: dict = Depends(rate_limit(limit=3, window=60)),
    format: str = Query(default="csv"),
):
    return export_budget_service(db=db, user_id=current_user.id, format=format)


@exports_router_v1.get("/recurring-transactions")
async def export_recurring_transactions(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserOut, Depends(get_current_active_user)],
    _: dict = Depends(rate_limit(limit=3, window=60)),
    format: str = Query(default="csv"),
):
    return export_recurring_transactions_service(
        db=db, user_id=current_user.id, format=format
    )
