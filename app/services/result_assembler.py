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

AgentResult lives in app/agent/restaurant_agent.py (build order step 3);
distance_miles lives in app/agent/geocoding.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from app.api.schemas import Coords, SearchResponse

if TYPE_CHECKING:
    from app.agent.restaurant_agent import AgentResult


class ResultAssembler:
    def assemble(self, search_id: UUID, result: AgentResult, user_coords: Coords | None) -> SearchResponse:
        raise NotImplementedError("Exercise 6: see the low-level design")
