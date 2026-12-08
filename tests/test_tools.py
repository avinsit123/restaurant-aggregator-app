import pytest

from app.agent import geocoding, tools
from app.agent.geocoding import GoogleGeocoder, ResolvedLocation, SearchArea, Viewport, search_area
from app.agent.models import Restaurant
from app.agent.tools import (
    GOOGLE_FIELD_MASK,
    GOOGLE_PRICE_LEVELS,
    _search_google_places,
    build_price_levels,
    clear_search_cache,
    fetch_places,
    normalize_min_rating,
    search_google_places,
    to_model_text,
)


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


@pytest.fixture(autouse=True)
def reset_caches():
    clear_search_cache()
    yield
    clear_search_cache()


def test_tool_schema_exposes_all_search_parameters():
    fields = set(search_google_places.args_schema.model_fields)
    expected = {
        "text_query",
        "location",
        "min_price_tier",
        "max_price_tier",
        "within_miles",
        "open_now",
        "min_rating",
        "rank_by",
        "include_nearby",
        "page_token",
    }
    assert expected.issubset(fields)
    assert "nextPageToken" in GOOGLE_FIELD_MASK.split(",")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, None),
        (0.0, None),
        (-1.0, None),
        (0.4, None),
        (3.7, 3.5),
        (4.0, 4.0),
        (4.3, 4.0),
        (4.5, 4.5),
        (5.4, 5.0),
    ],
)
def test_normalize_min_rating(raw, expected):
    assert normalize_min_rating(raw) == expected


@pytest.mark.parametrize(
    ("lo", "hi", "expected"),
    [
        (None, None, None),
        (None, 1, [GOOGLE_PRICE_LEVELS[0]]),
        (None, 2, list(GOOGLE_PRICE_LEVELS[:2])),
        (3, None, list(GOOGLE_PRICE_LEVELS[2:])),
        (2, 3, list(GOOGLE_PRICE_LEVELS[1:3])),
        (4, 2, list(GOOGLE_PRICE_LEVELS[1:4])),
    ],
)
def test_build_price_levels(lo, hi, expected):
    assert build_price_levels(lo, hi) == expected


def test_search_area_never_biases_when_within_miles_is_set():
    class FakeGeocoder:
        def resolve(self, text: str) -> ResolvedLocation:
            return make_area().location

        def reverse(self, coords: tuple[float, float]) -> str | None:
            return None

    strict = search_area("Capitol Hill, Seattle", None, FakeGeocoder(), include_nearby=False)
    biased = search_area("Capitol Hill, Seattle", None, FakeGeocoder(), include_nearby=True)
    radius = search_area("Capitol Hill, Seattle", 1.0, FakeGeocoder(), include_nearby=True)

    assert strict is not None and not strict.biased and "in Capitol Hill" in strict.describe()
    assert biased is not None and biased.biased and "in and near Capitol Hill" in biased.describe()
    assert radius is not None and not radius.biased and "within 1.0 miles" in radius.describe()


def test_fetch_places_sends_filters_bias_and_pagination(monkeypatch):
    calls: list[dict] = []

    def fake_request(method, url, headers=None, json=None):
        calls.append({"method": method, "url": url, "headers": headers, "json": json})
        return {"places": [{"id": "place-1"}], "nextPageToken": "tok-page-2"}

    monkeypatch.setattr(tools, "request_google", fake_request)

    area = make_area(biased=True)
    places, next_token = fetch_places(
        "ramen",
        area,
        min_price_tier=2,
        max_price_tier=3,
        open_now=True,
        min_rating=4.3,
        rank_by="distance",
        page_token="tok-page-1",
    )

    assert places == [{"id": "place-1"}]
    assert next_token == "tok-page-2"
    assert len(calls) == 1
    body = calls[0]["json"]
    assert "locationBias" in body and "locationRestriction" not in body
    assert body["priceLevels"] == ["PRICE_LEVEL_MODERATE", "PRICE_LEVEL_EXPENSIVE"]
    assert body["openNow"] is True
    assert body["minRating"] == 4.0
    assert body["rankPreference"] == "DISTANCE"
    assert body["pageToken"] == "tok-page-1"


def test_fetch_places_caches_identical_requests(monkeypatch):
    calls = 0

    def fake_request(method, url, headers=None, json=None):
        nonlocal calls
        calls += 1
        return {"places": [{"id": "place-1"}], "nextPageToken": "tok-2"}

    monkeypatch.setattr(tools, "request_google", fake_request)

    area = make_area(biased=False)
    first = fetch_places("tacos", area, max_price_tier=1)
    second = fetch_places("tacos", area, max_price_tier=1)
    assert first == second
    assert calls == 1

    # Different filter triggers a fresh call
    fetch_places("tacos", area, max_price_tier=2)
    assert calls == 2


def test_to_model_text_includes_pagination_note_only_when_token_present():
    area = make_area()
    restaurants = [Restaurant(id="gp:abc123", name="Test Ramen")]

    without_token = to_model_text(restaurants, area, next_page_token=None)
    with_token = to_model_text(restaurants, area, next_page_token="tok-xyz")

    assert "next_page_token" not in without_token
    assert "next_page_token: tok-xyz" in with_token


def test_search_google_places_end_to_end_with_pagination(monkeypatch):
    area = make_area()
    monkeypatch.setattr(tools, "search_area", lambda loc, miles, geo, include_nearby=False: area)
    monkeypatch.setattr(
        tools,
        "fetch_places",
        lambda *args, **kwargs: (
            [
                {
                    "id": "g-123",
                    "displayName": {"text": "Ramen Spot"},
                    "location": {"latitude": 47.62, "longitude": -122.32},
                    "rating": 4.6,
                    "userRatingCount": 500,
                }
            ],
            "next-tok-1",
        ),
    )

    text, artifacts = _search_google_places("ramen", "Capitol Hill, Seattle", open_now=True, min_rating=4.5)
    assert len(artifacts) == 1
    assert artifacts[0].name == "Ramen Spot"
    assert "Ramen Spot" in text
    assert "next_page_token: next-tok-1" in text


def test_geocoder_caches_resolve_and_reverse(monkeypatch):
    geo = GoogleGeocoder()
    geocode_calls: list[dict] = []

    def fake_geocode(params: dict) -> list[dict]:
        geocode_calls.append(params)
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

    r1 = geo.resolve("Capitol Hill, Seattle")
    r2 = geo.resolve("  capitol   hill, seattle ")
    assert r1 is not None and r2 is not None
    assert r1.query == "Capitol Hill, Seattle"
    assert r2.query == "  capitol   hill, seattle "
    assert len(geocode_calls) == 1

    rev1 = geo.reverse((47.62001, -122.32001))
    rev2 = geo.reverse((47.62004, -122.32004))
    assert rev1 == rev2 == "Capitol Hill, Seattle, WA, USA"
    assert len(geocode_calls) == 2

    geo.clear_cache()
    geo.resolve("Capitol Hill, Seattle")
    assert len(geocode_calls) == 3
