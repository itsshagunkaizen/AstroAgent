"""Vimshottari Mahadasha calculations.

The implementation uses a 365.2425-day year consistently for the fractional
birth balance, Mahadasha timeline, and Antardasha dates. This is an explicit
solar-year convention; other traditional software may use a different year
convention and therefore show small date differences.
"""
from datetime import datetime, timedelta
import math

from app.astrology.chart import NAKSHATRAS

NAKSHATRA_SPAN = 360.0 / 27.0
DAYS_PER_YEAR = 365.2425

# Vimshottari sequence and Mahadasha durations in years.
DASHA_SEQUENCE = [
    ("Ketu", 7),
    ("Venus", 20),
    ("Sun", 6),
    ("Moon", 10),
    ("Mars", 7),
    ("Rahu", 18),
    ("Jupiter", 16),
    ("Saturn", 19),
    ("Mercury", 17),
]
TOTAL_DASHA_YEARS = sum(years for _, years in DASHA_SEQUENCE)


def calculate_vimshottari_dasha(
    local_birth_datetime: str,
    moon_longitude: float,
) -> dict:
    birth_time = datetime.fromisoformat(local_birth_datetime)
    if birth_time.tzinfo is None or birth_time.utcoffset() is None:
        raise ValueError("Birth datetime must include a valid timezone offset.")
    if not math.isfinite(moon_longitude) or not 0 <= moon_longitude < 360:
        raise ValueError("Moon longitude must be a finite value between 0 and 360.")

    nakshatra_index = min(int(moon_longitude // NAKSHATRA_SPAN), 26)
    nakshatra_name = NAKSHATRAS[nakshatra_index]
    dasha_index = nakshatra_index % len(DASHA_SEQUENCE)
    birth_lord, birth_lord_years = DASHA_SEQUENCE[dasha_index]

    position_in_nakshatra = moon_longitude - (nakshatra_index * NAKSHATRA_SPAN)
    fraction_remaining = max(0.0, min(1.0, (NAKSHATRA_SPAN - position_in_nakshatra) / NAKSHATRA_SPAN))
    balance_years = birth_lord_years * fraction_remaining
    elapsed_years_at_birth = birth_lord_years - balance_years

    original_mahadasha_start = birth_time - timedelta(
        days=elapsed_years_at_birth * DAYS_PER_YEAR
    )
    first_end = birth_time + timedelta(days=balance_years * DAYS_PER_YEAR)

    periods = [{
        "lord": birth_lord,
        # Timeline starts at birth; original_start records the actual beginning
        # of this Mahadasha, which may precede the birth date.
        "start": birth_time.isoformat(),
        "end": first_end.isoformat(),
        "duration_years": balance_years,
        "is_birth_balance": True,
        "original_start": original_mahadasha_start.isoformat(),
        "full_duration_years": birth_lord_years,
        "elapsed_years_at_birth": elapsed_years_at_birth,
    }]

    period_start = first_end
    sequence_index = (dasha_index + 1) % len(DASHA_SEQUENCE)
    elapsed_years = balance_years

    # Cover exactly 120 years from birth, clipping the final Mahadasha
    # if the 120-year horizon ends before that Mahadasha is complete.
    while elapsed_years < TOTAL_DASHA_YEARS - 1e-10:
        lord, full_duration_years = DASHA_SEQUENCE[sequence_index]
        duration_years = min(
            full_duration_years,
            TOTAL_DASHA_YEARS - elapsed_years,
        )
        period_end = period_start + timedelta(
            days=duration_years * DAYS_PER_YEAR
        )
        if duration_years < full_duration_years:
            period_end = birth_time + timedelta(
                days=TOTAL_DASHA_YEARS * DAYS_PER_YEAR
            )
        periods.append({
            "lord": lord,
            "start": period_start.isoformat(),
            "end": period_end.isoformat(),
            "duration_years": duration_years,
            "is_birth_balance": False,
            "full_duration_years": full_duration_years,
            "is_horizon_truncated": duration_years < full_duration_years,
        })
        period_start = period_end
        elapsed_years += duration_years
        sequence_index = (sequence_index + 1) % len(DASHA_SEQUENCE)

    return {
        "system": "Vimshottari Mahadasha",
        "year_length_days": DAYS_PER_YEAR,
        "birth_nakshatra": nakshatra_name,
        "nakshatra_lord": birth_lord,
        "balance_years_at_birth": balance_years,
        "periods": periods,
    }
