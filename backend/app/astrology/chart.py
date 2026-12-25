from bisect import bisect_right
import swisseph as swe
from pathlib import Path

EPHEMERIS_PATH = str(
    Path(__file__).resolve().parents[2] / "ephe"
)

swe.set_ephe_path(EPHEMERIS_PATH)

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini",
    "Mrigashira", "Ardra", "Punarvasu", "Pushya",
    "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati",
    "Vishakha", "Anuradha", "Jyeshtha", "Mula",
    "Purva Ashadha", "Uttara Ashadha", "Shravana",
    "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
]

NAKSHATRA_SPAN = 360.0 / 27
PADA_SPAN = 360.0 / 108

NAKSHATRA_BOUNDARIES = [
    i * 360.0 / 27 for i in range(1, 27)
]
PADA_BOUNDARIES = [
    i * 360.0 / 108 for i in range(1, 108)
]
PLANETS = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
    "Rahu": swe.TRUE_NODE,
}


def normalize_degrees(degrees):
    return degrees % 360



def describe_longitude(longitude):
    longitude = normalize_degrees(longitude)

    sign_index = int(longitude // 30)
    degrees_in_sign = longitude % 30
    nakshatra_index = bisect_right(
        NAKSHATRA_BOUNDARIES, longitude
    )
    pada_index = bisect_right(PADA_BOUNDARIES, longitude)
    pada = (pada_index % 4) + 1

    return {
        "longitude": round(longitude, 6),
        "sign": SIGNS[sign_index],
        "degrees_in_sign": round(degrees_in_sign, 6),
        "nakshatra": NAKSHATRAS[nakshatra_index],
        "pada": pada,
    }



def calculate_birth_chart(
    local_birth_datetime,
    latitude,
    longitude,
):
    from datetime import datetime, timezone

    birth_time = datetime.fromisoformat(local_birth_datetime)

    if birth_time.tzinfo is None:
        raise ValueError(
            "Birth datetime must include a timezone offset."
        )

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    utc_time = birth_time.astimezone(timezone.utc)

    decimal_hour = (
        utc_time.hour
        + utc_time.minute / 60
        + utc_time.second / 3600
        + utc_time.microsecond / 3_600_000_000
    )

    julian_day = swe.julday(
        utc_time.year,
        utc_time.month,
        utc_time.day,
        decimal_hour,
    )

    swe.set_sid_mode(swe.SIDM_LAHIRI)

    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    planets = {}

    for name, planet_id in PLANETS.items():
        result = swe.calc_ut(julian_day, planet_id, flags)[0]
        position = describe_longitude(result[0])
        # Preserve the unrounded longitude for downstream timing calculations;
        # the rounded longitude remains convenient for display.
        position["longitude_exact"] = normalize_degrees(float(result[0]))
        position["retrograde"] = result[3] < 0
        planets[name] = position

    # Ketu is opposite Rahu.
    ketu_longitude = normalize_degrees(
        planets["Rahu"].get("longitude_exact", planets["Rahu"]["longitude"]) + 180
    )
    planets["Ketu"] = describe_longitude(ketu_longitude)
    planets["Ketu"]["longitude_exact"] = ketu_longitude
    planets["Ketu"]["retrograde"] = planets["Rahu"]["retrograde"]

    # Calculate the ascendant using the selected sidereal system.
    cusps, angles = swe.houses_ex(
        julian_day,
        latitude,
        longitude,
        b"W",
        swe.FLG_SIDEREAL,
    )

    ascendant = describe_longitude(angles[0])
    ascendant["longitude_exact"] = normalize_degrees(float(angles[0]))
    midheaven = describe_longitude(angles[1])
    midheaven["longitude_exact"] = normalize_degrees(float(angles[1]))

    ascendant_sign_index = int(
        ascendant["longitude"] // 30
    )

    house_signs = {}

    for house_number in range(1, 13):
        sign_index = (ascendant_sign_index + house_number - 1) % 12
        house_signs[str(house_number)] = SIGNS[sign_index]

    for planet in planets.values():
        planet_sign_index = int(planet["longitude"] // 30)
        planet["whole_sign_house"] = (
            (planet_sign_index - ascendant_sign_index) % 12
        ) + 1

    return {
        "calculation_settings": {
            "zodiac": "Sidereal",
            "ayanamsha": "Lahiri",
            "ayanamsha_degrees": round(float(swe.get_ayanamsa_ut(julian_day)), 8),
            "house_system": "Whole Sign",
            "timezone_input": local_birth_datetime,
        },
        "ascendant": ascendant,
        "midheaven": midheaven,
        "planets": planets,
        "house_signs": house_signs,
    }