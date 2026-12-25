"""Exercise 4: error handlers.

register_error_handlers(app) is called once from main.py and registers two handlers:

    SearchNotFoundError -> 404, detail "Search not found. Start a new search."
    Exception (catch-all) -> 500, detail "Something went wrong. Please try again."
        It logs the full traceback with logger.exception.

Every error body is FastAPI's own shape, {"detail": "..."}. Services raise their
own exceptions, never HTTPException, so the service layer stays free of HTTP.

No-leak rule: never send exception text to the client. The catch-all's message is
fixed; the details go to the logs only.

SearchNotFoundError lives in services/errors.py (build order step 6).

Done when: an unknown search_id gets 404, and a forced exception gets 500 with the
generic message and the traceback appears in the logs.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.services.errors import SearchNotFoundError

logger = logging.getLogger("fastapi_app")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(SearchNotFoundError, search_not_found_exception_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_exception_handler(Exception, generic_handler)


def search_not_found_exception_handler(request: Request, exc: SearchNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Search not found. Start a new search."})


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    logger.warning("Rate limit exceeded on %s: %s", request.url.path, exc.detail)
    return JSONResponse(status_code=429, content={"detail": "Too many requests. Please try again later."})


def generic_handler(request: Request, exec: Exception) -> JSONResponse:
    logger.exception("Unhandled error", exc_info=exec)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong. try again"})



