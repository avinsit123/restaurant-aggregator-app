"""Exercise 3: endpoints.

Every endpoint is one line that calls SearchService. Endpoints are plain `def`,
not `async def`: FastAPI then runs them on worker threads, which our blocking
calls need. The service is injected through `SearchServiceDep` from deps.py.

    POST /searches                          body: SearchRequest
        -> SearchResponse, calls service.start(query, coords, visitor)
    POST /searches/{search_id}/refinements  path: search_id (UUID), body: RefinementRequest
        -> SearchResponse, calls service.refine(search_id, message, coords, visitor)
    GET  /health
        -> {"status": "ok"}, calls nothing: no database or external calls

Set response_model=SearchResponse on both search endpoints, so the output is
filtered through the model and documented on /docs. POST /searches returns 200,
not 201, because there is no GET /searches/{id} for a Location header to point to.

Register each function on `router` with a decorator, and add the `service`
parameter typed with SearchServiceDep.

Done when: GET /health returns 200 and both search endpoints reach SearchService.
"""

from uuid import UUID

from fastapi import APIRouter

from app.api.schemas import RefinementRequest, SearchRequest, SearchResponse
from app.api.deps import SearchServiceDep, VisitorDep

router = APIRouter()


@router.post("/searches", response_model=SearchResponse)
def create_search(body: SearchRequest, search_service: SearchServiceDep, visitor: VisitorDep) -> SearchResponse:
    return search_service.start(body.query, body.coords, visitor)
    

@router.post("/searches/{search_id}/refinements", response_model=SearchResponse)
def refine_search(
    search_id: UUID, body: RefinementRequest, search_service: SearchServiceDep, visitor: VisitorDep
) -> SearchResponse:
    return search_service.refine(search_id, body.message, body.coords, visitor)

@router.get("/health")
def health() -> dict:
    return {"status" : "ok"}
