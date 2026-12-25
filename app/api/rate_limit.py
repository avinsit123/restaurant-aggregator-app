"""Limits searches, because every search costs money.

slowapi keeps the counts where RATE_LIMIT_STORAGE_URL says. The default, memory://, needs no other
service, but each Cloud Run instance counts on its own and the counts reset when it restarts.
A Redis URL (rediss://..., e.g. a free Upstash database) keeps them across restarts and instances.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

from app.config import settings


def get_visitor(request: Request) -> str:
    # Cloud Run adds the caller's IP address as the last entry. Callers can fake the entries before it
    forwarded = request.headers.getlist("x-forwarded-for")
    return forwarded[-1].split(",")[-1].strip() if forwarded else request.client.host


limiter = Limiter(key_func=get_visitor, storage_uri=settings.rate_limit_storage_url)

# Shared scopes, so searches and refinements use up the same limits
visitor_limit = limiter.shared_limit(
    f"{settings.visitor_daily_searches}/day",
    scope="visitor",
    error_message=f"You have used your {settings.visitor_daily_searches} searches for today. Please come back tomorrow.",
)
site_limit = limiter.shared_limit(
    f"{settings.site_daily_searches}/day;{settings.site_monthly_searches}/month",
    scope="site",
    key_func=lambda: "site",
    error_message="The site has reached its search limit. Please come back later.",
)


def limit_searches(endpoint):
    # slowapi checks limits in the order they are applied and stops at the first one reached, so the
    # visitor limit goes first: a refused visitor must not use up the site's searches
    return site_limit(visitor_limit(endpoint))


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    # Same {"detail": ...} shape as every other error, so the page shows the message
    return JSONResponse({"detail": exc.detail}, status_code=429)
