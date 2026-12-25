"""Exercise 3: dependency injection.

get_search_service(request) returns request.app.state.search_service.

SearchServiceDep = Annotated[SearchService, Depends(get_search_service)] is the
alias endpoints use as a parameter type. Add it once SearchService exists
(build order step 6).
"""

from typing import Annotated

from fastapi import Depends, Request

from app.services.search_service import SearchService


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service


SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]
