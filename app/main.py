from app.api.v1.auth import auth_router
from app.core.config import Config, get_configs
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.users import users_router
from fastapi import FastAPI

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

app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(users_router, prefix="/api/v1/users")
