from fastapi import Request
from slowapi import Limiter

from app.config import settings

# Shared scopes ensure POST /searches and POST /searches/{id}/refinements draw from the same budgets.
SEARCH_IP_SCOPE = "searches_ip"
SEARCH_GLOBAL_SCOPE = "searches_global"


def client_ip(request: Request) -> str:
    """Return the caller's IP address.

    Cloud Run's Google Front End appends the real client IP to the end of X-Forwarded-For,
    so reading the right-most entry prevents callers from spoofing earlier entries.
    Falls back to the socket peer address for local development.
    """
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        parts = [part.strip() for part in forwarded_for.split(",") if part.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def global_key(request: Request) -> str:
    return "global"


def per_ip_limit() -> str:
    return settings.rate_limit_per_ip


def global_limit() -> str:
    return settings.rate_limit_global


limiter = Limiter(key_func=client_ip)
