"""Exercise 2: request and response models.

The classes below are empty placeholders so the rest of the repo can import them.
Replace each one with a real Pydantic model.

Coords
    lat: float, -90 to 90, rounded to 3 decimals by a validator
    lng: float, -180 to 180, rounded to 3 decimals

SearchRequest (unknown fields rejected)
    query: str, 1-300 characters, used as typed
    coords: Coords or None, optional

RefinementRequest (unknown fields rejected)
    message: str, 1-300 characters
    coords: Coords or None, optional

RestaurantView
    id, name: str, required
    address, primary_type, price_range, today_hours, phone, website, maps_url: str or None
    rating, distance_from_user_miles: float or None
    rating_count, price_tier: int or None (price_tier is 1-4)
    open_now: bool or None
    coords: Coords or None ({lat, lng}, same shape as the request)

ResultItem
    restaurant: RestaurantView   (facts from Google)
    why: str                     (the model's reason)
    matched, caveats: list of str  (the model's judgment)

SearchResponse
    search_id: UUID
    status: "ok" or "needs_location" (a Literal)
    interpreted_query: str
    assumptions: list of str
    results: list of ResultItem, ranked, 0-5

Rounding coordinates in the model itself means no unrounded value can reach deeper code.

Done when: /docs shows every model, a 301-character query gets 422, and
coordinates come back rounded to 3 decimals.
"""

from pydantic import BaseModel


class Coords(BaseModel):
    pass


class SearchRequest(BaseModel):
    pass


class RefinementRequest(BaseModel):
    pass


class RestaurantView(BaseModel):
    pass


class ResultItem(BaseModel):
    pass


class SearchResponse(BaseModel):
    pass
