from datetime import datetime

from app.main import build_profile_chart_context
from app.astrology.locations import get_coordinates, get_timezone_name


def test_known_indian_birthplace_timezone():
    lat, lon = get_coordinates("Ambala, Haryana, India")
    assert get_timezone_name("Ambala, Haryana, India", lat, lon) == "Asia/Kolkata"


def test_birth_mahadasha_first_and_active_antardasha_are_distinct():
    profile = {
        "name": "AstroAgent Test",
        "dob": "2007-06-08",
        "birth_time": "16:08",
        "birth_time_exact": True,
        "birthplace": "Ambala, Haryana, India",
    }
    context = build_profile_chart_context(profile)

    assert context["chart_status"] == "calculated"
    assert context["birth_details"]["timezone"] == "Asia/Kolkata"
    assert context["birth_mahadasha"]["lord"] == "Jupiter"
    assert context["birth_mahadasha"]["duration_years"] == 16
    assert context["birth_mahadasha"]["start"] == context["birth_mahadasha"]["original_start"]
    assert context["birth_mahadasha"]["birth_balance_start"] == "2007-06-08T16:08:00+05:30"
    assert context["first_antardasha"]["antardasha_lord"] == "Jupiter"
    assert context["first_antardasha"]["start"] < context["birth_mahadasha"]["birth_balance_start"]
    assert context["birth_antardasha"]["antardasha_lord"] == "Saturn"

    birth = datetime.fromisoformat(context["birth_mahadasha"]["birth_balance_start"])
    start = datetime.fromisoformat(context["birth_antardasha"]["start"])
    end = datetime.fromisoformat(context["birth_antardasha"]["end"])
    assert start <= birth < end


def test_profile_without_exact_time_is_not_given_timed_chart():
    context = build_profile_chart_context({
        "name": "Unknown time",
        "dob": "2000-01-01",
        "birth_time": None,
        "birth_time_exact": False,
        "birthplace": "Ambala, Haryana, India",
    })
    assert context["chart_status"] == "incomplete_birth_time"
    assert "birth_chart" not in context


def test_timezone_lookup_uses_online_fallback_without_timezonefinder(monkeypatch):
    from app.astrology import locations

    monkeypatch.setattr(
        locations,
        "_timezone_from_online_service",
        lambda latitude, longitude: "Europe/Paris",
    )
    # A non-listed city reaches the fallback; this test makes no network call.
    assert locations.get_timezone_name("Paris, France", 48.8566, 2.3522) == "Europe/Paris"


def test_profile_chart_endpoint_returns_saved_profile_chart(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    import app.main as main_module

    monkeypatch.setattr(main_module, "DATABASE_PATH", tmp_path / "astroagent-test.db")
    with TestClient(app) as client:
        profile_response = client.post(
            "/api/profiles",
            json={
                "name": "Chart API Test",
                "dob": "2007-06-08",
                "birth_time": "16:08",
                "birth_time_exact": True,
                "birthplace": "Ambala, Haryana, India",
            },
        )
        assert profile_response.status_code == 201
        profile_id = profile_response.json()["id"]

        chart_response = client.get(f"/api/profiles/{profile_id}/chart")

    assert chart_response.status_code == 200
    payload = chart_response.json()
    assert payload["chart_status"] == "calculated"
    assert payload["birth_details"]["time"] == "16:08"
    assert payload["birth_chart"]["calculation_settings"]["ayanamsha"] == "Lahiri"
    assert payload["birth_chart"]["planets"]["Moon"]["nakshatra"]


def test_chart_facts_are_deterministic_and_include_actual_moon_longitude():
    from app.main import build_profile_chart_context, format_chart_facts_answer, is_chart_facts_question

    profile = {
        "name": "AstroAgent Test",
        "dob": "2007-06-08",
        "birth_time": "16:08",
        "birth_time_exact": True,
        "birthplace": "Ambala, Haryana, India",
    }
    context = build_profile_chart_context(profile)
    answer = format_chart_facts_answer(context)

    assert is_chart_facts_question("Show my Moon sidereal longitude, Janma Nakshatra and Pada")
    assert "Moon sidereal longitude:" in answer
    assert context["birth_chart"]["planets"]["Moon"]["nakshatra"] in answer
    assert "Birth date: 2007-06-08" in answer
    assert "Birth time: 16:08" in answer
