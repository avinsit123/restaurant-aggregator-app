from uuid import UUID, uuid4

from app.agent.restaurant_agent import RestaurantAgent
from app.api.schemas import Coords, SearchResponse
from app.services.errors import SearchNotFoundError
from app.services.location_resolver import LocationResolver
from app.services.result_assembler import ResultAssembler


class SearchService:
    def __init__(self, agent: RestaurantAgent, resolver: LocationResolver, assembler: ResultAssembler):
        self._agent = agent
        self._resolver = resolver
        self._assembler = assembler

    def start(self, query: str, coords: Coords | None) -> SearchResponse:
        return self._run(uuid4(), query, coords)

    def refine(self, search_id: UUID, message: str, coords: Coords | None) -> SearchResponse:
        if not self._agent.thread_exists(search_id):
            raise SearchNotFoundError(search_id)
        return self._run(search_id, message, coords)

    def _run(self, search_id: UUID, text: str, coords: Coords | None) -> SearchResponse:
        place = self._resolver.resolve(coords)
        result = self._agent.run(search_id, text, place)
        return self._assembler.assemble(search_id, result, coords)
