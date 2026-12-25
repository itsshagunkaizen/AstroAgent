import re
from typing import Any


SIGN_NAMES = {
    "aries": ["aries", "mesh", "मेष"],
    "taurus": ["taurus", "vrishabh", "वृषभ"],
    "gemini": ["gemini", "mithun", "मिथुन"],
    "cancer": ["cancer", "kark", "कर्क"],
    "leo": ["leo", "singh", "सिंह"],
    "virgo": ["virgo", "kanya", "कन्या"],
    "libra": ["libra", "tula", "तुला"],
    "scorpio": ["scorpio", "vrishchik", "वृश्चिक"],
    "sagittarius": ["sagittarius", "dhanu", "धनु"],
    "capricorn": ["capricorn", "makar", "मकर"],
    "aquarius": ["aquarius", "kumbh", "कुंभ"],
    "pisces": ["pisces", "meen", "मीन"],
}

PLANET_NAMES = {
    "Sun": ["sun", "surya", "सूर्य"],
    "Moon": ["moon", "chandra", "चंद्र"],
    "Mars": ["mars", "mangal", "मंगल"],
    "Mercury": ["mercury", "budh", "बुध"],
    "Jupiter": ["jupiter", "guru", "बृहस्पति"],
    "Venus": ["venus", "shukra", "शुक्र"],
    "Saturn": ["saturn", "shani", "शनि"],
    "Rahu": ["rahu", "राहु"],
    "Ketu": ["ketu", "केतु"],
}


def _normalize_sign(value: str) -> str | None:
    value = value.strip().casefold()

    for sign, names in SIGN_NAMES.items():
        if value in [name.casefold() for name in names]:
            return sign

    return None


def _find_signs(text: str) -> list[str]:
    found = []

    for sign, names in SIGN_NAMES.items():
        for name in names:
            pattern = (
                rf"(?<!\w){re.escape(name)}(?!\w)"
            )
            if re.search(pattern, text, re.IGNORECASE):
                found.append(sign)
                break

    return found


def _extract_labeled_signs(text: str) -> list[str]:
    """Extract every recognizable sign following a sign/rashi label."""
    found = []

    pattern = (
        r"(?:sign|rashi|राशि)"
        r"\s*[:=\-]?\s*"
        r"([^\n.!?;]*)"
    )

    for match in re.finditer(pattern, text, re.IGNORECASE):
        found.extend(_find_signs(match.group(1)))

    return found



def _clean_markdown(text):
    return text.replace("**", "").replace("__", "").replace("`", "")


def _is_section_boundary(line):
    return bool(
        re.match(r"^\s*#{1,6}\s+", line)
        or re.match(r"^\s*(?:\*\*)?\s*\d+\s*[.)]", line)
    )



def _extract_subject_section(answer, names):
    aliases = ["ascendant", "lagna", "\u0932\u0917\u094d\u0928"]

    for values in PLANET_NAMES.values():
        aliases.extend(values)

    target = {name.casefold() for name in names}

    subject_pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(
            re.escape(name)
            for name in sorted(set(aliases), key=len, reverse=True)
        )
        + r")(?!\w)",
        re.IGNORECASE,
    )

    sections = []
    active = False

    for line in answer.splitlines():
        if _is_section_boundary(line):
            active = False

        # Preserve decimal degrees while splitting prose.
        clauses = re.split(
            r";|[!?]|(?<!\d)\.(?!\d)",
            line,
        )

        for clause in clauses:
            matches = list(subject_pattern.finditer(clause))

            if not matches:
                if active and re.match(
                    r"^\s*[-*]?\s*(?:sign|rashi|nakshatra|"
                    r"pada|paada|degree|longitude|house|"
                    r"sidereal\s+longitude|absolute\s+longitude|"
                    r"degrees?\s+(?:within|in)\s+sign|"
                    r"\u0930\u093e\u0936\u093f|"
                    r"\u0928\u0915\u094d\u0937\u0924\u094d\u0930|"
                    r"\u092a\u093e\u0926|"
                    r"\u091a\u0930\u0923|"
                    r"\u0905\u0902\u0936|"
                    r"\u092d\u093e\u0935)",
                    clause,
                    re.IGNORECASE,
                ):
                    sections.append(clause.strip())
                continue

            for index, match in enumerate(matches):
                active = match.group().casefold() in target

                if not active:
                    continue

                stop = (
                    matches[index + 1].start()
                    if index + 1 < len(matches)
                    else len(clause)
                )

                fragment = clause[match.start():stop].strip()

                if fragment:
                    sections.append(fragment)

    return "\n".join(sections) if sections else None


def _get_ascendant_section(answer):
    return _extract_subject_section(
        answer,
        ["ascendant", "lagna", "\u0932\u0917\u094d\u0928"],
    )


def _get_planet_section(answer, planet_names):
    return _extract_subject_section(answer, planet_names)


def _validate_section_sign(
    section: str | None,
    expected_sign: str,
    label: str,
) -> list[str]:
    if not section:
        return [f"{label} sign is missing from the answer."]

    claimed_signs = _extract_labeled_signs(section)

    # Fallback for conventional formats such as "Ascendant: Libra".
    if not claimed_signs:
        claimed_signs = _find_signs(section)

    if not claimed_signs:
        return [f"{label} sign is missing from the answer."]

    errors = []

    for claimed_sign in claimed_signs:
        if claimed_sign != expected_sign.casefold():
            errors.append(
                f"{label} sign contradiction: calculated "
                f"{expected_sign}, but answer claims {claimed_sign}."
            )

    return errors


def _validate_planet_nakshatra_pada(
    answer: str,
    planets: dict[str, Any],
) -> list[str]:
    errors = []
    sentences = re.split(r"[.!?\n;]+", answer)

    for planet, names in PLANET_NAMES.items():
        position = planets.get(planet)

        if not isinstance(position, dict):
            continue

        expected_nakshatra = position.get("nakshatra")
        expected_pada = position.get("pada")

        if not isinstance(expected_nakshatra, str):
            continue

        subject_section = _get_planet_section(answer, names)

        if not subject_section:
            continue

        for sentence in re.split(r"[!?\n;]+", subject_section):
            if not any(
                re.search(
                    rf"(?<!\w){re.escape(name)}(?!\w)",
                    sentence,
                    re.IGNORECASE,
                )
                for name in names
            ):
                continue

            nak_match = re.search(
                r"(?:is\s+in|in)\s+(.+?)\s+(?:nakshatra|नक्षत्र)",
                sentence,
                re.IGNORECASE,
            )

            if nak_match:
                claimed = nak_match.group(1).strip().rstrip(",:")

                if claimed.casefold() != expected_nakshatra.casefold():
                    errors.append(
                        f"{planet} nakshatra contradiction: "
                        f"'{claimed}', expected '{expected_nakshatra}'."
                    )

            pada_match = re.search(
                r"(?:pada|paada|पाद)\s*[:\-]?\s*(\d+)",
                sentence,
                re.IGNORECASE,
            )

            if pada_match and expected_pada is not None:
                claimed_pada = int(pada_match.group(1))

                if claimed_pada != int(expected_pada):
                    errors.append(
                        f"{planet} pada contradiction: "
                        f"{claimed_pada}, expected {expected_pada}."
                    )

    return errors


def validate_interpretation(
    answer: str,
    chart_context: dict[str, Any] | None,
    question: str | None = None,
) -> tuple[bool, list[str]]:

    if not isinstance(answer, str) or not answer.strip():
        return False, ["The generated interpretation is empty."]

    if not isinstance(chart_context, dict):
        return True, []

    answer = _clean_markdown(answer)

    answer = re.sub(
        r"\b(\d+)(?:st|nd|rd|th)\s+(?:pada|paada)\b",
        r"Pada \1",
        answer,
        flags=re.IGNORECASE,
    )

    errors = []

    birth_chart = chart_context.get("birth_chart") or {}

    if not isinstance(birth_chart, dict):
        birth_chart = {}

    ascendant = (
        birth_chart.get("ascendant")
        or chart_context.get("ascendant")
    )

    if isinstance(ascendant, dict):
        expected_sign = ascendant.get("sign")

        if isinstance(expected_sign, str):
            section = _get_ascendant_section(answer)

            errors.extend(
                _validate_section_sign(
                    section,
                    expected_sign,
                    "Ascendant",
                )
            )

        expected_nakshatra = ascendant.get("nakshatra")

        if isinstance(expected_nakshatra, str):
            if expected_nakshatra.casefold() not in answer.casefold():
                errors.append(
                    f"Supplied Ascendant nakshatra "
                    f"{expected_nakshatra} is missing from the answer."
                )

        expected_pada = ascendant.get("pada")

        if isinstance(expected_pada, int):
            pada_patterns = [
                rf"\bpada\s*[:\-]?\s*{expected_pada}\b",
                rf"पाद\s*[:\-]?\s*{expected_pada}\b",
            ]

            if not any(
                re.search(pattern, answer, re.IGNORECASE)
                for pattern in pada_patterns
            ):
                errors.append(
                    f"Supplied Ascendant pada {expected_pada} "
                    f"is missing from the answer."
                )

    planets = birth_chart.get("planets")

    if isinstance(planets, dict):
        for planet, names in PLANET_NAMES.items():
            position = planets.get(planet)

            if not isinstance(position, dict):
                continue

            expected_sign = position.get("sign")

            if isinstance(expected_sign, str):
                section = _get_planet_section(answer, names)

                if section is not None:
                    claimed_signs = _extract_labeled_signs(section)

                    if not claimed_signs:
                        claimed_signs = _find_signs(section)

                    nakshatra_only = re.search(
                        r"\b(?:nakshatra|pada|paada)\b",
                        section,
                        re.IGNORECASE,
                    )

                    if claimed_signs:
                        errors.extend(
                            _validate_section_sign(
                                section,
                                expected_sign,
                                planet,
                            )
                        )
                    elif not nakshatra_only:
                        errors.append(
                            f"{planet} sign is missing from the answer."
                        )

        errors.extend(_validate_planet_nakshatra_pada(answer, planets))

    errors.extend(
        _validate_extra_fields(answer, birth_chart, ascendant)
    )

    if question is not None:
        ascendant_requested = bool(re.search(
            r"(?<!\w)(?:ascendant|lagna|\u0932\u0917\u094d\u0928)(?!\w)",
            question,
            re.IGNORECASE,
        ))

        filtered = []

        for error in errors:
            lower = error.casefold()

            if "missing" in lower:
                if not ascendant_requested and "ascendant" in lower:
                    continue

                if any(
                    lower.startswith(planet.casefold() + " sign is missing")
                    for planet in PLANET_NAMES
                ):
                    aliases = next(
                        names for planet, names in PLANET_NAMES.items()
                        if lower.startswith(planet.casefold() + " sign is missing")
                    )

                    requested = any(
                        re.search(
                            rf"(?<!\w){re.escape(alias)}(?!\w)",
                            question,
                            re.IGNORECASE,
                        )
                        for alias in aliases
                    )

                    if not requested:
                        continue

            filtered.append(error)

        errors = filtered

    errors.extend(
        _validate_extended_facts(answer, chart_context)
    )

    return not errors, list(dict.fromkeys(errors))


# Phase 5: additional placement validation.

NAKSHATRA_ALIASES = {
    "Ashwini": ["Ashwini", "Ashvini", "\u0905\u0936\u094d\u0935\u093f\u0928\u0940"],
    "Bharani": ["Bharani", "\u092d\u0930\u0923\u0940"],
    "Krittika": ["Krittika", "Kritika", "\u0915\u0943\u0924\u094d\u0924\u093f\u0915\u093e"],
    "Rohini": ["Rohini", "\u0930\u094b\u0939\u093f\u0923\u0940"],
    "Mrigashira": ["Mrigashira", "Mrigashirsha"],
    "Ardra": ["Ardra", "Aardra"],
    "Punarvasu": ["Punarvasu"],
    "Pushya": ["Pushya"],
    "Ashlesha": ["Ashlesha", "Aslesha"],
    "Magha": ["Magha", "Makha"],
    "Purva Phalguni": ["Purva Phalguni", "Poorva Phalguni"],
    "Uttara Phalguni": ["Uttara Phalguni"],
    "Hasta": ["Hasta"],
    "Chitra": ["Chitra"],
    "Swati": ["Swati", "Svati", "\u0938\u094d\u0935\u093e\u0924\u0940"],
    "Vishakha": ["Vishakha", "Visakha"],
    "Anuradha": ["Anuradha"],
    "Jyeshtha": ["Jyeshtha", "Jyestha"],
    "Mula": ["Mula", "Moola"],
    "Purva Ashadha": ["Purva Ashadha", "Poorva Ashadha"],
    "Uttara Ashadha": ["Uttara Ashadha"],
    "Shravana": ["Shravana", "Sravana"],
    "Dhanishta": ["Dhanishta", "Dhanishtha"],
    "Shatabhisha": ["Shatabhisha", "Shatabhishak"],
    "Purva Bhadrapada": ["Purva Bhadrapada", "Poorva Bhadrapada"],
    "Uttara Bhadrapada": ["Uttara Bhadrapada"],
    "Revati": ["Revati", "Rewati"],
}


def _recognized_nakshatras(text):
    found = set()

    for canonical, aliases in NAKSHATRA_ALIASES.items():
        for alias in aliases:
            if re.search(
                rf"(?<!\w){re.escape(alias)}(?!\w)",
                text,
                re.IGNORECASE,
            ):
                found.add(canonical.casefold())

    return found


def _validate_extra_placement_fields(section, position, label):
    if not section:
        return []

    errors = []

    expected_nakshatra = position.get("nakshatra")
    expected_pada = position.get("pada")

    nak_pattern = (
        r"(?:nakshatra|\u0928\u0915\u094d\u0937\u0924\u094d\u0930)"
        r"\s*[:=]\s*([^\n,;.!?]+)"
    )

    for match in re.finditer(
        nak_pattern, section, re.IGNORECASE
    ):
        claimed = _recognized_nakshatras(match.group(1))

        if isinstance(expected_nakshatra, str):
            for value in claimed:
                if value != expected_nakshatra.casefold():
                    errors.append(
                        f"{label} nakshatra contradiction: "
                        f"{value}, expected {expected_nakshatra}."
                    )

    pada_pattern = (
        r"(?<!\w)(?:pada|paada|\u092a\u093e\u0926|"
        r"\u091a\u0930\u0923)"
        r"\s*[:=\-]?\s*(\d+)"
    )

    claimed_padas = [
        int(value) for value in re.findall(
            pada_pattern, section, re.IGNORECASE
        )
    ]

    if expected_pada is not None:
        for claimed in claimed_padas:
            if claimed != int(expected_pada):
                errors.append(
                    f"{label} pada contradiction: "
                    f"{claimed}, expected {expected_pada}."
                )

    if label == "Ascendant":
        if isinstance(expected_nakshatra, str):
            if expected_nakshatra.casefold() not in (
                _recognized_nakshatras(section)
            ):
                errors.append(
                    "Ascendant nakshatra missing from its section."
                )

        if isinstance(expected_pada, int):
            if expected_pada not in claimed_padas:
                errors.append(
                    "Ascendant pada missing from its section."
                )

    # Validate decimal degrees and degree-minute-second notation.
    absolute = position.get(
        "longitude_exact", position.get("longitude")
    )

    relative = position.get("degrees_in_sign")

    if relative is None and isinstance(absolute, (int, float)):
        relative = absolute % 30

    degree_pattern = (
        r"(?<![\w.])"
        r"(?P<degree>\d+(?:\.\d+)?)"
        r"[ \t]*(?:\u00b0|degrees?\b)"
        r"(?:[ \t]*(?P<minute>\d+(?:\.\d+)?)"
        r"[ \t]*['\u2032]"
        r"(?:[ \t]*(?P<second>\d+(?:\.\d+)?)"
        r'[ \t]*["\u2033])?)?'
    )

    for match in re.finditer(
        degree_pattern, section, re.IGNORECASE
    ):
        degree_text = match.group("degree")
        minute_text = match.group("minute")
        second_text = match.group("second")

        claimed = float(degree_text)

        if minute_text is not None:
            minute = float(minute_text)
            second = float(second_text or 0)

            if minute >= 60 or second >= 60:
                errors.append(
                    f"{label} invalid degree notation."
                )
                continue

            claimed += minute / 60 + second / 3600

            tolerance = (
                0.5 / 3600
                if second_text is not None
                else 0.5 / 60
            )
        else:
            decimals = len(
                degree_text.partition(".")[2]
            )
            tolerance = 0.5 * 10 ** (-decimals)

        # Allow only the rounding implied by displayed precision.
        tolerance += 0.000001

        line_start = section.rfind(
            "\n", 0, match.start()
        ) + 1

        prefix = section[
            line_start:match.start()
        ].casefold()

        if "longitude" in prefix:
            candidates = [absolute]
        elif (
            "within sign" in prefix
            or "in sign" in prefix
        ):
            candidates = [relative]
        else:
            # An unlabeled degree can represent either convention.
            candidates = [relative, absolute]

        candidates = [
            value for value in candidates
            if isinstance(value, (int, float))
        ]

        if candidates and not any(
            abs(claimed - value) <= tolerance
            for value in candidates
        ):
            errors.append(
                f"{label} degree contradiction: "
                f"claimed {claimed:.6f}, "
                f"expected {candidates}."
            )

    return errors


def _validate_extra_fields(answer, birth_chart, ascendant):
    errors = []

    if isinstance(ascendant, dict):
        errors.extend(
            _validate_extra_placement_fields(
                _get_ascendant_section(answer),
                ascendant,
                "Ascendant",
            )
        )

    planets = birth_chart.get("planets")

    if isinstance(planets, dict):
        for planet, aliases in PLANET_NAMES.items():
            position = planets.get(planet)

            if isinstance(position, dict):
                errors.extend(
                    _validate_extra_placement_fields(
                        _get_planet_section(answer, aliases),
                        position,
                        planet,
                    )
                )

    return errors


# Phase 6E: extended natal and current-period validation.

def _validate_extended_facts(answer, context):
    errors = []

    chart = context.get("birth_chart") or {}
    planets = chart.get("planets") or {}

    for planet, aliases in PLANET_NAMES.items():
        position = planets.get(planet)

        if not isinstance(position, dict):
            continue

        section = _get_planet_section(answer, aliases)

        if not section:
            continue

        for fragment in section.splitlines():

            # Do not compare explicitly scoped transit or varga
            # statements against natal placements.
            if re.search(
                r"\b(?:transit|transiting|gochar|navamsa|"
                r"dashamsa|divisional|D9|D10|D24)\b",
                fragment,
                re.IGNORECASE,
            ):
                continue

            # Check explicit planetary motion claims.
            retrograde = position.get("retrograde")

            if isinstance(retrograde, bool):

                motion = re.search(
                    r"\b(?:not\s+retrograde|non[- ]retrograde|"
                    r"retrograde|retrogression|direct\s+motion|"
                    r"is\s+direct)\b",
                    fragment,
                    re.IGNORECASE,
                )

                if motion:
                    value = motion.group().casefold()

                    claimed_retrograde = value in (
                        "retrograde", "retrogression"
                    )

                    if claimed_retrograde != retrograde:
                        errors.append(
                            f"{planet} motion contradiction: "
                            f"claimed {value}, "
                            f"calculated retrograde={retrograde}."
                        )

            # Check explicit house placement claims.
            expected_house = position.get("whole_sign_house")

            if isinstance(expected_house, int):

                patterns = (
                    r"\b(?:placed|positioned|located|sits|"
                    r"resides|is)\s+(?:also\s+)?in\s+"
                    r"(?:the\s+)?(\d{1,2})"
                    r"(?:st|nd|rd|th)?\s+house\b",

                    r"\b(?:also\s+)?in\s+(?:your\s+|the\s+)?"
                    r"(\d{1,2})(?:st|nd|rd|th)?\s+house\b",

                    r"\bhouse\s*[:=]\s*(\d{1,2})\b",
                )

                for pattern in patterns:
                    for match in re.finditer(
                        pattern, fragment, re.IGNORECASE
                    ):
                        claimed = int(match.group(1))

                        if claimed != expected_house:
                            errors.append(
                                f"{planet} house contradiction: "
                                f"claimed {claimed}, "
                                f"calculated {expected_house}."
                            )

    # Validate explicitly current Dasha claims.
    current_periods = {
        "mahadasha": (
            context.get("current_mahadasha") or {}
        ).get("lord"),

        "antardasha": (
            context.get("current_antardasha") or {}
        ).get("antardasha_lord"),

        "pratyantardasha": (
            context.get("current_pratyantardasha") or {}
        ).get("pratyantardasha_lord"),
    }

    for sentence in re.split(r"[.!?;\n]+", answer):

        if not re.search(
            r"\b(?:current|currently|presently|ongoing|abhi)\b",
            sentence,
            re.IGNORECASE,
        ):
            continue

        if re.search(
            r"\b(?:birth|previous|future|next|upcoming)\b",
            sentence,
            re.IGNORECASE,
        ):
            continue

        for planet, aliases in PLANET_NAMES.items():

            names = "|".join(
                re.escape(alias) for alias in aliases
            )

            for period, expected in current_periods.items():

                if not isinstance(expected, str):
                    continue

                patterns = (
                    rf"(?<!\w)(?:{names})"
                    rf"\s*(?:\(\s*)?{period}\b",

                    rf"\b{period}\s*"
                    rf"(?:lord\s*)?(?:is|:|=)\s*"
                    rf"(?:{names})(?!\w)",
                )

                if any(
                    re.search(
                        pattern, sentence, re.IGNORECASE
                    )
                    for pattern in patterns
                ):
                    if planet.casefold() != expected.casefold():
                        errors.append(
                            f"Current {period} contradiction: "
                            f"claimed {planet}, "
                            f"calculated {expected}."
                        )

    return list(dict.fromkeys(errors))



# Phase 6H.5: dated Dasha validation.

from app.dasha_retrieval import get_dasha_at
from app.date_parser import parse_date_request, reference_date

_DATE_DASHA_LORDS = {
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
}


def validate_dated_dasha_claims(answer, context):

    if not isinstance(context, dict):
        return []

    if not context.get("vimshottari_mahadasha"):
        return []

    errors = []

    lord_pattern = "|".join(_DATE_DASHA_LORDS)

    level_pattern = (
        r"pratyantardasha|antardasha|mahadasha"
    )

    patterns = [
        re.compile(
            rf"\b({level_pattern})\s*"
            rf"(?:lord\s*)?(?::|=|\bis\b)\s*"
            rf"({lord_pattern})\b",
            re.IGNORECASE,
        ),
        re.compile(
            rf"\b({lord_pattern})\s+"
            rf"({level_pattern})\b",
            re.IGNORECASE,
        ),
    ]

    reference = reference_date(context)

    for line in answer.splitlines():

        clean = line.replace("*", "").replace("`", "")

        # Restrict checks to explicit, single-date claims.
        # Range-wide claims require separate validation.

        parsed = parse_date_request(clean, reference)

        if not parsed:
            continue

        if parsed.get("status") != "parsed":
            continue

        if parsed.get("kind") != "date":
            continue

        if re.search(
            r"\b(?:until|ends?|starts?|from|"
            r"begins?|before|after|since|tak)\b",
            clean,
            re.IGNORECASE,
        ):
            continue

        claims = []

        for index, pattern in enumerate(patterns):

            for match in pattern.finditer(clean):

                first, second = match.groups()

                if index == 0:
                    level, lord = first, second
                else:
                    lord, level = first, second

                claims.append((
                    level.casefold(),
                    _DATE_DASHA_LORDS[lord.casefold()],
                ))

        if not claims:
            continue

        calculated = get_dasha_at(
            context, parsed["start"]
        )

        if calculated["status"] != "calculated":

            errors.append(
                "Dated Dasha claim outside calculated "
                "timeline: " + parsed["start"]
            )

            continue

        for level, claimed_lord in claims:

            period = calculated.get(level)

            lord_key = (
                "lord" if level == "mahadasha"
                else level + "_lord"
            )

            expected = (
                period.get(lord_key)
                if period else None
            )

            if expected is None:

                errors.append(
                    "Dasha data unavailable for "
                    + parsed["start"]
                    + ": "
                    + level
                )

            elif expected.casefold() != claimed_lord.casefold():

                errors.append(
                    "Dated Dasha contradiction on "
                    + parsed["start"]
                    + ": "
                    + level
                    + " calculated "
                    + expected
                    + ", claimed "
                    + claimed_lord
                    + "."
                )

    return list(dict.fromkeys(errors))


_previous_interpretation_validator = validate_interpretation


def validate_interpretation(
    answer,
    chart_context,
    question=None,
):

    valid, errors = _previous_interpretation_validator(
        answer,
        chart_context,
        question=question,
    )

    dated_errors = validate_dated_dasha_claims(
        answer, chart_context
    )

    combined = list(dict.fromkeys(
        list(errors) + dated_errors
    ))

    return valid and not combined, combined



# Phase 7B.3: Varga factual validation.

from app.varga_validator import validate_varga_claims

_pre_varga_validator = validate_interpretation


def validate_interpretation(
    answer,
    chart_context,
    question=None,
):

    # Phase 7B.4: natal and Varga scope isolation.
    from app.chart_scope import project_natal_text as isolate_natal_text

    natal_answer = isolate_natal_text(answer)

    valid, errors = _pre_varga_validator(
        natal_answer,
        chart_context,
        question=question,
    )

    varga_errors = validate_varga_claims(
        answer,
        chart_context,
        question=question,
    )

    combined = list(dict.fromkeys(
        list(errors) + varga_errors
    ))

    return valid and not combined, combined


# D1 whole-sign classical house lordship verification.

_D1_RASHI_LORDS = {
    "aries": "Mars",
    "taurus": "Venus",
    "gemini": "Mercury",
    "cancer": "Moon",
    "leo": "Sun",
    "virgo": "Mercury",
    "libra": "Venus",
    "scorpio": "Mars",
    "sagittarius": "Jupiter",
    "capricorn": "Saturn",
    "aquarius": "Saturn",
    "pisces": "Jupiter",
}


def calculate_natal_house_lords(context):
    if not isinstance(context, dict):
        return {}

    chart = context.get("birth_chart") or context
    ascendant = chart.get("ascendant") or {}

    sign = _normalize_sign(
        str(ascendant.get("sign", ""))
    )

    signs = list(_D1_RASHI_LORDS)

    if sign not in signs:
        return {}

    start = signs.index(sign)
    planets = chart.get("planets") or {}
    result = {}

    for house in range(1, 13):
        house_sign = signs[(start + house - 1) % 12]
        lord = _D1_RASHI_LORDS[house_sign]
        position = planets.get(lord) or {}

        result[str(house)] = {
            "sign": house_sign.title(),
            "lord": lord,
            "lord_placed_in_house": position.get(
                "whole_sign_house"
            ),
            "lord_sign": position.get("sign"),
        }

    return result


def validate_natal_house_lordship(answer, context):
    import unicodedata
    from app.chart_scope import project_natal_text as isolate_natal_text

    expected = calculate_natal_house_lords(context)

    if not expected:
        return []

    clean = unicodedata.normalize("NFKC", answer)
    clean = _clean_markdown(clean)
    clean = isolate_natal_text(clean)

    aliases = {
        alias.casefold(): name
        for name, names in PLANET_NAMES.items()
        for alias in [name, *names]
    }

    planet = (
        r"(?P<planet>"
        + "|".join(
            re.escape(x)
            for x in sorted(aliases, key=len, reverse=True)
        )
        + r")(?!\w)"
    )

    house = (
        r"(?<!\d)(?P<house>1[0-2]|[1-9])"
        r"(?:st|nd|rd|th)?\s*(?:house|bhava?)\b"
    )

    patterns = [
        house
        + r"(?:[ \t]*\([^()\n]*\))?\s*"
        + r"(?:(?:is|ka|ke)\s+)?"
        + r"(?:ruled\s+by|owned\s+by|governed\s+by|lord|ruler|swami)"
        + r"\s*(?:(?:is|hai)\s+)?[:=\-]?\s*"
        + planet,

        r"(?:lord|ruler|swami)\s+of\s+(?:the\s+)?"
        + house
        + r"\s*(?:is\s+|[:=\-]\s*)?"
        + planet,

        planet
        + r"\s+(?:is\s+(?:the\s+)?(?:lord|ruler)\s+of|rules|owns)"
        + r"\s+(?:the\s+)?"
        + house,
    ]

    errors = []

    for pattern in patterns:
        for match in re.finditer(
            pattern, clean, re.IGNORECASE
        ):
            number = match.group("house")
            claimed = aliases[
                match.group("planet").casefold()
            ]

            actual = expected[number]["lord"]

            if claimed != actual:
                errors.append(
                    f"D1 house {number} lordship contradiction: "
                    f"claimed {claimed}, calculated {actual}."
                )

    return list(dict.fromkeys(errors))


_previous_house_lord_validator = validate_interpretation


def validate_interpretation(
    answer, chart_context, question=None
):
    valid, errors = _previous_house_lord_validator(
        answer, chart_context, question=question
    )

    lordship_errors = validate_natal_house_lordship(
        answer, chart_context
    )

    combined = list(dict.fromkeys(
        list(errors) + lordship_errors
    ))

    return valid and not combined, combined


# Keep Dasha checks global even when chart-specific placement clauses are isolated.
_scope_previous_validator = validate_interpretation

def validate_interpretation(answer, chart_context, question=None):
    valid, errors = _scope_previous_validator(answer, chart_context, question=question)
    if not isinstance(answer, str) or not isinstance(chart_context, dict):
        return valid, errors
    current = [
        error for error in _validate_extended_facts(answer, chart_context)
        if error.startswith("Current ")
    ]
    dated = validate_dated_dasha_claims(answer, chart_context)
    combined = list(dict.fromkeys(list(errors) + current + dated))
    return valid and not combined, combined


_before_ambiguity_validator = validate_interpretation


def validate_interpretation(answer, chart_context, question=None):
    from app.varga_validator import validate_ambiguous_chart_claims

    valid, errors = _before_ambiguity_validator(
        answer, chart_context, question=question
    )

    ambiguity_errors = (
        validate_ambiguous_chart_claims(answer)
        if isinstance(answer, str)
        else []
    )

    combined = list(dict.fromkeys(
        list(errors) + ambiguity_errors
    ))

    return valid and not combined, combined


# Explicit current Dasha date-range verification.

def validate_current_dasha_date_ranges(
    answer, context, question=None
):
    import unicodedata
    from datetime import date

    if not isinstance(context, dict):
        return []

    months = {
        name: i for i, name in enumerate(
            ("jan", "feb", "mar", "apr", "may", "jun",
             "jul", "aug", "sep", "oct", "nov", "dec"),
            start=1
        )
    }

    month_pattern = (
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
        r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
        r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    )

    date_pattern = (
        rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|"
        rf"\d{{1,2}}\s+{month_pattern}\s+\d{{4}})"
    )

    range_pattern = re.compile(
        rf"({date_pattern})\s*"
        rf"(?:to|tak|[-\u2013\u2014])\s*"
        rf"({date_pattern})",
        re.IGNORECASE
    )

    label_pattern = re.compile(
        r"^\s*(?:[-*+]\s+)?"
        r"(?:current\s+)?"
        r"(pratyantardasha|antardasha|mahadasha)"
        r"\s*(?:lord\s*)?[:=]\s*([A-Za-z]+)",
        re.IGNORECASE
    )

    def parse_date(value):
        value = value.strip()

        if re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", value
        ):
            return date.fromisoformat(value)

        day, month, year = value.split()

        return date(
            int(year),
            months[month.casefold()[:3]],
            int(day)
        )

    historical_request = bool(re.search(
        r"\b(?:19|20|21)\d{2}\b|"
        r"\b(?:birth|past|previous|future|next|"
        r"upcoming|janm|janam)\b",
        question or "",
        re.IGNORECASE
    ))

    errors = []
    current_heading = False

    for raw in answer.splitlines():

        line = unicodedata.normalize("NFKC", raw)
        line = _clean_markdown(line)

        if line.lstrip().startswith("#"):
            current_heading = bool(re.search(
                r"\b(?:current|present|ongoing|abhi)\b|"
                r"\u0935\u0930\u094d\u0924\u092e\u093e\u0928",
                line,
                re.IGNORECASE
            ))
            continue

        matched = label_pattern.match(line)

        if not matched:
            continue

        level = matched.group(1).casefold()
        claimed_lord = matched.group(2)

        period = context.get("current_" + level)

        if not isinstance(period, dict):
            continue

        lord_key = (
            "lord" if level == "mahadasha"
            else level + "_lord"
        )

        expected_lord = period.get(lord_key)

        if not isinstance(expected_lord, str):
            continue

        explicit_current = (
            current_heading
            or bool(re.search(
                r"\b(?:current|currently|ongoing)\b",
                line,
                re.IGNORECASE
            ))
        )

        if historical_request and not explicit_current:
            continue

        if claimed_lord.casefold() != expected_lord.casefold():
            if explicit_current:
                errors.append(
                    f"Current {level} lord contradiction: "
                    f"claimed {claimed_lord}, "
                    f"calculated {expected_lord}."
                )
            continue

        match = range_pattern.search(line)

        if not match:
            continue

        try:
            claimed = tuple(
                parse_date(x) for x in match.groups()
            )

            expected = (
                date.fromisoformat(str(period["start"])[:10]),
                date.fromisoformat(str(period["end"])[:10]),
            )

        except (KeyError, TypeError, ValueError):
            continue

        for label, actual, calculated in zip(
            ("start", "end"), claimed, expected
        ):
            if actual != calculated:
                errors.append(
                    f"Current {level} {label} date contradiction: "
                    f"claimed {actual.isoformat()}, "
                    f"calculated {calculated.isoformat()}."
                )

    return list(dict.fromkeys(errors))


_before_period_date_validator = validate_interpretation


def validate_interpretation(answer, chart_context, question=None):

    valid, errors = _before_period_date_validator(
        answer, chart_context, question=question
    )

    date_errors = (
        validate_current_dasha_date_ranges(
            answer, chart_context, question
        )
        if isinstance(answer, str)
        else []
    )

    combined = list(dict.fromkeys(
        list(errors) + date_errors
    ))

    return valid and not combined, combined
