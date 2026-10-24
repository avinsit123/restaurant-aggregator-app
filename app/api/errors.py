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

from fastapi import FastAPI


def register_error_handlers(app: FastAPI) -> None:
    raise NotImplementedError("Exercise 4: see the low-level design")
