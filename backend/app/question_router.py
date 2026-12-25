
import re


SUBJECTS = {
    "Ascendant": ("ascendant", "lagna", "\u0932\u0917\u094d\u0928"),
    "Sun": ("sun", "surya", "\u0938\u0942\u0930\u094d\u092f"),
    "Moon": ("moon", "chandra", "\u091a\u0902\u0926\u094d\u0930"),
    "Mars": ("mars", "mangal", "\u092e\u0902\u0917\u0932"),
    "Mercury": ("mercury", "budh", "\u092c\u0941\u0927"),
    "Jupiter": ("jupiter", "guru", "\u0917\u0941\u0930\u0941"),
    "Venus": ("venus", "shukra", "\u0936\u0941\u0915\u094d\u0930"),
    "Saturn": ("saturn", "shani", "\u0936\u0928\u093f"),
    "Rahu": ("rahu", "\u0930\u093e\u0939\u0941"),
    "Ketu": ("ketu", "\u0915\u0947\u0924\u0941"),
}


def contains(text, term):
    return bool(re.search(
        rf"(?<!\w){re.escape(term)}(?!\w)",
        text,
        re.IGNORECASE,
    ))


def route_chart_facts(question, context):
    if not isinstance(context, dict):
        return None

    text = question.casefold().strip()

    interpretive_terms = (
        "effect", "impact", "meaning", "prediction",
        "career", "marriage", "health", "future",
        "relationship", "spiritual", "interpret",
        "analysis", "analyse", "analyze", "why",
        "how", "strength", "weakness", "remedy",
        "remedies", "transit", "dasha", "house",
        "yoga", "compatibility", "phal", "prabhav",
        "asar", "upay", "gochar", "explain",
    )

    if any(contains(text, term) for term in interpretive_terms):
        return None

    fact_terms = (
        "sign", "nakshatra", "pada", "degree",
        "longitude", "placement", "position",
        "rashi", "\u0930\u093e\u0936\u093f",
        "\u0928\u0915\u094d\u0937\u0924\u094d\u0930",
    )

    if not any(term in text for term in fact_terms):
        return None

    # Route only explicit factual requests.
    if not re.match(
        r"^(?:state|show|list|report|calculate|what is|"
        r"what are|tell me|give me|batao|btao)\b",
        text,
    ):
        return None

    subjects = [
        name for name, aliases in SUBJECTS.items()
        if any(contains(text, alias) for alias in aliases)
    ]

    if not subjects:
        if any(phrase in text for phrase in (
            "planetary positions", "planetary placements",
            "all planets", "all planetary",
        )):
            subjects = list(SUBJECTS)
        else:
            return None

    if context.get("chart_status") != "calculated":
        return (
            "Verified placements are unavailable. "
            "An exact birth time and birthplace are required."
        )

    chart = context.get("birth_chart", {})
    planets = chart.get("planets", {})

    lines = ["## Verified calculated chart facts"]

    include_degree = (
        ("degree" in text or "longitude" in text)
        and "do not include degree" not in text
        and "without degree" not in text
        and "no degree" not in text
    )

    for subject in subjects:
        position = (
            chart.get("ascendant")
            if subject == "Ascendant"
            else planets.get(subject)
        )

        lines.extend(["", f"### {subject}"])

        if not isinstance(position, dict):
            lines.append("Calculated placement unavailable.")
            continue

        for key, label in (
            ("sign", "Sign"),
            ("nakshatra", "Nakshatra"),
            ("pada", "Pada"),
        ):
            lines.append(
                f"- {label}: {position.get(key, 'Unavailable')}"
            )

        if include_degree:
            longitude = position.get(
                "longitude_exact",
                position.get("longitude"),
            )

            if isinstance(longitude, (float, int)):
                lines.append(
                    f"- Sidereal longitude: {longitude:.6f}\u00b0"
                )
                lines.append(
                    f"- Degree within sign: {longitude % 30:.6f}\u00b0"
                )

    return "\n".join(lines)
