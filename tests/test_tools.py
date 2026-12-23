from app.agent import tools
from app.agent.geocoding import GoogleGeocoder, ResolvedLocation, SearchArea, Viewport, search_area
from app.agent.models import Restaurant
from app.agent.tools import GOOGLE_FIELD_MASK, fetch_places, to_model_text, short_id


def make_area(*, within_miles: float | None = None, biased: bool = False) -> SearchArea:
    viewport = Viewport(low_lat=47.61, low_lng=-122.33, high_lat=47.63, high_lng=-122.31)
    location = ResolvedLocation(
        query="Capitol Hill, Seattle",
        formatted_address="Capitol Hill, Seattle, WA, USA",
        place_type="neighborhood",
        center=(47.62, -122.32),
        viewport=viewport,
    )
    return SearchArea(location=location, viewport=viewport, within_miles=within_miles, biased=biased)


def test_within_miles_never_softens_to_location_bias():
    class FakeGeocoder:
        def resolve(self, text: str) -> ResolvedLocation:
            return make_area().location

        def reverse(self, coords: tuple[float, float]) -> str | None:
            return None

    biased = search_area("Capitol Hill, Seattle", None, FakeGeocoder(), include_nearby=True)
    radius = search_area("Capitol Hill, Seattle", 1.0, FakeGeocoder(), include_nearby=True)

    assert biased is not None and biased.biased
    assert radius is not None and not radius.biased


def test_fetch_places_request_contract(monkeypatch):
    sent: dict = {}

    def fake_request(method, url, headers=None, json=None):
        sent["headers"] = headers
        sent["body"] = json
        return {"places": [{"id": "place-1"}], "nextPageToken": "tok-2"}

    monkeypatch.setattr(tools, "request_google", fake_request)

    places, next_token = fetch_places(
        "ramen",
        make_area(biased=True),
        min_price_tier=2,
        max_price_tier=3,
        open_now=True,
        min_rating=4.3,  # Google requires 0.5 steps; must floor to 4.0 so valid places aren't dropped
        rank_by="distance",
        page_token="tok-1",
    )

    assert places == [{"id": "place-1"}]
    assert next_token == "tok-2"
    assert "nextPageToken" in GOOGLE_FIELD_MASK.split(",")
    body = sent["body"]
    assert "locationBias" in body and "locationRestriction" not in body
    assert body["priceLevels"] == ["PRICE_LEVEL_MODERATE", "PRICE_LEVEL_EXPENSIVE"]
    assert body["openNow"] is True
    assert body["minRating"] == 4.0
    assert body["rankPreference"] == "DISTANCE"
    assert body["pageToken"] == "tok-1"


def test_pagination_note_only_appears_when_next_token_exists():
    area = make_area()
    restaurants = [Restaurant(id="gp:abc123", name="Test Ramen")]

    assert "next_page_token" not in to_model_text(restaurants, area, next_page_token=None)
    assert "next_page_token: tok-2" in to_model_text(restaurants, area, next_page_token="tok-2")


def test_geocoder_cache_absorbs_formatting_and_gps_jitter(monkeypatch):
    geo = GoogleGeocoder()
    calls = 0

    def fake_geocode(params: dict) -> list[dict]:
        nonlocal calls
        calls += 1
        if "address" in params:
            return [
                {
                    "formatted_address": "Capitol Hill, Seattle, WA, USA",
                    "types": ["neighborhood"],
                    "geometry": {
                        "location": {"lat": 47.62, "lng": -122.32},
                        "viewport": {
                            "northeast": {"lat": 47.63, "lng": -122.31},
                            "southwest": {"lat": 47.61, "lng": -122.33},
                        },
                    },
                }
            ]
        return [{"formatted_address": "Capitol Hill, Seattle, WA, USA"}]

    monkeypatch.setattr(geo, "_geocode", fake_geocode)

    assert geo.resolve("Capitol Hill, Seattle") is not None
    assert geo.resolve("  capitol   hill, seattle ") is not None
    assert calls == 1

    assert geo.reverse((47.62001, -122.32001)) == "Capitol Hill, Seattle, WA, USA"
    assert geo.reverse((47.62004, -122.32004)) == "Capitol Hill, Seattle, WA, USA"
    assert calls == 2


def test_search_never_requests_photos():
    # Search results go to the model and are saved in LangGraph state, where Google forbids keeping photos
    assert "places.photos" not in GOOGLE_FIELD_MASK.split(",")
    assert "photo" not in Restaurant.model_fields

def test_short_id_generates_accurate_id():
    kizuki = "Kizuki Ramen & Izakaya （Capitol Hill）"

    assert short_id("ChIJG6lbkM1qkFQRP8iOMgqQvvo", "Ramen DANBO Capitol Hill") == "ramen-danbo-capitol-hill-685a"
    assert short_id("place-1", kizuki).startswith("kizuki-ramen-izakaya-capitol-hill-")
