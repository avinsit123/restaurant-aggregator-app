import logging

from app.agent.geocoding import Geocoder
from app.api.schemas import Coords

logger = logging.getLogger(__name__)


class LocationResolver:
    def __init__(self, geocoder: Geocoder):
        self._geocoder = geocoder

    def resolve(self, coords: Coords | None) -> str | None:
        """Turn coordinates into neighborhood text. Never raises: None means no location."""
        if coords is None:
            return None
        try:
            return self._geocoder.reverse((coords.lat, coords.lng))
        except Exception as error:
            # Log the error type only: coordinates are never logged, and request errors can carry a key
            logger.warning("Reverse geocoding failed (%s); continuing without a location", type(error).__name__)
            return None
