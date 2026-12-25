
from unittest.mock import patch

import pytest

from app import ollama_client


CONTEXT = {
    "chart_status": "calculated",
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
        },
        "planets": {
            "Saturn": {
                "sign": "Cancer",
                "whole_sign_house": 10,
                "retrograde": False,
            }
        },
    },
    "current_mahadasha": {
        "lord": "Saturn"
    },
    "current_antardasha": {
        "antardasha_lord": "Venus"
    },
}


def rejected():
    return ollama_client.InterpretationValidationError([
        "Saturn motion contradiction"
    ])


def test_first_attempt_success():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        return_value="Saturn is not retrograde.",
    ) as engine:
        result = ollama_client.generate_response(
            "Analyse my career.",
            chart_context=CONTEXT,
        )

    assert result == "Saturn is not retrograde."
    assert engine.call_count == 1


def test_corrective_attempt_success():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[
            rejected(),
            "Saturn is not retrograde.",
        ],
    ) as engine:
        result = ollama_client.generate_response(
            "Analyse my career.",
            chart_context=CONTEXT,
        )

    assert result == "Saturn is not retrograde."
    assert engine.call_count == 2


def test_double_rejection_returns_verified_facts():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[rejected(), rejected()],
    ) as engine:
        result = ollama_client.generate_response(
            "Analyse my career.",
            chart_context=CONTEXT,
        )

    assert engine.call_count == 2
    assert "Interpretation temporarily unavailable" in result
    assert "Saturn: Cancer, House 10, Direct" in result
    assert "Ascendant: Libra" in result
    assert "Mahadasha: Saturn" in result
    assert "Antardasha: Venus" in result
    assert "Saturn: Scorpio" not in result


def test_corrected_answer_is_revalidated():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[
            rejected(),
            "Saturn is retrograde.",
        ],
    ) as engine:
        result = ollama_client.generate_response(
            "Analyse my career.",
            chart_context=CONTEXT,
        )

    assert engine.call_count == 2
    assert "Interpretation temporarily unavailable" in result
    assert "Saturn is retrograde." not in result


def test_connection_error_is_not_retried():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=RuntimeError("Cannot connect to Ollama"),
    ) as engine:

        with pytest.raises(
            RuntimeError,
            match="Cannot connect to Ollama",
        ):
            ollama_client.generate_response(
                "Analyse my career.",
                chart_context=CONTEXT,
            )

    assert engine.call_count == 1


def test_correction_receives_validation_feedback():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[
            rejected(),
            "Saturn is not retrograde.",
        ],
    ) as engine:
        ollama_client.generate_response(
            "Analyse my career.",
            chart_context=CONTEXT,
        )

    correction = engine.call_args_list[1]
    assert correction.args[0] == "Analyse my career."

    assert correction.args[0] == "Analyse my career."
    assert correction.kwargs["selected_context"] == engine.call_args_list[0].kwargs["selected_context"]
    assert any("Saturn motion contradiction" in e for e in correction.kwargs["correction_errors"])
