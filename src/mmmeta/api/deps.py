from __future__ import annotations

from typing import cast

from fastapi import Depends, Request

from mmmeta.core.application import AppContext
from mmmeta.security.auth import RateLimiter, authenticate_request


def get_context(request: Request) -> AppContext:
    return cast(AppContext, request.app.state.context)


def require_auth(
    request: Request,
    context: AppContext = Depends(get_context),
) -> None:
    authenticate_request(request, context.settings, request.app.state.rate_limiter)


def get_rate_limiter(request: Request) -> RateLimiter:
    return cast(RateLimiter, request.app.state.rate_limiter)
