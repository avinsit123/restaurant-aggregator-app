"""Exercise 6: result assembly.

ResultAssembler.assemble joins the model's picks to the facts Google returned.

Rules:
    - Keep the picks' order. For each pick, look up result.candidates[pick.candidate_id].
    - Unknown ID: log a warning with the search_id and the ID, and skip the pick.
    - Build RestaurantView from the Restaurant. Convert coords from a tuple to Coords.
    - distance_from_user_miles = distance_miles(user_coords, restaurant.coords),
      rounded to 1 decimal, when both exist; otherwise None.
    - ResultItem gets why = pick.reason, plus matched and caveats.
    - SearchResponse copies status, interpreted_query and assumptions from the answer.
      When status is needs_location, results is empty.
    - suggested_refinements drops blanks and repeats and keeps the first 3.

AgentResult lives in app/agent/restaurant_agent.py (build order step 3);
distance_miles lives in app/agent/geocoding.py.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING
from uuid import UUID

from app.agent.geocoding import distance_miles
from app.agent.models import Restaurant
from app.agent.tools import RESERVATIONS_LABEL
from app.api.schemas import Coords, RestaurantView, ResultItem, SearchResponse

if TYPE_CHECKING:
    from app.agent.restaurant_agent import AgentResult

logger = logging.getLogger(__name__)

# Providers' native structured output ignores array length limits, so the cap is applied here
MAX_RESULTS = 5
MAX_SUGGESTED_REFINEMENTS = 3


class ResultAssembler:
    def assemble(self, search_id: UUID, result: AgentResult, user_coords: Coords | None) -> SearchResponse:
        answer = result.answer
        results: list[ResultItem] = []

        if answer.status != "needs_location":
            for pick in answer.picks[:MAX_RESULTS]:
                restaurant = result.candidates.get(pick.candidate_id)
                if restaurant is None:
                    logger.warning("Search %s: model picked unknown id %s; skipping", search_id, pick.candidate_id)
                    continue

                restaurant_view = self.convert_restaurant_to_restaurant_view(restaurant_details=restaurant)
                restaurant_view.distance_from_user_miles = self.distance_from_user_miles(user_coords, restaurant)
                results.append(
                    ResultItem(
                        restaurant=restaurant_view,
                        why=pick.reason,
                        matched=pick.matched,
                        caveats=pick.caveats,
                    )
                )

        return SearchResponse(
            search_id=search_id,
            status=answer.status,
            interpreted_query=answer.interpreted_query,
            assumptions=answer.assumptions,
            results=results,
            suggested_refinements=self.clean_refinements(answer.suggested_refinements),
        )

    def clean_refinements(self, suggestions: list[str]) -> list[str]:
        unique: dict[str, str] = {}
        for text in map(str.strip, suggestions):
            if text:
                unique.setdefault(text.casefold(), text)
        return list(unique.values())[:MAX_SUGGESTED_REFINEMENTS]

    def distance_from_user_miles(self, user_coords: Coords | None, restaurant: Restaurant) -> float | None:
        if user_coords is None or restaurant.coords is None:
            return None
        return round(distance_miles((user_coords.lat, user_coords.lng), restaurant.coords), 1)

    def takes_reservations(self, restaurant: Restaurant) -> bool | None:
        if RESERVATIONS_LABEL in restaurant.features:
            return True
        if RESERVATIONS_LABEL in restaurant.lacks:
            return False
        return None

    def convert_restaurant_to_restaurant_view(self, restaurant_details: Restaurant) -> RestaurantView:
        coords = None
        if restaurant_details.coords is not None:
            lat, lng = restaurant_details.coords
            coords = Coords(lat=lat, lng=lng)

        return RestaurantView(
            id=restaurant_details.id,
            name=restaurant_details.name,
            address=restaurant_details.address,
            primary_type=restaurant_details.primary_type,
            price_range=restaurant_details.price_range,
            today_hours=restaurant_details.today_hours,
            phone=restaurant_details.phone,
            website=restaurant_details.website,
            maps_url=restaurant_details.maps_url,
            rating=restaurant_details.rating,
            rating_count=restaurant_details.rating_count,
            price_tier=restaurant_details.price_tier,
            open_now=restaurant_details.open_now,
            reservable=self.takes_reservations(restaurant_details),
            coords=coords,
        )
