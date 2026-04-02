from app.services.cache import CacheService
import time
from app.services.rate_limiter import RateLimiter
from app.core.redis import redis_client
from redis.asyncio import Redis
import jwt

from functools import lru_cache
from typing import Annotated
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.core.config import Config, get_configs
from app.models.user import User
from app.schemas.token import TokenData

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
    config: Annotated[Config, Depends(get_configs)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, config.secret_key, algorithms=[config.algorithm])
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


async def get_redis() -> Redis:
    return redis_client.client


def rate_limit(limit: int, window: int):
    async def dependency(
        request: Request,
        redis: Redis = Depends(get_redis),
    ):
        limiter = RateLimiter(redis)
        client_ip = request.client.host if request.client else "unknown"

        result = await limiter.check_rate_limit(f"api:{client_ip}", limit, window)

        if not result["allowed"]:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
            )

        return result

    return dependency


async def get_cache(redis: Redis = Depends(get_redis)) -> CacheService:
    return CacheService(redis)
