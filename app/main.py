from app.core.crons.setup import setup_crons
from app.core.redis import redis_client, lifespan
from fastapi.concurrency import asynccontextmanager
from app.api import api_router
from app.api.v1.saving_transactions import saving_transaction_router_v1
from app.api.v1.saving_goals import saving_goals_router_v1
from app.api.v1.budgets import budgets_router_v1
from app.api.v1.recurring_transaction import recurring_transaction_router_v1
from app.api.v1.transactions import transactions_router_v1
from app.api.v1.categories import categories_router_v1
from app.api.v1.users import users_router_v1
from app.api.v1.auth import auth_router_v1
from fastapi_crons import get_cron_router
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_configs
from fastapi import FastAPI


def create_application() -> FastAPI:
    config = get_configs()

    application = FastAPI(
        title="FastAPI + SQLAlchemy + Alembic boilerplate",
        description="FastApi Boilerplate",
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.origins.split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(get_cron_router(), prefix="/api")
    application.include_router(api_router, prefix="/api/v1")

    setup_crons(application)

    return application


app = create_application()
