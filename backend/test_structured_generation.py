
from unittest.mock import patch
from urllib.error import URLError, HTTPError

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import ollama_client


@pytest.mark.parametrize(
    "status,attempts,mode,validation",
    [
        ("success", 1, "groq", "passed"),
        ("corrected", 2, "groq", "passed"),
        ("fallback", 2, "deterministic-python", "rejected"),
    ],
)
def test_structured_reading_api(status, attempts, mode, validation):
    result = {
        "answer": "Test response",
        "status": status,
        "attempts": attempts,
        "mode": mode,
        "validation_status": validation,
    }

    with patch(
        "app.main.generate_response_result",
        return_value=result,
    ):
        response = TestClient(app).post(
            "/api/readings/interpret",
            json={"question": "Analyse career"},
        )

    assert response.status_code == 200

    for key, value in result.items():
        assert response.json()[key] == value


@pytest.mark.parametrize(
    "error,status",
    [
        (URLError("Connection refused"), 503),
        (TimeoutError("Timed out"), 504),
        (URLError(TimeoutError("Timed out")), 504),
        (HTTPError("http://localhost", 400, "Bad request", {}, None), 502),
        (RuntimeError("Internal error"), 500),
    ],
)
def test_reading_api_error_classification(error, status):
    with patch(
        "app.main.generate_response_result",
        side_effect=error,
    ):
        response = TestClient(app).post(
            "/api/readings/interpret",
            json={"question": "Analyse career"},
        )

    assert response.status_code == status


def test_engine_first_attempt_metadata():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        return_value="Valid answer",
    ):
        result = ollama_client.generate_response_result("Analyse my career")

    assert result["status"] == "success"
    assert result["attempts"] == 1


def test_engine_corrected_metadata():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[
            ollama_client.InterpretationValidationError(["Wrong fact"]),
            "Corrected answer",
        ],
    ):
        result = ollama_client.generate_response_result("Analyse my career")

    assert result["status"] == "corrected"
    assert result["attempts"] == 2


def test_engine_fallback_metadata():
    with patch.object(
        ollama_client,
        "_generate_response_once",
        side_effect=[
            ollama_client.InterpretationValidationError(["Wrong fact"]),
            ollama_client.InterpretationValidationError(["Wrong fact"]),
        ],
    ) as engine:
        result = ollama_client.generate_response_result("Analyse my career")

    assert result["status"] == "fallback"
    assert result["attempts"] == 2
    assert result["validation_status"] == "rejected"
    assert engine.call_count == 2
