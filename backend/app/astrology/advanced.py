"""Additional deterministic astrology and symbolic-reading utilities.

These functions expose calculations separately from AI interpretation so the
language model cannot invent chart positions or cards.
"""
from __future__ import annotations
from datetime import datetime, timezone
from secrets import SystemRandom
import swisseph as swe
from app.astrology.chart import SIGNS, normalize_degrees, describe_longitude

_rng = SystemRandom()
DASHA = [("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7), ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17)]
DASHA_YEARS = dict(DASHA)
NAKSHATRA_SPAN = 360 / 27


def divisional_sign(longitude: float, division: int) -> dict:
    """Map a sidereal longitude to a divisional sign.

    Classical rules are implemented for the commonly used Parashari Vargas
    D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45
    and D60. Other divisions are exposed using a clearly labelled generic
    equal-division mapping and must not be treated as school-validated charts.
    """
    if not isinstance(division, int) or isinstance(division, bool) or not 1 <= division <= 60:
        raise ValueError("Division must be an integer from 1 to 60.")
    lon = normalize_degrees(float(longitude))
    sign = int(lon // 30)
    within = lon % 30
    part = min(division - 1, int(within / (30 / division)))
    odd_sign = sign % 2 == 0  # Aries, Gemini, ... are odd-numbered signs.
    movable_fixed_dual = sign % 3

    if division == 1:
        target = sign
        part = 0
        method = "D1 Rashi: natal sign"
    elif division == 2:
        # Odd signs: Leo then Cancer; even signs: Cancer then Leo.
        first = 4 if odd_sign else 3
        target = first if within < 15 else (3 if first == 4 else 4)
        part = 0 if within < 15 else 1
        method = "D2 Hora: classical Sun/Moon Hora mapping"
    elif division == 3:
        target = (sign + part * 4) % 12
        method = "D3 Drekkana: sign, fifth, ninth"
    elif division == 4:
        target = (sign + part * 3) % 12
        method = "D4 Chaturthamsa: sign, fourth, seventh, tenth"
    elif division == 7:
        target = ((sign if odd_sign else sign + 6) + part) % 12
        method = "D7 Saptamsa: odd signs from self, even signs from seventh"
    elif division == 9:
        start = sign if movable_fixed_dual == 0 else (sign + 8 if movable_fixed_dual == 1 else sign + 4)
        target = (start + part) % 12
        method = "D9 Navamsa: movable self, fixed ninth, dual fifth"
    elif division == 10:
        target = ((sign if odd_sign else sign + 8) + part) % 12
        method = "D10 Dasamsa: odd signs from self, even signs from ninth"
    elif division == 12:
        target = (sign + part) % 12
        method = "D12 Dwadashamsa: count from natal sign"
    elif division == 16:
        start = (0 if movable_fixed_dual == 0 else 4 if movable_fixed_dual == 1 else 8)
        target = (start + part) % 12
        method = "D16 Shodashamsa: movable Aries, fixed Leo, dual Sagittarius"
    elif division == 20:
        start = (0 if movable_fixed_dual == 0 else 8 if movable_fixed_dual == 1 else 4)
        target = (start + part) % 12
        method = "D20 Vimshamsa: movable Aries, fixed Sagittarius, dual Leo"
    elif division == 24:
        target = ((4 if odd_sign else 3) + part) % 12
        method = "D24 Siddhamsa: odd signs from Leo, even signs from Cancer"
    elif division == 27:
        element_start = {0: 0, 1: 3, 2: 6}  # Fire, earth, air; water handled below.
        element = sign % 4
        starts = {0: 0, 1: 3, 2: 6, 3: 9}
        target = (starts[element] + part) % 12
        method = "D27 Bhamsa: element starts Aries, Cancer, Libra, Capricorn"
    elif division == 30:
        # Unequal Trimshamsa segments and their traditional destination signs.
        if odd_sign:
            # Segment widths and destination signs: Mars Aries, Saturn Aquarius,
            # Jupiter Sagittarius, Mercury Gemini, Venus Libra.
            widths = [5, 5, 8, 7, 5]
            destinations = [0, 10, 8, 2, 6]
        else:
            widths = [5, 7, 8, 5, 5]
            destinations = [1, 5, 11, 9, 7]  # Venus Taurus, Mercury Virgo, Jupiter Pisces, Saturn Capricorn, Mars Scorpio.
        cursor = 0.0
        target = destinations[-1]
        for idx, width in enumerate(widths):
            if within < cursor + width or idx == len(widths) - 1:
                target = destinations[idx]
                part = idx
                break
            cursor += width
        method = "D30 Trimshamsa: unequal classical planetary segments"
    elif division == 40:
        target = ((0 if odd_sign else 6) + part) % 12
        method = "D40 Khavedamsa: odd signs from Aries, even signs from Libra"
    elif division == 45:
        start = (0 if movable_fixed_dual == 0 else 4 if movable_fixed_dual == 1 else 8)
        target = (start + part) % 12
        method = "D45 Akshavedamsa: movable Aries, fixed Leo, dual Sagittarius"
    elif division == 60:
        target = ((0 if odd_sign else 6) + part) % 12
        method = "D60 Shashtiamsa: odd signs from Aries, even signs from Libra"
    else:
        # Generic equal division: useful for exploratory display only.
        start = sign if movable_fixed_dual == 0 else (sign + 8 if movable_fixed_dual == 1 else sign + 4)
        target = (start + part) % 12
        method = "Generic equal-division mapping; not validated as a classical rule for this Varga"

    return {"sign": SIGNS[target], "sign_index": target, "division": division,
            "part": part + 1, "source_longitude": round(lon, 8), "method": method}


def build_varga_chart(chart: dict, divisions: list[int] | None = None) -> dict:
    divisions = divisions or [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]
    if any(not isinstance(d, int) or d < 1 or d > 60 for d in divisions):
        raise ValueError("Each divisional chart must be an integer from 1 to 60.")
    result = {}
    for d in divisions:
        placements = {}
        for name, planet in chart.get("planets", {}).items():
            placements[name] = divisional_sign(planet["longitude_exact"] if "longitude_exact" in planet else planet["longitude"], d)
        placements["Ascendant"] = divisional_sign(chart["ascendant"]["longitude_exact"] if "longitude_exact" in chart["ascendant"] else chart["ascendant"]["longitude"], d)
        ascendant_sign = placements["Ascendant"]["sign_index"]

        for position in placements.values():
            position["house"] = (
                (position["sign_index"] - ascendant_sign) % 12
            ) + 1

        result[f"D{d}"] = {"division": d, "method": next(iter(placements.values())).get("method", "method not specified"), "placements": placements}
    return result


def _nakshatra_lord(longitude: float) -> str:
    return DASHA[int(normalize_degrees(longitude) // NAKSHATRA_SPAN) % 9][0]


def _sub_lord(longitude: float) -> str:
    # KP's 27-star span is divided proportionally by Vimshottari years.
    position = normalize_degrees(longitude) % NAKSHATRA_SPAN
    lord = _nakshatra_lord(longitude)
    start = next(i for i, (name, _) in enumerate(DASHA) if name == lord)
    cursor = 0.0
    order = [DASHA[(start + i) % 9] for i in range(9)]
    for name, years in order:
        cursor += NAKSHATRA_SPAN * years / 120
        if position < cursor + 1e-10:
            return name
    return order[-1][0]


def calculate_kp_chart(local_birth_datetime: str, latitude: float, longitude: float) -> dict:
    """Calculate sidereal Placidus cusps and KP star/sub lords."""
    dt = datetime.fromisoformat(local_birth_datetime)
    if dt.tzinfo is None:
        raise ValueError("Birth datetime must include a timezone offset.")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Coordinates are outside valid ranges.")
    utc = dt.astimezone(timezone.utc)
    hour = utc.hour + utc.minute / 60 + utc.second / 3600 + utc.microsecond / 3.6e9
    jd = swe.julday(utc.year, utc.month, utc.day, hour)
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    try:
        cusps, angles = swe.houses_ex(jd, latitude, longitude, b'P', swe.FLG_SIDEREAL)
    except Exception as exc:
        raise ValueError(f"Placidus cusps unavailable for this location/time: {exc}") from exc
    cusp_list = []
    # Support both Swiss Ephemeris cusp conventions.
    if len(cusps) == 13:
        house_cusps = cusps[1:13]
    elif len(cusps) == 12:
        house_cusps = cusps
    else:
        raise ValueError(
            f"Unexpected KP cusp count: {len(cusps)}"
        )

    for i, raw in enumerate(house_cusps, start=1):
        pos = describe_longitude(float(raw))
        cusp_list.append({"house": i, **pos, "star_lord": _nakshatra_lord(float(raw)), "sub_lord": _sub_lord(float(raw))})
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    planets = {}
    for name, pid in [("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS), ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER), ("Venus", swe.VENUS), ("Saturn", swe.SATURN), ("Rahu", swe.TRUE_NODE)]:
        raw = float(swe.calc_ut(jd, pid, flags)[0][0])
        planets[name] = {**describe_longitude(raw), "longitude_exact": raw, "star_lord": _nakshatra_lord(raw), "sub_lord": _sub_lord(raw)}
    ketu_longitude = normalize_degrees(planets["Rahu"]["longitude_exact"] + 180)
    planets["Ketu"] = {**describe_longitude(ketu_longitude), "longitude_exact": ketu_longitude,
                       "star_lord": _nakshatra_lord(ketu_longitude), "sub_lord": _sub_lord(ketu_longitude)}
    # KP planet significators: planet's occupied house plus houses owned by its sign.
    # This is a basic occupancy/ownership layer; full KP event judgement requires
    # reliable cusp ownership and the selected school's rules.
    sign_lords = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
    house_signs = {c["house"]: int(c["longitude"] // 30) for c in cusp_list}
    significators = {}
    for name, p in planets.items():
        occupied = next((c["house"] for c in cusp_list if int(p["longitude"] // 30) == house_signs[c["house"]]), None)
        owned = [h for h, si in house_signs.items() if sign_lords[si] == name]
        significators[name] = {"occupied_house": occupied, "owned_houses": owned, "star_lord": p["star_lord"], "sub_lord": p["sub_lord"]}
    return {"system": "KP (Krishnamurti Paddhati)", "ayanamsha": "Krishnamurti", "house_system": "Placidus", "birth_datetime": local_birth_datetime, "cusps": cusp_list, "planets": planets, "significators_basic": significators, "limitations": "Basic calculated KP layer. Event-specific judgement and ruling planets require separate question/time inputs; this output is not a guaranteed prediction."}


def calculate_numerology(name: str, dob: str) -> dict:
    from datetime import date
    date_obj = date.fromisoformat(dob)
    def reduce(n: int, preserve_master: bool = False) -> int:
        while n > 9 and not (preserve_master and n in (11, 22, 33)):
            n = sum(int(ch) for ch in str(n))
        return n
    digits = [int(c) for c in dob if c.isdigit()]
    vowels = set("AEIOU")
    chaldean_map = {**dict.fromkeys("AIJQY", 1), **dict.fromkeys("BKR", 2), **dict.fromkeys("CGLS", 3), **dict.fromkeys("DMT", 4), **dict.fromkeys("EHNX", 5), **dict.fromkeys("UVW", 6), **dict.fromkeys("OZ", 7), **dict.fromkeys("FP", 8)}
    pyth_map = {ch: (i % 9) + 1 for i, ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
    letters = [c for c in name.upper() if c.isalpha() and c in chaldean_map]
    pyletters = [c for c in name.upper() if c.isalpha() and c in pyth_map]
    return {"name": name, "date_of_birth": dob, "birth_number": reduce(date_obj.day), "life_path": reduce(sum(digits), True), "chaldean_name_number": reduce(sum(chaldean_map[c] for c in letters)), "pythagorean_expression_number": reduce(sum(pyth_map[c] for c in pyletters), True), "method_note": "Traditional numerology is symbolic, not scientifically validated. Name-number systems and transliteration conventions differ."}

MAJOR = ["The Fool", "The Magician", "The High Priestess", "The Empress", "The Emperor", "The Hierophant", "The Lovers", "The Chariot", "Strength", "The Hermit", "Wheel of Fortune", "Justice", "The Hanged Man", "Death", "Temperance", "The Devil", "The Tower", "The Star", "The Moon", "The Sun", "Judgement", "The World"]
SUITS = ["Cups", "Wands", "Swords", "Pentacles"]
RANKS = ["Ace", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Page", "Knight", "Queen", "King"]
MEANINGS = {"The Fool": "new beginnings, openness, and a step into the unknown", "The Magician": "using available skills and resources intentionally", "The High Priestess": "reflection, intuition, and information not yet clear", "The Empress": "nurturing, creativity, and growth", "The Emperor": "structure, boundaries, and responsibility", "The Lovers": "values, connection, and meaningful choices", "The Chariot": "direction, discipline, and focused effort", "Strength": "patience, courage, and gentle self-control", "The Hermit": "solitude, study, and inner reflection", "Wheel of Fortune": "cycles, change, and factors outside one's control", "Justice": "accountability, balance, and fair decisions", "Death": "an ending that makes room for transition", "Temperance": "moderation, integration, and balance", "The Tower": "disruption that reveals a weak foundation", "The Star": "renewed hope and steady healing", "The Moon": "uncertainty, imagination, and checking assumptions", "The Sun": "clarity, vitality, and openness", "The World": "completion and integration"}

def draw_tarot(spread: str = "three_card", count: int | None = None) -> dict:
    spreads = {"one_card": 1, "three_card": 3, "past_present_future": 3, "celtic_cross": 10, "relationship": 5, "career": 5, "decision": 3}
    if spread not in spreads:
        raise ValueError(f"Unsupported spread. Choose one of: {', '.join(spreads)}")
    n = count if count is not None else spreads[spread]
    if not 1 <= n <= 10:
        raise ValueError("Card count must be from 1 to 10.")
    deck = MAJOR + [f"{rank} of {suit}" for suit in SUITS for rank in RANKS]
    cards = _rng.sample(deck, n)
    positions = {"one_card": ["Guidance"], "three_card": ["Situation", "Challenge", "Guidance"], "past_present_future": ["Past", "Present", "Future",], "relationship": ["You", "Other perspective", "Dynamic", "Challenge", "Guidance"], "career": ["Current position", "Strength", "Challenge", "Opportunity", "Guidance"], "decision": ["Option A", "Option B", "What to consider"], "celtic_cross": ["Present", "Challenge", "Foundation", "Recent past", "Possible focus", "Near-term theme", "Your stance", "Environment", "Hopes and concerns", "Reflection"]}.get(spread, [f"Card {i+1}" for i in range(n)])
    out = []
    for i, card in enumerate(cards):
        reversed_card = bool(_rng.getrandbits(1))
        meaning = MEANINGS.get(card, "reflect on the card's traditional symbolism in the context of this position")
        out.append({"position": positions[i] if i < len(positions) else f"Card {i+1}", "card": card, "orientation": "reversed" if reversed_card else "upright", "symbolic_prompt": ("reconsider or blocked expression of " if reversed_card else "explore ") + meaning})
    return {"spread": spread, "cards": out, "selection": "Cards were randomly simulated by the system; no physical deck was used.", "limitation": "Tarot is a symbolic reflection practice, not a guaranteed prediction or proof of another person's private thoughts."}


# Phase 7A: calculation foundation repair
