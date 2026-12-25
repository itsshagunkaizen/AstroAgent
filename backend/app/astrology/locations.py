"""Birthplace geocoding and timezone resolution.

Known locations are resolved locally first. Other places use the public
OpenStreetMap Nominatim geocoder (no API key required), with conservative
rate limiting and an in-process cache. An optional local TimezoneFinder install
can resolve coordinates offline; otherwise a no-key online timezone lookup is
used. zoneinfo applies historical offsets/DST for the birth instant.
"""
from __future__ import annotations

from functools import lru_cache
import threading
import time
from typing import Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json

CITY_COORDINATES: dict[str, tuple[float, float]] = {
    "ambala, haryana, india": (30.3782, 76.7767),
    "chandigarh, india": (30.7333, 76.7794),
    "chandigarh, chandigarh, india": (30.7333, 76.7794),
    "delhi, india": (28.6139, 77.2090),
    "new delhi, india": (28.6139, 77.2090),
    "ludhiana, punjab, india": (30.9010, 75.8573),
    "hisar, haryana, india": (29.1492, 75.7217),
    "panipat, haryana, india": (29.3909, 76.9635),
    "gurugram, haryana, india": (28.4595, 77.0266),
    "gurgaon, haryana, india": (28.4595, 77.0266),
    "rewari, haryana, india": (28.1970, 76.6190),
}

# Explicit local mappings avoid needing geospatial timezone data for common
# Indian cities and keep existing offline tests/workflows working.
CITY_TIMEZONES: dict[str, str] = {
    key: "Asia/Kolkata" for key in CITY_COORDINATES
}

_geocode_lock = threading.Lock()
_last_geocode_at = 0.0


def normalize_place_name(birthplace: str) -> str:
    return ", ".join(
        part.strip().casefold()
        for part in birthplace.split(",")
        if part.strip()
    )


@lru_cache(maxsize=512)
def _geocode_place(normalized_query: str) -> tuple[float, float]:
    """Geocode an unlisted place through Nominatim, respecting its rate limit."""
    global _last_geocode_at
    try:
        from geopy.geocoders import Nominatim
        from geopy.exc import GeocoderServiceError, GeocoderTimedOut
    except ImportError as error:
        raise ValueError(
            "This birthplace is not in the local location list. Install the "
            "requirements.txt dependencies to enable worldwide geocoding."
        ) from error

    # Nominatim's public service asks clients to stay at or below one request
    # per second. The lock also prevents concurrent requests from racing.
    with _geocode_lock:
        wait = 1.1 - (time.monotonic() - _last_geocode_at)
        if wait > 0:
            time.sleep(wait)
        try:
            locator = Nominatim(
                user_agent="astroagent-local/0.1 (personal local-first astrology app)",
                timeout=12,
            )
            result = locator.geocode(normalized_query, exactly_one=True)
        except (GeocoderServiceError, GeocoderTimedOut, OSError) as error:
            raise ValueError(
                "Could not look up this birthplace online. Check the spelling "
                "and internet connection, or enter a city, region and country."
            ) from error
        finally:
            _last_geocode_at = time.monotonic()

    if result is None:
        raise ValueError(
            f"Could not find birthplace '{normalized_query}'. Enter a more "
            "specific place, such as city, state/region, country."
        )
    return float(result.latitude), float(result.longitude)


def get_coordinates(birthplace: str) -> tuple[float, float]:
    if not isinstance(birthplace, str) or not birthplace.strip():
        raise ValueError("Birthplace is required.")
    key = normalize_place_name(birthplace)
    if key in CITY_COORDINATES:
        return CITY_COORDINATES[key]
    return _geocode_place(key)


def _timezone_from_online_service(latitude: float, longitude: float) -> str:
    """Resolve a timezone without a compiled native package (Windows-friendly fallback)."""
    query = urlencode({"latitude": latitude, "longitude": longitude})
    url = f"https://timeapi.io/api/TimeZone/coordinate?{query}"
    request = Request(url, headers={"User-Agent": "AstroAgent/1.0"})
    try:
        with urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as error:
        raise ValueError(
            "Could not resolve the timezone online. Check your internet connection "
            "and try again. Common Indian cities are available offline."
        ) from error

    timezone_name = (
        payload.get("timeZone")
        or payload.get("timezone")
        or payload.get("ianaTimeZone")
    )
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise ValueError(
            "The timezone service returned no IANA timezone for this birthplace. "
            "Try a more specific city, region and country."
        )
    return timezone_name.strip()


@lru_cache(maxsize=512)
def _timezone_for_place(normalized_place: str, latitude: float, longitude: float) -> str:
    if normalized_place in CITY_TIMEZONES:
        return CITY_TIMEZONES[normalized_place]

    # Prefer offline coordinate lookup when installed. On Windows/Python builds
    # without a compatible wheel, fall back to a no-key online lookup rather than
    # making the whole app un-installable due to a compiled extension.
    try:
        from timezonefinder import TimezoneFinder
        timezone_name = TimezoneFinder().timezone_at(lat=latitude, lng=longitude)
        if timezone_name:
            return timezone_name
    except ImportError:
        pass
    except Exception:
        # A failed local polygon lookup can still be resolved online below.
        pass

    return _timezone_from_online_service(latitude, longitude)


def get_timezone_name(
    birthplace: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> str:
    key = normalize_place_name(birthplace)
    if key in CITY_TIMEZONES:
        return CITY_TIMEZONES[key]
    if latitude is None or longitude is None:
        latitude, longitude = get_coordinates(birthplace)
    return _timezone_for_place(key, float(latitude), float(longitude))
