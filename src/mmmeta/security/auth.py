from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, Request, status

from mmmeta.core.config import Settings


class RateLimiter:
    def __init__(self, limit_per_minute: int) -> None:
        self.limit_per_minute = limit_per_minute
        self.history: dict[str, deque[datetime]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = datetime.now(tz=UTC)
        cutoff = now - timedelta(minutes=1)
        queue = self.history[key]
        while queue and queue[0] < cutoff:
            queue.popleft()
        if len(queue) >= self.limit_per_minute:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
        queue.append(now)


def authenticate_request(request: Request, settings: Settings, limiter: RateLimiter) -> None:
    client_key = request.headers.get("x-api-key")
    identifier = client_key or (request.client.host if request.client else "anonymous")
    limiter.check(identifier)
    if client_key and client_key in settings.security.api_keys:
        return
    authorization = request.headers.get("authorization")
    if settings.security.jwt_secret and authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        try:
            jwt.decode(token, settings.security.jwt_secret, algorithms=[settings.security.jwt_algorithm])
            return
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid credentials")
