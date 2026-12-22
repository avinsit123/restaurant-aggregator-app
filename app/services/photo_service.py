import logging
from concurrent.futures import ThreadPoolExecutor

from app.agent.geocoding import GoogleApiError, request_google
from app.agent.tools import GOOGLE_PLACES_BASE_URL
from app.api.schemas import PhotoView
from app.config import settings

logger = logging.getLogger(__name__)

# Twice the card's rendered width, so photos stay sharp on high-density screens
PHOTO_MAX_WIDTH_PX = 1200
# Photos are optional, so a slow lookup must not hold back a finished search
PHOTO_TIMEOUT_SECONDS = 3
MAX_PARALLEL_LOOKUPS = 5


class PhotoService:
    """Looks up one photo per place from Google.

    Nothing is cached: Google's terms forbid storing photos or photo names, and names expire.
    Only the place id may be kept, so every lookup starts from it.
    """

    def find_photos(self, place_ids: list[str]) -> dict[str, PhotoView]:
        if not place_ids:
            return {}
        with ThreadPoolExecutor(max_workers=MAX_PARALLEL_LOOKUPS) as executor:
            photos = executor.map(self._find_photo, place_ids)
            return {place_id: photo for place_id, photo in zip(place_ids, photos) if photo is not None}

    def _find_photo(self, place_id: str) -> PhotoView | None:
        try:
            # Asking for photos alone keeps this call on Google's free Place Details tier
            place = self._get(f"places/{place_id}", headers={"X-Goog-FieldMask": "photos"})
            photos = place.get("photos")
            if not photos:
                return None
            # Billed per call. Without skipHttpRedirect Google answers with the image, not its URL
            media = self._get(
                f"{photos[0]['name']}/media",
                params={"maxWidthPx": PHOTO_MAX_WIDTH_PX, "skipHttpRedirect": "true"},
            )
        except GoogleApiError as error:
            logger.warning("No photo for place %s: %s", place_id, error)
            return None
        return to_photo_view(photos[0], media.get("photoUri"))

    def _get(self, path: str, headers: dict | None = None, params: dict | None = None) -> dict:
        api_key = settings.google_places_api_key.get_secret_value()
        return request_google(
            "GET",
            f"{GOOGLE_PLACES_BASE_URL}/v1/{path}",
            timeout_seconds=PHOTO_TIMEOUT_SECONDS,
            headers={"X-Goog-Api-Key": api_key, **(headers or {})},
            params=params,
        )


def to_photo_view(photo: dict, url: str | None) -> PhotoView | None:
    if not url:
        return None
    author = next(iter(photo.get("authorAttributions") or []), {})
    return PhotoView(
        url=url,
        author_name=author.get("displayName"),
        author_url=with_scheme(author.get("uri")),
        author_avatar_url=with_scheme(author.get("photoUri")),
        maps_url=photo.get("googleMapsUri"),
    )


def with_scheme(url: str | None) -> str | None:
    # Google's docs show attribution links without a scheme: //maps.google.com/...
    return f"https:{url}" if url and url.startswith("//") else url
