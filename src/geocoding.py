from __future__ import annotations

from typing import Any

from geopy.exc import (
    GeocoderServiceError,
    GeocoderTimedOut,
    GeocoderUnavailable,
)
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim


_GEOCODER = Nominatim(
    user_agent="photo-geolocation-investigator-garrett-williams-local"
)

_REVERSE_GEOCODER = RateLimiter(
    _GEOCODER.reverse,
    min_delay_seconds=1,
    swallow_exceptions=False,
)

_FORWARD_GEOCODER = RateLimiter(
    _GEOCODER.geocode,
    min_delay_seconds=1,
    swallow_exceptions=False,
)


def reverse_geocode(
    latitude: float,
    longitude: float,
) -> dict[str, Any] | None:
    """
    Convert GPS coordinates into a readable OpenStreetMap location.
    """
    try:
        location = _REVERSE_GEOCODER(
            (latitude, longitude),
            exactly_one=True,
            language="en",
            addressdetails=True,
            zoom=18,
        )

    except (
        GeocoderTimedOut,
        GeocoderUnavailable,
        GeocoderServiceError,
        ValueError,
    ):
        return None

    if location is None:
        return None

    raw_data = location.raw or {}
    address_data = raw_data.get("address", {})

    return {
        "display_name": location.address,
        "country": address_data.get("country"),
        "country_code": address_data.get("country_code"),
        "state": address_data.get("state"),
        "county": address_data.get("county"),
        "city": (
            address_data.get("city")
            or address_data.get("town")
            or address_data.get("village")
            or address_data.get("municipality")
        ),
        "suburb": (
            address_data.get("suburb")
            or address_data.get("neighbourhood")
            or address_data.get("quarter")
        ),
        "road": address_data.get("road"),
        "postcode": address_data.get("postcode"),
    }


def search_location_candidates(
    queries: list[str],
    max_candidates: int = 5,
) -> list[dict[str, Any]]:
    """
    Search OpenStreetMap for locations matching OCR-derived clues.
    """
    candidates: list[dict[str, Any]] = []
    seen_locations: set[tuple[float, float]] = set()

    for query in queries:
        if len(candidates) >= max_candidates:
            break

        try:
            location = _FORWARD_GEOCODER(
                query,
                exactly_one=True,
                language="en",
                addressdetails=True,
            )

        except (
            GeocoderTimedOut,
            GeocoderUnavailable,
            GeocoderServiceError,
            ValueError,
        ):
            continue

        if location is None:
            continue

        latitude = float(location.latitude)
        longitude = float(location.longitude)

        location_key = (
            round(latitude, 4),
            round(longitude, 4),
        )

        if location_key in seen_locations:
            continue

        seen_locations.add(location_key)

        raw_data = location.raw or {}
        address_data = raw_data.get("address", {})

        try:
            importance = float(raw_data.get("importance", 0))
        except (TypeError, ValueError):
            importance = 0.0

        candidates.append(
            {
                "matched_query": query,
                "display_name": location.address,
                "latitude": latitude,
                "longitude": longitude,
                "country": address_data.get("country"),
                "state": address_data.get("state"),
                "city": (
                    address_data.get("city")
                    or address_data.get("town")
                    or address_data.get("village")
                    or address_data.get("municipality")
                ),
                "result_type": raw_data.get("type"),
                "search_importance": round(importance, 3),
            }
        )

    return candidates
