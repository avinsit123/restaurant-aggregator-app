import pytest

from app.agent.geocoding import GoogleApiError
from app.services import photo_service
from app.services.photo_service import PhotoService

PHOTO = {
    "name": "places/abc/photos/first",
    "googleMapsUri": "https://maps.google.com/photo",
    "authorAttributions": [
        {"displayName": "Jane D.", "uri": "//maps.google.com/jane", "photoUri": "https://lh3.example/jane"}
    ],
}


@pytest.fixture
def google(monkeypatch):
    """Replaces the network: maps a URL ending to a response, or to an exception to raise."""
    responses: dict[str, dict | Exception] = {}
    calls: list[tuple[str, dict]] = []

    def fake_request(method, url, **kwargs):
        calls.append((url, kwargs))
        response = next(value for ending, value in responses.items() if url.endswith(ending))
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(photo_service, "request_google", fake_request)
    return responses, calls


def test_returns_first_photo_with_its_credit(google):
    responses, calls = google
    responses["places/abc"] = {"photos": [PHOTO, {"name": "places/abc/photos/second"}]}
    responses["photos/first/media"] = {"photoUri": "https://lh3.example/image"}

    photo = PhotoService().find_photos(["abc"])["abc"]

    assert photo.url == "https://lh3.example/image"
    assert photo.author_name == "Jane D."
    assert photo.author_url == "https://maps.google.com/jane"
    assert photo.maps_url == "https://maps.google.com/photo"
    # Any extra field here would move the lookup to a paid tier
    assert calls[0][1]["headers"]["X-Goog-FieldMask"] == "photos"
    assert len(calls) == 2


def test_place_without_photos_skips_the_billed_call(google):
    responses, calls = google
    responses["places/abc"] = {}

    assert PhotoService().find_photos(["abc"]) == {}
    assert len(calls) == 1


def test_one_failed_lookup_keeps_the_other_photos(google):
    responses, _ = google
    responses["places/bad"] = GoogleApiError("Google returned 403")
    responses["places/abc"] = {"photos": [PHOTO]}
    responses["photos/first/media"] = {"photoUri": "https://lh3.example/image"}

    assert list(PhotoService().find_photos(["bad", "abc"])) == ["abc"]


def test_no_places_makes_no_calls(google):
    _, calls = google

    assert PhotoService().find_photos([]) == {}
    assert calls == []
