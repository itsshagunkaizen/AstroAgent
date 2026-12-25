
from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import patch


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_birth_period_answer_is_deterministic():
    from app.main import format_birth_period_answer

    chart_context = {
        "birth_mahadasha": {
            "lord": "Jupiter",
            "start": "2004-02-16T00:00:00+05:30",
            "end": "2020-02-16T08:38:41.471819+05:30",
            "birth_balance_start": "2007-06-08T16:10:00+05:30",
        },
        "first_antardasha": {
            "antardasha_lord": "Jupiter",
            "start": "2004-02-16T11:31:29.471818+05:30",
            "end": "2006-04-05T15:56:27.071818+05:30",
        },
    }

    answer = format_birth_period_answer(chart_context)

    assert "Jupiter" in answer
    assert "2004-02-16T00:00:00+05:30" in answer
    assert "2007-06-08T16:10:00+05:30" in answer
    assert "2020-02-16T08:38:41.471819+05:30" in answer
    assert "2006-04-05T15:56:27.071818+05:30" in answer


def test_birth_period_question_bypasses_ai():
    from types import SimpleNamespace

    fake_connection = patch("app.main.get_connection")
    fake_chart = patch("app.main.build_profile_chart_context")
    fake_ai = patch("app.main.generate_response_result")

    with fake_connection as mock_get_connection, \
         fake_chart as mock_build_chart, \
         fake_ai as mock_generate:

        connection = mock_get_connection.return_value.__enter__.return_value

        connection.execute.return_value.fetchone.side_effect = [
            {"id": "conversation-1", "profile_id": "profile-1"},
            {
                "id": "profile-1",
                "name": "Test",
                "dob": "2007-06-08",
                "birth_time": "16:10",
                "birth_time_exact": 1,
                "birthplace": "Ambala, Haryana, India",
            },
        ]

        connection.execute.return_value.fetchall.side_effect = [
            [
                {
                    "role": "user",
                    "content": "Birth Mahadasha aur first Antardasha ke lords aur dates batao",
                }
            ],
            [
                {
                    "id": "user-1",
                    "conversation_id": "conversation-1",
                    "role": "user",
                    "content": "Birth Mahadasha aur first Antardasha ke lords aur dates batao",
                    "created_at": "2026-10-15T10:00:00+00:00",
                },
                {
                    "id": "assistant-1",
                    "conversation_id": "conversation-1",
                    "role": "assistant",
                    "content": (
    "जन्म महादशा (Birth Mahadasha)\n"
    "स्वामी: Jupiter\n"
    "शुरुआत: 2007-06-08T16:10:00+05:30\n"
    "समाप्ति: 2020-02-16T08:38:41.471819+05:30\n\n"
    "पहली अंतर्दशा (First Antardasha)\n"
    "महादशा स्वामी: Jupiter\n"
    "अंतर्दशा स्वामी: Jupiter\n"
    "शुरुआत: 2007-06-08T16:10:00+05:30\n"
    "समाप्ति: 2009-02-15T18:21:50.371094+05:30"
),
                    "created_at": "2026-10-15T10:00:01+00:00",
                },
            ],
        ]

        mock_build_chart.return_value = {
            "chart_status": "calculated",
            "birth_mahadasha": {
                "lord": "Jupiter",
                "start": "2004-02-16T00:00:00+05:30",
                "end": "2020-02-16T08:38:41.471819+05:30",
                "birth_balance_start": "2007-06-08T16:10:00+05:30",
            },
            "first_antardasha": {
                "antardasha_lord": "Jupiter",
                "start": "2004-02-16T11:31:29.471818+05:30",
                "end": "2006-04-05T15:56:27.071818+05:30",
            },
        }

        from fastapi.testclient import TestClient
        from app.main import app

        with TestClient(app) as client:
            response = client.post(
                "/api/conversations/conversation-1/messages",
                json={
                    "content": (
                        "Birth Mahadasha aur first Antardasha "
                        "ke lords aur dates batao"
                    )
                },
            )

        assert response.status_code == 201
        assert "Jupiter" in response.json()["assistant_message"]["content"]
        mock_generate.assert_not_called()


def test_current_dasha_question_matches_informal_hinglish():
    from app.main import is_current_period_question

    assert is_current_period_question("namaste, meri current dasha or dasha lord btao")
    assert is_current_period_question("abhi meri mahadasha antardasha kya hai?")
    assert is_current_period_question("वर्तमान दशा बताओ")
    assert not is_current_period_question("meri birth ke waqt antardasha kya thi?")


def test_birth_time_antardasha_answer_is_deterministic():
    from app.main import (
        format_birth_active_antardasha_answer,
        is_birth_active_antardasha_question,
    )

    question = "Meri birth ke waqt kaunsi Antardasha active thi?"
    assert is_birth_active_antardasha_question(question)
    answer = format_birth_active_antardasha_answer({
        "birth_antardasha": {
            "mahadasha_lord": "Jupiter",
            "antardasha_lord": "Saturn",
            "start": "2006-04-05T15:56:27+05:30",
            "end": "2008-10-16T22:41:05+05:30",
        }
    })
    assert "Mahadasha Lord: Jupiter" in answer
    assert "Antardasha Lord: Saturn" in answer
    assert "2006-04-05T15:56:27+05:30" in answer
from unittest.mock import patch
def test_chat_message_passes_calculated_transits_to_ai():
    from fastapi.testclient import TestClient
    from app.main import app
    fake_transits = {
        "calculation_time": "2026-10-17T06:00:00+00:00",
        "planets": [
            {
                "planet": "Venus",
                "sign": "Libra",
                "house": 1,
                "retrograde": True,
            }
        ],
    }
    with patch("app.main.get_connection") as mock_db, \
         patch("app.main.build_profile_chart_context") as mock_chart, \
         patch("app.astrology.transits.calculate_transits",
               return_value=fake_transits), \
         patch("app.main.generate_response_result",
               return_value={
                    "answer": "Transit test response",
                    "status": "success",
                    "mode": "groq",
                    "attempts": 1,
                    "validation_status": "passed",
                }) as mock_ai:
        connection = (
            mock_db.return_value.__enter__.return_value
        )
        connection.execute.return_value.fetchone.side_effect = [
            {"id": "conversation-transit", "profile_id": "profile-transit"},
            {
                "id": "profile-transit",
                "name": "Transit Test",
                "dob": "2007-06-08",
                "birth_time": "16:10",
                "birth_time_exact": 1,
                "birthplace": "Ambala, Haryana, India",
            },
        ]
        connection.execute.return_value.fetchall.side_effect = [
            [
                {
                    "id": "user-transit",
                    "conversation_id": "conversation-transit",
                    "role": "user",
                    "content": "Explain my current transits",
                    "created_at": "2026-10-17T06:00:00+00:00",
                }
            ],
            [
                {
                    "id": "user-transit",
                    "conversation_id": "conversation-transit",
                    "role": "user",
                    "content": "Explain my current transits",
                    "created_at": "2026-10-17T06:00:00+00:00",
                },
                {
                    "id": "assistant-transit",
                    "conversation_id": "conversation-transit",
                    "role": "assistant",
                    "content": "Transit test response",
                    "created_at": "2026-10-17T06:00:01+00:00",
                },
            ],
        ]
        mock_chart.return_value = {
            "chart_status": "calculated",
            "birth_chart": {
                "ascendant": {"longitude_exact": 190.0}
            },
        }
        with TestClient(app) as client:
            response = client.post(
                "/api/conversations/conversation-transit/messages",
                json={"content": "Explain my current transits"},
            )
        assert response.status_code == 201
        passed_context = mock_ai.call_args.kwargs["chart_context"]
        assert passed_context["current_transits"] == fake_transits
