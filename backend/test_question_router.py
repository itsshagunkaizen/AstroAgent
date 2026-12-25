
from app.question_router import route_chart_facts

CONTEXT = {
    "chart_status": "calculated",
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
            "longitude_exact": 193.247499,
        },
        "planets": {
            "Sun": {
                "sign": "Taurus",
                "nakshatra": "Rohini",
                "pada": 4,
            },
            "Moon": {
                "sign": "Aquarius",
                "nakshatra": "Purva Bhadrapada",
                "pada": 1,
            },
        },
    },
}


def test_exact_placements():
    result = route_chart_facts(
        "State my Ascendant, Sun and Moon signs and Padas",
        CONTEXT,
    )
    assert result is not None
    assert "Libra" in result
    assert "Taurus" in result
    assert "Aquarius" in result


def test_interpretation_not_intercepted():
    assert route_chart_facts(
        "Tell me the effect of my Moon sign on career",
        CONTEXT,
    ) is None


def test_exact_degree():
    result = route_chart_facts(
        "Show my Ascendant degree",
        CONTEXT,
    )
    assert "13.247499" in result


def test_degree_exclusion():
    result = route_chart_facts(
        "State my Ascendant sign. Do not include degrees.",
        CONTEXT,
    )
    assert "longitude:" not in result


def test_no_context():
    assert route_chart_facts(
        "Show my Moon sign", None
    ) is None


def test_transit_not_intercepted():
    assert route_chart_facts(
        "Show my current Moon transit position",
        CONTEXT,
    ) is None
