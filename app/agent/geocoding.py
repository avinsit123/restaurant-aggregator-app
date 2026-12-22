import logging
import math
from functools import lru_cache
from typing import Protocol

import requests
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)

GOOGLE_GEOCODING_URL = "https://maps.googleapis.com/maps/api/geocode/json"
MILES_PER_DEGREE_LATITUDE = 69.0
EARTH_RADIUS_MILES = 3958.8
# Neighborhood first: Google's best match for coordinates is otherwise a street address
REVERSE_GEOCODE_RESULT_TYPES = ("neighborhood", "locality")


class GoogleApiError(Exception):
    """A Google call failed. The message is safe to show the model: it never holds a URL or key."""


def request_google(method: str, url: str, timeout_seconds: float | None = None, **kwargs) -> dict:
    """Send one Google request and return its JSON body.

    Every failure becomes a GoogleApiError. Never put str(exc) in it: exception text from
    requests includes the full URL, and the Geocoding URL contains key=....
    """
    try:
        response = requests.request(method, url, timeout=timeout_seconds or settings.http_timeout_seconds, **kwargs)
    except requests.Timeout:
        raise GoogleApiError("Google timed out") from None
    except requests.RequestException:
        raise GoogleApiError("Google could not be reached") from None

    if not response.ok:
        raise GoogleApiError(f"Google returned {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise GoogleApiError("Google returned an invalid response") from None


class Viewport(BaseModel):
    low_lat: float
    low_lng: float
    high_lat: float
    high_lng: float

    @classmethod
    def around(cls, center: tuple[float, float], miles: float) -> "Viewport":
        lat, lng = center
        lat_delta = miles / MILES_PER_DEGREE_LATITUDE
        # A degree of longitude shrinks toward the poles
        lng_delta = miles / (MILES_PER_DEGREE_LATITUDE * math.cos(math.radians(lat)))
        return cls(
            low_lat=lat - lat_delta,
            low_lng=lng - lng_delta,
            high_lat=lat + lat_delta,
            high_lng=lng + lng_delta,
        )

    def to_google(self) -> dict:
        return {
            "rectangle": {
                "low": {"latitude": self.low_lat, "longitude": self.low_lng},
                "high": {"latitude": self.high_lat, "longitude": self.high_lng},
            }
        }


class ResolvedLocation(BaseModel):
    query: str
    formatted_address: str
    place_type: str | None
    center: tuple[float, float]
    viewport: Viewport
    # True when the geocoder could not match the whole query and fell back to part of it
    partial_match: bool = False


class Geocoder(Protocol):
    def resolve(self, text: str) -> ResolvedLocation | None:
        """Forward: place text -> area."""
        ...

    def reverse(self, coords: tuple[float, float]) -> str | None:
        """Coordinates -> neighborhood text."""
        ...


class GoogleGeocoder:
    def __init__(self) -> None:
        self._resolve_cached = lru_cache(maxsize=256)(self._resolve_uncached)
        self._reverse_cached = lru_cache(maxsize=256)(self._reverse_uncached)

    def clear_cache(self) -> None:
        self._resolve_cached.cache_clear()
        self._reverse_cached.cache_clear()

    def resolve(self, text: str) -> ResolvedLocation | None:
        normalized = " ".join(text.split()).lower()
        if not normalized:
            return None
        resolved = self._resolve_cached(normalized)
        if resolved is None:
            return None
        return resolved.model_copy(update={"query": text})

    def _resolve_uncached(self, normalized_text: str) -> ResolvedLocation | None:
        results = self._geocode({"address": normalized_text})
        if not results:
            return None

        best = results[0]
        geometry = best["geometry"]
        northeast = geometry["viewport"]["northeast"]
        southwest = geometry["viewport"]["southwest"]
        return ResolvedLocation(
            query=normalized_text,
            formatted_address=best["formatted_address"],
            place_type=(best.get("types") or [None])[0],
            center=(geometry["location"]["lat"], geometry["location"]["lng"]),
            viewport=Viewport(
                low_lat=southwest["lat"],
                low_lng=southwest["lng"],
                high_lat=northeast["lat"],
                high_lng=northeast["lng"],
            ),
            partial_match=best.get("partial_match", False),
        )

    def reverse(self, coords: tuple[float, float]) -> str | None:
        lat, lng = coords
        # ~11m precision is plenty for neighborhood/locality lookup and avoids duplicate calls on refinements
        return self._reverse_cached((round(lat, 4), round(lng, 4)))

    def _reverse_uncached(self, coords: tuple[float, float]) -> str | None:
        lat, lng = coords
        for result_type in REVERSE_GEOCODE_RESULT_TYPES:
            results = self._geocode({"latlng": f"{lat},{lng}", "result_type": result_type})
            if results:
                return results[0]["formatted_address"]
        return None

    def _geocode(self, params: dict) -> list[dict]:
        data = request_google(
            "GET",
            GOOGLE_GEOCODING_URL,
            params={**params, "key": settings.google_places_api_key.get_secret_value()},
        )
        # The Geocoding API reports most failures as HTTP 200 with a status field
        if data.get("status") not in ("OK", "ZERO_RESULTS"):
            logger.warning("Geocoding returned status %s", data.get("status"))
            raise GoogleApiError("Google Geocoding returned an error")
        return data.get("results", [])


class SearchArea(BaseModel):
    location: ResolvedLocation
    viewport: Viewport
    within_miles: float | None = None
    biased: bool = False

    def describe(self) -> str:
        place = f"{self.location.formatted_address} ({self.location.place_type})"
        if self.within_miles:
            scope = f"within {self.within_miles} miles of {place}"
        elif self.biased:
            scope = f"in and near {place}"
        else:
            scope = f"in {place}"
        description = f"Searched {scope}. distance_miles is measured from its center."
        if self.location.partial_match:
            description = f"'{self.location.query}' was not found exactly. " + description
        return description


def search_area(
    location_text: str,
    within_miles: float | None,
    geocoder: Geocoder,
    include_nearby: bool = False,
) -> SearchArea | None:
    resolved = geocoder.resolve(location_text)
    if resolved is None:
        return None
    viewport = Viewport.around(resolved.center, within_miles) if within_miles else resolved.viewport
    # Explicit distance constraints always stay a hard restriction, never a soft bias
    biased = include_nearby and within_miles is None
    return SearchArea(location=resolved, viewport=viewport, within_miles=within_miles, biased=biased)


def distance_miles(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    # Haversine: great-circle distance between two lat/lng points
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


# Holds no connections and reads its key and timeout from settings per call, so a module-level instance is safe
geocoder = GoogleGeocoder()
