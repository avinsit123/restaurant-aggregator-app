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
    open_now, reservable: bool or None
    coords: Coords or None ({lat, lng}, same shape as the request)
    photo: PhotoView or None

PhotoView
    url: str, required
    author_name, author_url, author_avatar_url, maps_url: str or None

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
    suggested_refinements: list of str, 0-3

Rounding coordinates in the model itself means no unrounded value can reach deeper code.

Done when: /docs shows every model, a 301-character query gets 422, and
coordinates come back rounded to 3 decimals.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

class Coords(BaseModel):
    lat : float = Field(description="Latitude of coordinates", ge=-90,le=90 )
    lng : float = Field(description="Longitude of coordinates", ge=-180, le=180)
    
    @field_validator("lat", "lng") 
    @classmethod
    def shorten(cls, value: float) -> float: 
        return round(value, 3)


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(description="User search query", min_length=1, max_length=300)
    coords: Coords | None = Field(default=None, description="User's current coordinates")


class RefinementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(description="User refined search message", min_length=1, max_length=300)
    coords: Coords | None = Field(default=None, description="User's current coordinates")


class PhotoView(BaseModel):
    url: str = Field(description="Short-lived image URL on Google's servers; load it directly, never store it")
    author_name: str | None = Field(default=None, description="Who took the photo; Google requires showing it")
    author_url: str | None = Field(default=None, description="The author's Google Maps profile")
    author_avatar_url: str | None = Field(default=None, description="The author's profile picture")
    maps_url: str | None = Field(default=None, description="This photo on Google Maps")


class RestaurantView(BaseModel):
    id: str = Field(description="Short restaurant id, e.g. gp:a3f9c1")
    name: str = Field(description="The place's name")
    address: str | None = Field(default=None, description="Short street address")
    primary_type: str | None = Field(default=None, description="Main kind of place, e.g. Ramen restaurant")
    price_range: str | None = Field(default=None, description="Typical price per person, e.g. $20-30")
    today_hours: str | None = Field(default=None, description="Today's opening hours in the place's time zone")
    phone: str | None = Field(default=None, description="National phone number")
    website: str | None = Field(default=None, description="Website URL")
    maps_url: str | None = Field(default=None, description="Google Maps URL")
    rating: float | None = Field(default=None, description="Average rating, 1-5")
    distance_from_user_miles: float | None = Field(
        default=None, description="Straight-line distance from the user, in miles"
    )
    rating_count: int | None = Field(default=None, description="Number of ratings")
    price_tier: int | None = Field(
        default=None, ge=1, le=4, description="1 (inexpensive) to 4 (very expensive)"
    )
    open_now: bool | None = Field(default=None, description="Whether the place was open when the search ran")
    reservable: bool | None = Field(
        default=None, description="Whether the place takes reservations; null means Google does not say"
    )
    coords: Coords | None = Field(default=None, description="Location of the place")
    photo: PhotoView | None = Field(default=None, description="One photo of the place, when Google has one")


class ResultItem(BaseModel):
    restaurant: RestaurantView = Field(description="Facts about the restaurant, from Google")
    why: str = Field(description="Why this restaurant fits the request, in the model's words")
    matched: list[str] = Field(description="User requirements the data proves")
    caveats: list[str] = Field(description="User requirements that are unknown or only inferred")


class SearchResponse(BaseModel):
    search_id: UUID = Field(description="Id of this search; use it to refine the search")
    status: Literal["ok", "needs_location"] = Field(
        description='"needs_location" when the request names no place and no location was sent'
    )
    interpreted_query: str = Field(description="One line restating what the user wants")
    assumptions: list[str] = Field(description="Choices made that the user did not state")
    results: list[ResultItem] = Field(max_length=5, description="Ranked best first, 0 to 5 results")
    suggested_refinements: list[str] = Field(
        max_length=3, description="Follow-ups for this search; send one as a refinement message"
    )
