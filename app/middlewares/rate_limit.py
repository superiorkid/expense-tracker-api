import time

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, status, HTTPException

from app.core.redis import redis_client
from app.services.rate_limiter import RateLimiter


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit: int = 100, window: int = 60):
        super().__init__(app)
        self.limit = limit
        self.window = window

    async def dispatch(self, request: Request, call_next):
        # get client identifier
        client_ip = request.client.host if request.client else "Unknown"
        user_id = getattr(request.state, "user_id", None)
        identifier = f"{user_id or "anon"}:{client_ip}"

        # check rate limit
        limiter = RateLimiter(redis_client.client)
        result = await limiter.check_rate_limit(identifier, self.limit, self.window)

        # add headers
        response = await call_next(request) if result["allowed"] else None

        if response:
            response.headers["X-RateLimit-Limit"] = str(result["limit"])
            response.headers["X-RateLimit-Remaining"] = str(result["remaining"])
            response.headers["X-RateLimit-Reset"] = str(result["reset"])
            return response

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests",
            headers={
                "X-RateLimit-Limit": str(result["limit"]),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(result["reset"]),
                "Retry-After": str(result["reset"] - int(time.time())),
            },
        )
