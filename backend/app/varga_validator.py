
"""Validate explicit divisional sign and house claims."""

import re

from app.varga_intelligence import build_selected_vargas

PLANETS = {
    "sun": "Sun",
    "surya": "Sun",
    "moon": "Moon",
    "chandra": "Moon",
    "mars": "Mars",
    "mangal": "Mars",
    "mercury": "Mercury",
    "budh": "Mercury",
    "jupiter": "Jupiter",
    "guru": "Jupiter",
    "venus": "Venus",
    "shukra": "Venus",
    "saturn": "Saturn",
    "shani": "Saturn",
    "rahu": "Rahu",
    "ketu": "Ketu",
    "ascendant": "Ascendant",
    "lagna": "Ascendant",
}

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]


from app.chart_scope import CHART, scoped_fragments, clean_text

CHART_PATTERN = CHART.pattern
PLANET_PATTERN = "|".join(sorted(PLANETS, key=len, reverse=True))
SIGN_PATTERN = "|".join(SIGNS)
P = rf"\b({PLANET_PATTERN})\b(?:\s*\(\s*D[\s-]*\d{{1,3}}\s*\))?"
LINK = r"\s*[:=\-]?\s*(?:(?:is|in|placed|positioned|located|sits|resides|me|mein|the)\s+)*"
H = r"(?:house\s*[:=]?\s*(\d{1,2})\b|(\d{1,2})(?:st|nd|rd|th)?\s+house\b)"
SIGN_CLAIM = re.compile(P + LINK + rf"({SIGN_PATTERN})\b", re.I)
HOUSE_CLAIM = re.compile(
    P + LINK + rf"(?:(?:{SIGN_PATTERN})\b[\s,(/\-\u2013\u2014]*"
    r"(?:(?:in|the|and)\s+)*)?" + H, re.I)
UNSUPPORTED_FIELDS = re.compile(r"\b(?:nakshatra|pada|retrograde|longitude|degrees?)\b", re.I)

# Recognize explicit shared subjects ("Mercury and Saturn in Scorpio"),
# house-first placement phrases, and common Roman-Hindi connectors.
# Every planet in a shared subject receives BOTH stated fields. Values are
# never inferred from another planet or from the natal chart.
_VP_NAME = rf"\b(?:{PLANET_PATTERN})\b"
_VP_GROUP = rf"{_VP_NAME}(?:\s*(?:,\s*(?:and\s+|aur\s+)?|\band\b|\baur\b|&|/)\s*{_VP_NAME})*"
_VP_SIGN = rf"\b(?:{SIGN_PATTERN})\b(?:\s+(?:sign|rashi))?"
_VP_HOUSE = r"\b(?:house\s*[:=]?\s*\d{1,2}|\d{1,2}(?:st|nd|rd|th)?\s+(?:house|bhava?))\b"
_VP_SEPARATOR = r"[\s,(/\-\u2013\u2014]*(?:(?:in|of|the|and|aur|ke|ka|ki|mein|me)\s+)*"
_VP_TARGET = rf"(?:{_VP_SIGN}(?:{_VP_SEPARATOR}{_VP_HOUSE})?|{_VP_HOUSE}(?:{_VP_SEPARATOR}{_VP_SIGN})?)"
_VP_LINK = (
    r"\s*(?:[:=\-(\u2013\u2014]\s*)?"
    r"(?:(?:is|are|both|dono|together|conjunct|conjoined|in|the|"
    r"placed|positioned|located|occupies|occupy|sits|sit|resides|reside|"
    r"lies|lie|falls|fall|me|mein|at)\s+)*"
)
_VP_FORWARD = re.compile(
    rf"(?P<subjects>{_VP_GROUP}){_VP_LINK}(?P<target>{_VP_TARGET})",
    re.I,
)
_VP_REVERSE = re.compile(
    rf"(?P<target>{_VP_TARGET})\s*\)?\s*"
    r"(?:(?:is|are)\s+)?"
    r"(?:occupied\s+by|contains?|houses|has|includes|mein|me)\s+"
    rf"(?P<subjects>{_VP_GROUP})",
    re.I,
)
_VP_PLANETS = re.compile(_VP_NAME, re.I)
_VP_SIGNS = re.compile(rf"\b({SIGN_PATTERN})\b", re.I)
_VP_HOUSE_NUMBER = re.compile(
    r"\b(?:house\s*[:=]?\s*(\d{1,2})|"
    r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:house|bhava?))\b",
    re.I,
)
_VP_ALTERNATIVE = re.compile(
    rf"^\s*\)?\s*(?:and|aur|or|ya|/)\s*"
    rf"(?:{_VP_SIGN}|{_VP_HOUSE})",
    re.I,
)

def _additional_placement_claims(fragment):
    result = set()
    ambiguous = False
    for parser in (_VP_FORWARD, _VP_REVERSE):
        for match in parser.finditer(fragment):
            subjects = [
                PLANETS[name.casefold()]
                for name in _VP_PLANETS.findall(match.group("subjects"))
            ]
            target = match.group("target")
            if len(subjects) > 1 and (
                    re.search(r"\brespectively\b", fragment, re.I)
                    or _VP_ALTERNATIVE.match(fragment[match.end():])):
                ambiguous = True
                continue
            signs = _VP_SIGNS.findall(target)
            houses = [int(a or b) for a, b in _VP_HOUSE_NUMBER.findall(target)]
            for planet in subjects:
                for sign in signs:
                    result.add((planet, "sign", sign.title()))
                for house in houses:
                    result.add((planet, "house", house))
    return result, ambiguous


def _claims(fragment):
    claims = set()
    for m in SIGN_CLAIM.finditer(fragment):
        claims.add((PLANETS[m.group(1).casefold()], "sign", m.group(2).title()))
    for m in HOUSE_CLAIM.finditer(fragment):
        claims.add((PLANETS[m.group(1).casefold()], "house", int(m.group(2) or m.group(3))))

    # Explicit Markdown placement rows: Planet | Sign | House.
    if "|" in fragment:
        cells = [x.strip() for x in fragment.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0].casefold() in PLANETS:
            planet = PLANETS[cells[0].casefold()]
            for cell in cells[1:]:
                sm = re.match(rf"^({SIGN_PATTERN})\b", cell, re.I)
                if sm:
                    claims.add((planet, "sign", sm.group(1).title()))
                    # "Gemini - 5th", "Gemini (5th house)", etc.
                    hm = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?(?:\s+house)?\s*\)?\s*$", cell)
                    if hm:
                        claims.add((planet, "house", int(hm.group(1))))
                hm = re.fullmatch(r"(?:house\s*)?(\d{1,2})(?:st|nd|rd|th)?(?:\s+house)?", cell, re.I)
                if hm and (re.search(r"house|st$|nd$|rd$|th$", cell, re.I)
                           or (len(cells) == 3 and sm is None and
                               re.match(rf"^({SIGN_PATTERN})\b", cells[1], re.I))):
                    claims.add((planet, "house", int(hm.group(1))))
    additional, _ = _additional_placement_claims(fragment)
    claims.update(additional)
    return sorted(claims, key=lambda x: (x[0], x[1], str(x[2])))

def validate_varga_claims(answer, context, question=None):
    if not isinstance(context, dict) or context.get("chart_status") != "calculated":
        return []
    selected = build_selected_vargas(context, question or "")
    charts = selected["charts"] if selected else {}
    errors = []
    for raw, division, ambiguous, heading in scoped_fragments(answer):
        fragment = clean_text(raw)
        claims = _claims(fragment)
        if ambiguous:
            continue
        if division in (None, 1):
            continue
        scope = "D" + str(division)
        # Keep the previous exclusion for clearly hypothetical/negated claims.
        if re.search(r"\b(?:not|if|might|could|would|transit|transiting|gochar)\b", fragment, re.I):
            continue
        _, grouped_ambiguity = _additional_placement_claims(fragment)
        if grouped_ambiguity:
            errors.append(f"{scope} grouped placement is ambiguous; use separate planet claims.")
            continue
        if not claims:
            if (re.search(rf"\b(?:{PLANET_PATTERN})\b", fragment, re.I)
                    and re.search(rf"\b(?:{SIGN_PATTERN})\b|\b\d{{1,2}}(?:st|nd|rd|th)?\s+house\b", fragment, re.I)
                    and re.search(r"\b(?:placed|positioned|located|sign|house|mein|in)\b", fragment, re.I)
                    and not re.search(r"\b(?:lord|rules|ruler|aspect|aspects|hypothetical)\b", fragment, re.I)):
                errors.append(f"{scope} placement wording could not be verified; use one planet per claim.")
                import os
                if os.environ.get("ASTROAGENT_DEBUG_VALIDATION") == "1":
                    print("UNVERIFIED VARGA CLAUSE:", scope, fragment[:240], flush=True)
            continue
        if scope not in charts:
            errors.append(f"{scope} placement claim without supplied calculated divisional data.")
            continue
        placements = charts[scope]["placements"]
        for planet, field, claimed in claims:
            expected = placements.get(planet, {}).get(field)
            if expected is None:
                errors.append(f"{scope} {planet}: calculated {field} unavailable.")
            elif claimed != expected:
                errors.append(f"{scope} {planet} {field} contradiction: calculated {expected}, claimed {claimed}.")
        # Selected Varga evidence currently contains signs and houses, not degrees etc.
        if UNSUPPORTED_FIELDS.search(fragment):
            errors.append(f"{scope} statement uses an unsupported divisional placement field.")
    return list(dict.fromkeys(errors))


def validate_ambiguous_chart_claims(answer):
    errors = []

    for fragment, scope, ambiguous, heading in scoped_fragments(answer):
        if ambiguous and _claims(clean_text(fragment)):
            errors.append(
                "Ambiguous mixed-chart placement claim; "
                "use separate chart-specific statements."
            )

    return list(dict.fromkeys(errors))
