
"""Question-aware selection of calculated divisional charts."""

import re

from app.astrology.advanced import build_varga_chart


SUPPORTED_VARGAS = frozenset({
    1, 2, 3, 4, 7, 9, 10, 12,
    16, 20, 24, 27, 30, 40, 45, 60
})

# D60 requires separate convention and birth-time review.
AUTO_VARGAS = SUPPORTED_VARGAS - {60}

DOMAIN_RULES = {
    "career": (
        r"\b(?:career|job|profession|corporate|employment|"
        r"promotion|business|startup|naukri|placement)\b",
        (10,),
    ),
    "finance": (
        r"\b(?:finance|financial|wealth|money|income|"
        r"salary|earnings|paisa|dhan|independence)\b",
        (2, 10),
    ),
    "education": (
        r"\b(?:education|study|studies|academic|exam|"
        r"exams|college|university|padhai|learning)\b",
        (24,),
    ),
    "marriage": (
        r"\b(?:marriage|spouse|husband|wife|married|"
        r"relationship|shaadi|shadi|vivah)\b",
        (9,),
    ),
    "property": (
        r"\b(?:property|land|real estate|plot|"
        r"house purchase|zameen|makaan)\b",
        (4,),
    ),
    "spirituality": (
        r"\b(?:spiritual|spirituality|devotion|"
        r"sadhana|upasana|moksha|adhyatma)\b",
        (9, 20),
    ),
    "children": (
        r"\b(?:children|childbirth|progeny|"
        r"santaan|santan)\b",
        (7,),
    ),
    "parents": (
        r"\b(?:parents|mother|father|"
        r"mata|pita)\b",
        (12,),
    ),
    "initiative": (
        r"\b(?:courage|initiative|siblings|"
        r"entrepreneurship|entrepreneur)\b",
        (3,),
    ),
    "vehicles": (
        r"\b(?:vehicle|vehicles|car purchase|"
        r"transport|vahan)\b",
        (16,),
    ),
}


def select_vargas(question):

    text = question.casefold()

    domains = []
    automatic = set()

    for domain, (pattern, divisions) in DOMAIN_RULES.items():

        if re.search(pattern, text):
            domains.append(domain)
            automatic.update(divisions)

    explicit = {
        int(value)
        for value in re.findall(
            r"\bd[\s-]*(\d{1,3})\b", text
        )
    }

    unsupported = explicit - SUPPORTED_VARGAS
    explicit_supported = explicit & SUPPORTED_VARGAS

    selected = (
        explicit_supported
        if explicit
        else automatic & AUTO_VARGAS
    )

    return {
        "domains": domains,
        "divisions": sorted(selected - {1}),
        "explicit": sorted(explicit),
        "unsupported": sorted(unsupported),
    }


def build_selected_vargas(context, question):

    if not isinstance(context, dict):
        return None

    if context.get("chart_status") != "calculated":
        return None

    selection = select_vargas(question)

    divisions = selection["divisions"]

    if not divisions and not selection["unsupported"]:
        return None

    chart = context.get("birth_chart")

    if not isinstance(chart, dict):
        return None

    if not chart.get("ascendant"):
        return None

    if not chart.get("planets"):
        return None

    # Phase 7B.3: longitude availability guard.
    from math import isfinite

    def has_valid_longitude(position):

        if not isinstance(position, dict):
            return False

        value = position.get(
            "longitude_exact",
            position.get("longitude"),
        )

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and isfinite(value)
        )

    positions = [
        chart["ascendant"],
        *chart["planets"].values(),
    ]

    missing_longitudes = (
        bool(divisions)
        and not all(
            has_valid_longitude(position)
            for position in positions
        )
    )

    if missing_longitudes:

        return {
            "selection": selection,
            "charts": {},
            "notes": [
                "Divisional calculations unavailable: "
                "required planetary or Ascendant "
                "longitudes are missing or invalid.",
                "Do not invent divisional placements.",
            ],
        }

    charts = (
        build_varga_chart(chart, divisions)
        if divisions else {}
    )

    compact = {}

    for name, varga in charts.items():

        compact[name] = {
            "method": varga["method"],
            "placements": {
                planet: {
                    "sign": position["sign"],
                    "house": position["house"],
                }
                for planet, position
                in varga["placements"].items()
            },
        }

    notes = [
        "D1 is supplied separately as birth_chart.",
        "Divisional houses are whole-sign houses.",
        "Keep natal and divisional placements separate.",
        "Interpretations are traditional and symbolic.",
        "Higher Vargas are sensitive to birth-time accuracy.",
    ]

    if selection["unsupported"]:
        notes.append(
            "Unsupported requested divisions: "
            + ", ".join(
                "D" + str(d)
                for d in selection["unsupported"]
            )
            + ". Do not invent their placements."
        )

    if 60 in divisions:
        notes.append(
            "D60 uses the existing school-dependent mapping. "
            "Its convention is not independently verified. "
            "Do not present past-life claims as factual."
        )

    return {
        "selection": selection,
        "charts": compact,
        "notes": notes,
    }



# Phase 7B.2: deterministic Varga routing.

def route_varga_facts(question, context):

    text = question.casefold().strip()
    selection = select_vargas(question)

    if not selection["explicit"]:
        return None

    if re.search(
        r"\b(?:analyse|analyze|analysis|interpret|"
        r"interpretation|explain|predict|prediction|"
        r"career|marriage|education|finance|health|"
        r"spirituality|effect|impact|kaisa|kaisi|"
        r"kaise|phal|prabhav|meaning|prospects)\b",
        text,
    ):
        return None

    # Only intercept direct whole-chart requests.
    remainder = re.sub(
        r"\bd[\s-]*\d{1,3}\b", "", text
    )

    remainder = re.sub(
        r"\b(?:show|display|give|list|my|me|"
        r"chart|charts|kundali|kundli|varga|vargas|"
        r"divisional|placements|planetary|"
        r"and|or|aur|mera|meri|mere|"
        r"batao|btao|dikhao|do|please|ka|ki|ke)\b",
        "",
        remainder,
    )

    if re.sub(r"[\s,./&+?!:;-]", "", remainder):
        return None

    if not isinstance(context, dict):
        return "Calculated birth chart unavailable."

    if context.get("chart_status") != "calculated":
        return (
            "Exact birth details are required "
            "to calculate divisional charts."
        )

    chart = context.get("birth_chart", {})

    if not chart.get("ascendant") or not chart.get("planets"):
        return "Calculated birth chart unavailable."

    divisions = sorted(
        set(selection["explicit"]) & SUPPORTED_VARGAS
    )

    charts = (
        build_varga_chart(chart, divisions)
        if divisions else {}
    )

    lines = ["## Calculated divisional charts"]

    for name, varga in charts.items():

        lines.extend([
            "",
            "### " + name,
            "Method: " + varga["method"],
            "",
            "| Planet | Sign | House |",
            "|---|---|---:|",
        ])

        placements = varga["placements"]

        order = ["Ascendant"] + [
            planet for planet in placements
            if planet != "Ascendant"
        ]

        for planet in order:

            position = placements[planet]

            lines.append(
                f"| {planet} | {position['sign']} "
                f"| {position['house']} |"
            )

        if name == "D60":
            lines.extend([
                "",
                "Note: D60 uses a school-dependent mapping "
                "that is not independently verified.",
            ])

    if selection["unsupported"]:

        lines.extend([
            "",
            "Unsupported divisions: " + ", ".join(
                "D" + str(d)
                for d in selection["unsupported"]
            ),
            "Classically validated mappings are unavailable "
            "for these requested divisions.",
        ])

    lines.extend([
        "",
        "House method: whole-sign houses.",
        "Higher Vargas are sensitive to birth-time accuracy.",
        "Calculated placements only; not a prediction.",
    ])

    return "\n".join(lines)
