"""Exercise 3: dependency injection.

get_search_service(request) returns request.app.state.search_service.

SearchServiceDep = Annotated[SearchService, Depends(get_search_service)] is the
alias endpoints use as a parameter type. Add it once SearchService exists
(build order step 6).
"""

from fastapi import Request


def get_search_service(request: Request):
    raise NotImplementedError("Exercise 3: see the low-level design")
