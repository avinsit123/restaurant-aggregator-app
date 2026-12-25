from uuid import UUID, uuid4

from app.agent.models import Restaurant
from app.agent.restaurant_agent import RestaurantAgent
from app.api.schemas import Coords, ResultItem, SearchResponse
from app.services.errors import SearchNotFoundError
from app.services.location_resolver import LocationResolver
from app.services.photo_service import PhotoService
from app.services.rate_limiter import RateLimiter
from app.services.result_assembler import ResultAssembler


class SearchService:
    def __init__(
        self,
        agent: RestaurantAgent,
        resolver: LocationResolver,
        assembler: ResultAssembler,
        photo_service: PhotoService,
        rate_limiter: RateLimiter,
    ):
        self._agent = agent
        self._resolver = resolver
        self._assembler = assembler
        self._photo_service = photo_service
        self._rate_limiter = rate_limiter

    def start(self, query: str, coords: Coords | None, visitor: str) -> SearchResponse:
        return self._run(uuid4(), query, coords, visitor)

    def refine(self, search_id: UUID, message: str, coords: Coords | None, visitor: str) -> SearchResponse:
        if not self._agent.thread_exists(search_id):
            raise SearchNotFoundError(search_id)
        return self._run(search_id, message, coords, visitor)

    def _run(self, search_id: UUID, text: str, coords: Coords | None, visitor: str) -> SearchResponse:
        # Before any paid call. A search that fails later still counts, because it already cost money
        self._rate_limiter.consume(visitor)
        place = self._resolver.resolve(coords)
        result = self._agent.run(search_id, text, place)
        response = self._assembler.assemble(search_id, result, coords)
        self._add_photos(response.results, result.candidates)
        return response

    def _add_photos(self, items: list[ResultItem], candidates: dict[str, Restaurant]) -> None:
        place_ids = {item.restaurant.id: candidates[item.restaurant.id].provider_id for item in items}
        photos = self._photo_service.find_photos([place_id for place_id in place_ids.values() if place_id])
        for item in items:
            item.restaurant.photo = photos.get(place_ids[item.restaurant.id])
