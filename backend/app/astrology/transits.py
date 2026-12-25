"""Deterministic sidereal planetary transit calculations."""
from datetime import datetime, timezone
import swisseph as swe
from app.astrology.chart import describe_longitude, normalize_degrees
PLANETS = [
    ("Sun", swe.SUN),
    ("Moon", swe.MOON),
    ("Mars", swe.MARS),
    ("Mercury", swe.MERCURY),
    ("Jupiter", swe.JUPITER),
    ("Venus", swe.VENUS),
    ("Saturn", swe.SATURN),
    ("Rahu", swe.TRUE_NODE),
]
def calculate_transits(at: str, natal_ascendant_longitude: float) -> dict:
    """Calculate Lahiri sidereal transits and houses from natal whole-sign Lagna."""
    try:
        moment = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Transit time must be a valid ISO-8601 datetime.") from exc
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("Transit datetime must include a timezone offset.")
    if not isinstance(natal_ascendant_longitude, (int, float)):
        raise ValueError("Natal ascendant longitude must be numeric.")
    if not 0 <= natal_ascendant_longitude < 360:
        raise ValueError("Natal ascendant longitude must be between 0 and 360 degrees.")
    utc = moment.astimezone(timezone.utc)
    hour = (
        utc.hour + utc.minute / 60 + utc.second / 3600
        + utc.microsecond / 3_600_000_000
    )
    jd = swe.julday(utc.year, utc.month, utc.day, hour)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    natal_sign_index = int(natal_ascendant_longitude // 30)
    planets = {}
    for name, planet_id in PLANETS:
        values, _, _ = swe.calc_ut(jd, planet_id, flags)
        longitude = normalize_degrees(float(values[0]))
        details = describe_longitude(longitude)
        transit_sign_index = int(longitude // 30)
        details.update({
            "longitude_exact": longitude,
            "retrograde": float(values[3]) < 0,
            "whole_sign_house_from_natal_lagna":
                (transit_sign_index - natal_sign_index) % 12 + 1,
        })
        planets[name] = details
    rahu_longitude = planets["Rahu"]["longitude_exact"]
    ketu_longitude = normalize_degrees(rahu_longitude + 180)
    ketu = describe_longitude(ketu_longitude)
    ketu.update({
        "longitude_exact": ketu_longitude,
        "retrograde": True,
        "whole_sign_house_from_natal_lagna":
            (int(ketu_longitude // 30) - natal_sign_index) % 12 + 1,
    })
    planets["Ketu"] = ketu
    return {
        "system": "Sidereal Vedic transits",
        "ayanamsha": "Lahiri",
        "calculated_at_utc": utc.isoformat(),
        "natal_ascendant_sign": describe_longitude(
            natal_ascendant_longitude
        )["sign"],
        "house_method": "Whole sign houses counted from natal Lagna",
        "planets": planets,
        "limitation": (
            "Transit positions are calculated astronomical data. "
            "Interpretation is traditional and not a guaranteed prediction."
        ),
    }

