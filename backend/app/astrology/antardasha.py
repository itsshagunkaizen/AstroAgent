"""Vimshottari Antardasha calculations using the dasha module's year convention."""
from datetime import datetime, timedelta
import math

from app.astrology.dasha import DASHA_SEQUENCE, DAYS_PER_YEAR


def calculate_antardashas(
    mahadasha_lord: str,
    mahadasha_start: str,
    mahadasha_duration_years: float,
) -> list[dict]:
    """Return the nine Antardashas in a Mahadasha, in Vimshottari order."""
    if mahadasha_lord not in {lord for lord, _ in DASHA_SEQUENCE}:
        raise ValueError(f"Unknown Mahadasha lord: {mahadasha_lord}")
    if not math.isfinite(mahadasha_duration_years) or mahadasha_duration_years <= 0:
        raise ValueError("Mahadasha duration must be a finite positive number.")

    start = datetime.fromisoformat(mahadasha_start)
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError("Mahadasha start must include a valid timezone offset.")

    sequence_start = next(
        index for index, (lord, _) in enumerate(DASHA_SEQUENCE)
        if lord == mahadasha_lord
    )
    periods: list[dict] = []
    period_start = start

    for offset in range(len(DASHA_SEQUENCE)):
        index = (sequence_start + offset) % len(DASHA_SEQUENCE)
        antardasha_lord, antardasha_years = DASHA_SEQUENCE[index]
        duration_years = mahadasha_duration_years * antardasha_years / 120.0
        period_end = period_start + timedelta(days=duration_years * DAYS_PER_YEAR)
        periods.append({
            "mahadasha_lord": mahadasha_lord,
            "antardasha_lord": antardasha_lord,
            "start": period_start.isoformat(),
            "end": period_end.isoformat(),
            "duration_years": duration_years,
        })
        period_start = period_end

    return periods


def calculate_pratyantardashas(mahadasha_lord: str, antardasha_lord: str, antardasha_start: str, antardasha_duration_years: float) -> list[dict]:
    """Return the nine Vimshottari Pratyantardashas within one Antardasha.

    Durations are proportional to the Antardasha's full duration and the
    standard 120-year Vimshottari lord sequence. All timestamps preserve the
    timezone offset from the supplied Antardasha start.
    """
    valid_lords = {lord for lord, _ in DASHA_SEQUENCE}
    if mahadasha_lord not in valid_lords or antardasha_lord not in valid_lords:
        raise ValueError("Unknown Mahadasha or Antardasha lord.")
    if not math.isfinite(antardasha_duration_years) or antardasha_duration_years <= 0:
        raise ValueError("Antardasha duration must be a finite positive number.")
    start = datetime.fromisoformat(antardasha_start)
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError("Antardasha start must include a valid timezone offset.")
    sequence_start = next(i for i, (lord, _) in enumerate(DASHA_SEQUENCE) if lord == antardasha_lord)
    periods: list[dict] = []
    cursor = start
    for offset in range(len(DASHA_SEQUENCE)):
        lord, years = DASHA_SEQUENCE[(sequence_start + offset) % len(DASHA_SEQUENCE)]
        duration = antardasha_duration_years * years / 120.0
        end = cursor + timedelta(days=duration * DAYS_PER_YEAR)
        periods.append({"mahadasha_lord": mahadasha_lord, "antardasha_lord": antardasha_lord,
                        "pratyantardasha_lord": lord, "start": cursor.isoformat(),
                        "end": end.isoformat(), "duration_years": duration})
        cursor = end
    return periods
