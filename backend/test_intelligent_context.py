from app.context_manager import extract_requested_dates
from app.main import (
    is_current_period_question,
    is_birth_period_question,
    is_chart_facts_question,
    is_interpretive_question,
)


def test_exact_date_retrieval():
    assert extract_requested_dates(
        "Dasha on 2028-05-17"
    ) == ["2028-05-17"]


def test_year_retrieval():
    assert extract_requested_dates(
        "Career in 2028"
    ) == [
        "2028-01-01",
        "2028-07-01",
        "2028-12-31",
    ]


def test_exact_date_not_duplicated():
    assert extract_requested_dates(
        "2028-05-17 and 2028-05-17"
    ) == ["2028-05-17"]


def test_current_dasha_factual():
    assert is_current_period_question(
        "Abhi meri current dasha kya hai?"
    )


def test_current_dasha_career_not_intercepted():
    assert not is_current_period_question(
        "Current dasha ka career par kya effect hoga?"
    )


def test_birth_dasha_interpretation():
    assert not is_birth_period_question(
        "Birth Mahadasha ka career par effect batao"
    )


def test_moon_sign_interpretation():
    assert not is_chart_facts_question(
        "Tell me my Moon sign effect on relationships"
    )


def test_hinglish_interpretation():
    assert is_interpretive_question(
        "Shani ki dasha kesi rahegi?"
    )


def test_no_date_in_general_question():
    assert extract_requested_dates(
        "Tell me about my spirituality"
    ) == []
