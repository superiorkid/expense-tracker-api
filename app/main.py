from app.api.v1.recurring_transaction import recurring_transaction_router_v1
from app.api.v1.saving_transactions import saving_transaction_router_v1
from app.api.v1.saving_goals import saving_goals_router_v1
from app.api.v1.budgets import budgets_router_v1
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI

import app.models as models

from app.api.v1.categories import categories_router_v1
from app.api.v1.transactions import transactions_router_v1
from app.api.v1.auth import auth_router_v1
from app.api.v1.users import users_router_v1
from app.api.deps import get_configs
from app.core.config import Config

app = FastAPI(
    title="FastAPI + SQLAlchemy + Alembic boilerplate",
    description="FastApi Boilerplate",
    version="1.0.0",
)

config = get_configs()

app.add_middleware(
    CORSMiddleware,  # ty:ignore[invalid-argument-type]
    allow_origins=config.origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router_v1, prefix="/api/v1/auth")
app.include_router(users_router_v1, prefix="/api/v1/users")
app.include_router(categories_router_v1, prefix="/api/v1/categories")
app.include_router(transactions_router_v1, prefix="/api/v1/transactions")
app.include_router(budgets_router_v1, prefix="/api/v1/budgets")
app.include_router(saving_goals_router_v1, prefix="/api/v1/saving-goals")
app.include_router(saving_transaction_router_v1, prefix="/api/v1/saving-transactions")
app.include_router(
    recurring_transaction_router_v1, prefix="/api/v1/recurring-transactions"
)
