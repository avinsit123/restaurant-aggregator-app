"""Exercise 3: endpoints.

Every endpoint is one line that calls SearchService. Endpoints are plain `def`,
not `async def`: FastAPI then runs them on worker threads, which our blocking
calls need. The service is injected through `SearchServiceDep` from deps.py.

    POST /searches                          body: SearchRequest
        -> SearchResponse, calls service.start(query, coords)
    POST /searches/{search_id}/refinements  path: search_id (UUID), body: RefinementRequest
        -> SearchResponse, calls service.refine(search_id, message, coords)
    GET  /healthz
        -> {"status": "ok"}, calls nothing: no database or external calls

Set response_model=SearchResponse on both search endpoints, so the output is
filtered through the model and documented on /docs. POST /searches returns 200,
not 201, because there is no GET /searches/{id} for a Location header to point to.

Register each function on `router` with a decorator, and add the `service`
parameter typed with SearchServiceDep.

Done when: GET /healthz returns 200 and both search endpoints reach SearchService.
"""

from uuid import UUID

from fastapi import APIRouter

from app.api.schemas import RefinementRequest, SearchRequest, SearchResponse

router = APIRouter()


def create_search(body: SearchRequest) -> SearchResponse:
    raise NotImplementedError("Exercise 3: see the low-level design")


def refine_search(search_id: UUID, body: RefinementRequest) -> SearchResponse:
    raise NotImplementedError("Exercise 3: see the low-level design")


def healthz() -> dict:
    raise NotImplementedError("Exercise 3: see the low-level design")
