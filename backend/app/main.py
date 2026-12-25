from contextlib import asynccontextmanager
from app.question_router import route_chart_facts
from app.astrology.locations import get_coordinates, get_timezone_name
from datetime import date, datetime, time as datetime_time, timezone
from zoneinfo import ZoneInfo
from app.ollama_client import generate_response, generate_vision_response
from app.ollama_client import generate_response_result, scope_result, GroqGenerationError
from urllib.error import URLError, HTTPError

# Phase 6G API integration

def generation_error(error):
    if isinstance(error, GroqGenerationError):
        return HTTPException(status_code=error.status_code, detail=error.detail)
    cause = error
    while cause is not None:
        if isinstance(cause, TimeoutError):
            return HTTPException(
                status_code=504,
                detail="AI generation timed out.",
            )
        if isinstance(cause, HTTPError):
            return HTTPException(
                status_code=502,
                detail="AI provider rejected the generation request.",
            )
        if isinstance(cause, URLError):
            if isinstance(cause.reason, TimeoutError):
                return HTTPException(
                    status_code=504,
                    detail="AI generation timed out.",
                )
            return HTTPException(
                status_code=503,
                detail="AI provider is unavailable.",
            )
        cause = cause.__cause__

    return HTTPException(
        status_code=500,
        detail="Internal interpretation error. Check backend logs.",
    )


def deterministic_metadata():
    return {
        "status": "deterministic",
        "mode": "deterministic-python",
        "attempts": 0,
        "validation_status": "not_applicable",
    }

from pathlib import Path
from app.astrology.chart import calculate_birth_chart
from app.astrology.antardasha import calculate_antardashas, calculate_pratyantardashas
import sqlite3
import uuid 
import logging

logger = logging.getLogger(__name__)

from fastapi import FastAPI, HTTPException  # pyright: ignore[reportMissingImports]
from fastapi.middleware.cors import CORSMiddleware  # pyright: ignore[reportMissingImports]
from pydantic import BaseModel, Field  # pyright: ignore[reportMissingImports]

from app.astrology.dasha import calculate_vimshottari_dasha

def find_active_period(periods: list[dict], at_time: str) -> dict | None:
    target = datetime.fromisoformat(at_time)

    for period in periods:
        start = datetime.fromisoformat(period["start"])
        end = datetime.fromisoformat(period["end"])

        if start <= target < end:
            return period

    return None

def format_birth_period_answer(chart_context: dict) -> str:
    birth = chart_context["birth_mahadasha"]
    first_antardasha = chart_context["first_antardasha"]
    return (
        "Mahadasha active at birth\n"
        f"Lord: {birth['lord']}\n"
        f"Full Mahadasha start: {birth['start']}\n"
        f"Mahadasha end: {birth['end']}\n"
        f"Balance remaining at birth: {birth['birth_balance_start']} to {birth['end']}\n\n"
        "First Antardasha in that Mahadasha\n"
        f"Mahadasha Lord: {birth['lord']}\n"
        f"Antardasha Lord: {first_antardasha['antardasha_lord']}\n"
        f"Start: {first_antardasha['start']}\n"
        f"End: {first_antardasha['end']}"
    )



def is_interpretive_question(content: str) -> bool:
    import re

    text = content.casefold()

    terms = (
        "effect", "effects", "impact", "meaning",
        "career", "marriage", "health", "education",
        "relationship", "relationships", "spirituality",
        "spiritual", "prediction", "predictions",
        "analysis", "analyse", "analyze", "interpret",
        "explain", "success", "finance", "financial",
        "business", "job", "property", "remedy",
        "remedies", "prabhav", "asar", "phal",
        "upay", "kaisa", "kaisi", "kaise",
        "kesa", "kesi", "kese",
        "\u092a\u094d\u0930\u092d\u093e\u0935",
        "\u0905\u0938\u0930",
        "\u092b\u0932",
        "\u0915\u0948\u0938\u0940",
        "\u0915\u0948\u0938\u093e",
    )

    return any(
        re.search(
            rf"(?<!\w){re.escape(term)}(?!\w)",
            text,
        )
        for term in terms
    )


def is_current_period_question(content: str) -> bool:
    if is_interpretive_question(content):
        return False

    text = content.casefold()
    asks_current = any(phrase in text for phrase in (
        "current", "currently", "right now", "present", "abhi", "filhaal",
        "vartamaan", "\u0935\u0930\u094d\u0924\u092e\u093e\u0928",
        "\u0905\u092d\u0940", "\u0907\u0938 \u0938\u092e\u092f",
        "iss waqt", "is waqt", "aajkal",
    ))
    asks_dasha = any(phrase in text for phrase in (
        "dasha", "dashaa", "mahadasha", "mahadasa", "antardasha",
        "antardasa", "\u0926\u0936\u093e",
        "\u092e\u0939\u093e\u0926\u0936\u093e",
        "\u0905\u0902\u0924\u0930\u094d\u0926\u0936\u093e",
    ))
    return asks_current and asks_dasha

def format_current_period_answer(chart_context: dict) -> str:
    mahadasha = chart_context.get("current_mahadasha")
    antardasha = chart_context.get("current_antardasha")
    if not mahadasha:
        return "Current Mahadasha calculated timeline mein available nahi hai."
    lines = [
        "Current Mahadasha",
        f"Lord: {mahadasha['lord']}",
        f"Start: {mahadasha['start']}",
        f"End: {mahadasha['end']}",
    ]
    if antardasha:
        lines.extend([
            "", "Current Antardasha",
            f"Mahadasha Lord: {mahadasha['lord']}",
            f"Antardasha Lord: {antardasha['antardasha_lord']}",
            f"Start: {antardasha['start']}",
            f"End: {antardasha['end']}",
        ])
    else:
        lines.extend(["", "Current Antardasha calculated timeline mein available nahi hai."])
    pratyantardasha = chart_context.get("current_pratyantardasha")
    if pratyantardasha:
        lines.extend([
            "",
            "Current Pratyantardasha",
            f"Lord: {pratyantardasha['pratyantardasha_lord']}",
            f"Start: {pratyantardasha['start']}",
            f"End: {pratyantardasha['end']}",
        ])
    return "\\n".join(lines)


def is_birth_active_antardasha_question(content: str) -> bool:
    if is_interpretive_question(content):
        return False

    text = content.casefold()
    asks_birth_time = any(phrase in text for phrase in (
        "birth ke waqt", "birth ke time", "at birth", "active at birth",
        "birth-time", "birth time antardasha", "janam ke samay",
        "janm ke samay", "à¤œà¤¨à¥à¤® à¤•à¥‡ à¤¸à¤®à¤¯", "à¤œà¤¨à¥à¤® à¤•à¥‡ à¤µà¤•à¥à¤¤", "à¤œà¤¨à¥à¤® à¤•à¥‡ à¤¸à¤®à¤¯",
    ))
    asks_antardasha = any(phrase in text for phrase in (
        "antardasha", "antardasa", "à¤…à¤‚à¤¤à¤°à¥à¤¦à¤¶à¤¾", "à¤…à¤‚à¤¤à¤°à¤¦à¤¶à¤¾", "à¤…à¤‚à¤¤à¤°à¥à¤¦à¤¶à¤¾",
    ))
    return asks_birth_time and asks_antardasha


def format_birth_active_antardasha_answer(chart_context: dict) -> str:
    period = chart_context.get("birth_antardasha")
    if not period:
        return "Birth time par active Antardasha calculated data mein available nahi hai."
    return (
        "Antardasha active at birth\n"
        f"Mahadasha Lord: {period['mahadasha_lord']}\n"
        f"Antardasha Lord: {period['antardasha_lord']}\n"
        f"Start: {period['start']}\n"
        f"End: {period['end']}"
    )


def is_chart_facts_question(content: str) -> bool:
    if is_interpretive_question(content):
        return False

    text = content.casefold()
    asks_chart_fact = any(phrase in text for phrase in (
        "sidereal longitude", "moon longitude", "moon's longitude", "moon longitude",
        "janma nakshatra", "birth nakshatra", "nakshatra pada", "nakshatra lord",
        "ayanamsha", "ayanamsa", "planetary positions", "planetary placements",
        "birth details", "saved profile details", "moon sign",
    ))
    asks_for_calculation = any(phrase in text for phrase in (
        "calculate", "show", "what is", "what's", "report", "tell me", "batao",
        "btao", "longitude", "nakshatra", "pada", "details", "position",
    ))
    return asks_chart_fact and asks_for_calculation


def format_chart_facts_answer(chart_context: dict) -> str:
    if chart_context.get("chart_status") != "calculated":
        return (
            "Chart facts are unavailable because the birth time is missing or not exact. "
            "A date and birthplace alone are not enough to verify time-dependent placements."
        )

    birth = chart_context["birth_details"]
    chart = chart_context["birth_chart"]
    moon = chart["planets"]["Moon"]
    dasha = chart_context["vimshottari_mahadasha"]
    birth_mahadasha = chart_context["birth_mahadasha"]
    balance_start = birth_mahadasha["birth_balance_start"]
    balance_end = birth_mahadasha["end"]

    return "\n".join([
        "Verified calculated birth-chart facts",
        f"Name: {chart_context.get('person_name', 'Unavailable')}",
        f"Birth date: {birth['date']}",
        f"Birth time: {birth['time']}",
        f"Birthplace: {birth['birthplace']}",
        f"Timezone: {birth['timezone']}",
        f"Sidereal zodiac: {chart['calculation_settings']['zodiac']}",
        f"Ayanamsha: {chart['calculation_settings']['ayanamsha']}",
        f"Ayanamsha value: {chart['calculation_settings']['ayanamsha_degrees']:.8f}Â°",
        f"Moon sidereal longitude: {moon.get('longitude_exact', moon['longitude']):.8f}Â°",
        f"Moon sign: {moon['sign']}",
        f"Janma Nakshatra: {dasha['birth_nakshatra']}",
        f"Nakshatra Pada: {moon['pada']}",
        f"Nakshatra / birth Mahadasha lord: {dasha['nakshatra_lord']}",
        f"Full birth Mahadasha: {birth_mahadasha['lord']}",
        f"Full Mahadasha start: {birth_mahadasha['start']}",
        f"Mahadasha end: {birth_mahadasha['end']}",
        f"Balance remaining at birth: {balance_start} to {balance_end}",
        f"Dasha year convention: {dasha['year_length_days']} days per year",
    ])


def is_birth_period_question(content: str) -> bool:
    if is_interpretive_question(content):
        return False

    text = content.casefold()
    asks_about_period = any(phrase in text for phrase in (
        "birth mahadasha", "janm mahadasha", "à¤œà¤¨à¥à¤® à¤®à¤¹à¤¾à¤¦à¤¶à¤¾",
        "birth antardasha", "first antardasha", "à¤ªà¤¹à¤²à¥€ à¤…à¤‚à¤¤à¤°à¥à¤¦à¤¶à¤¾",
        "à¤ªà¤¹à¤²à¥€ à¤…à¤‚à¤¤à¤°à¤¦à¤¶à¤¾", "birth ke waqt dasha", "birth-time dasha",
    ))
    asks_for_facts = any(phrase in text for phrase in (
        "lord", "à¤¸à¥à¤µà¤¾à¤®à¥€", "start", "end", "date", "à¤¤à¤¾à¤°à¥€à¤–", "kab shuru",
        "kab khatam", "à¤•à¤¬ à¤¶à¥à¤°à¥‚", "à¤•à¤¬ à¤¸à¤®à¤¾à¤ªà¥à¤¤", "batao", "à¤¬à¤¤à¤¾à¤“",
    ))
    return asks_about_period and asks_for_facts


def build_profile_chart_context(profile):
    # A chart that depends on birth time must not silently use an approximate time.
    if not profile["birth_time_exact"] or not profile["birth_time"]:
        return {
            "chart_status": "incomplete_birth_time",
            "birth_date": profile["dob"],
            "birthplace": profile["birthplace"],
            "note": (
                "Birth time is unknown or not exact. Do not claim a verified "
                "Ascendant, houses, or time-dependent chart placements."
            ),
        }

    try:
        birth_date = date.fromisoformat(profile["dob"])
        birth_clock = datetime_time.fromisoformat(profile["birth_time"])
    except (TypeError, ValueError) as error:
        raise ValueError("Birth date/time must use YYYY-MM-DD and HH:MM format.") from error

    latitude, longitude = get_coordinates(profile["birthplace"])
    timezone_name = get_timezone_name(profile["birthplace"], latitude, longitude)
    try:
        birth_zone = ZoneInfo(timezone_name)
    except Exception as error:
        raise ValueError(f"Unsupported IANA timezone for birthplace: {timezone_name}") from error

    birth_local = datetime.combine(birth_date, birth_clock, tzinfo=birth_zone)
    local_birth_datetime = birth_local.isoformat(timespec="seconds")

    chart = calculate_birth_chart(
        local_birth_datetime=local_birth_datetime,
        latitude=latitude,
        longitude=longitude,
    )
    dasha = calculate_vimshottari_dasha(
        local_birth_datetime=local_birth_datetime,
        moon_longitude=chart["planets"]["Moon"].get(
            "longitude_exact", chart["planets"]["Moon"]["longitude"]
        ),
    )

    # For the birth Mahadasha, Antardashas must be measured from the original
    # Mahadasha start, not from the birth date or the remaining balance start.
    for period in dasha["periods"]:
        if period.get("is_birth_balance", False):
            antardasha_start = period["original_start"]
            antardasha_duration = period["full_duration_years"]
        else:
            antardasha_start = period["start"]
            antardasha_duration = period.get("full_duration_years", period["duration_years"])
        period["antardashas"] = calculate_antardashas(
            mahadasha_lord=period["lord"],
            mahadasha_start=antardasha_start,
            mahadasha_duration_years=antardasha_duration,
        )
        for antardasha in period["antardashas"]:
            antardasha["pratyantardashas"] = calculate_pratyantardashas(
                mahadasha_lord=period["lord"],
                antardasha_lord=antardasha["antardasha_lord"],
                antardasha_start=antardasha["start"],
                antardasha_duration_years=antardasha["duration_years"],
            )

    birth_balance_period = dasha["periods"][0]
    birth_mahadasha = dict(birth_balance_period)
    birth_mahadasha["start"] = birth_balance_period["original_start"]
    birth_mahadasha["duration_years"] = birth_balance_period["full_duration_years"]
    birth_mahadasha["birth_balance_start"] = local_birth_datetime
    birth_mahadasha["first_antardasha"] = birth_balance_period["antardashas"][0]
    dasha["birth_mahadasha"] = birth_mahadasha

    current_datetime = datetime.now(timezone.utc).isoformat()
    birth_antardasha = find_active_period(
        birth_balance_period["antardashas"], local_birth_datetime
    )
    current_mahadasha = find_active_period(dasha["periods"], current_datetime)
    current_antardasha = (
        find_active_period(current_mahadasha["antardashas"], current_datetime)
        if current_mahadasha else None
    )

    current_pratyantardasha = (
        find_active_period(
            current_antardasha["pratyantardashas"],
            current_datetime,
        )
        if current_antardasha else None
    )

    birth_pratyantardasha = (
        find_active_period(
            birth_antardasha["pratyantardashas"],
            local_birth_datetime,
        )
        if birth_antardasha else None
    )

    return {
        "chart_status": "calculated",
        "person_name": profile["name"],
        "birth_details": {
            "date": profile["dob"],
            "time": profile["birth_time"],
            "birthplace": profile["birthplace"],
            "timezone": timezone_name,
            "latitude": latitude,
            "longitude": longitude,
        },
        "birth_chart": chart,
        "vimshottari_mahadasha": dasha,
        "birth_mahadasha": birth_mahadasha,
        "first_antardasha": birth_balance_period["antardashas"][0],
        "birth_antardasha": birth_antardasha,
        "current_mahadasha": current_mahadasha,
        "current_antardasha": current_antardasha,
        "current_pratyantardasha": current_pratyantardasha,
        "birth_pratyantardasha": birth_pratyantardasha,
        "calculation_datetime": current_datetime,
    }



# Store the database inside the backend folder.
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "astroagent.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                dob TEXT NOT NULL,
                birth_time TEXT,
                birth_time_exact INTEGER NOT NULL,
                birthplace TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()


def initialize_chat_tables():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'New conversation',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (profile_id) REFERENCES profiles(id)
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_conversations_profile
            ON conversations(profile_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id)
            """
        )

        connection.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_chat_tables()
    yield


app = FastAPI(
    title="AstroAgent API",
    description="Local-first astrology assistant backend.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    dob: str
    birth_time: str | None = None
    birth_time_exact: bool = True
    birthplace: str = Field(min_length=1, max_length=200)


class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


def serialize_profile(row):
    profile = dict(row)
    profile["birth_time_exact"] = bool(profile["birth_time_exact"])
    return profile


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "application": "AstroAgent",
        "database": "SQLite",
        "ai_model": "groq:openai/gpt-oss-120b (cloud; connectivity checked on request)",
    }


@app.get("/api/profiles")
def list_profiles():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM profiles ORDER BY created_at DESC"
        ).fetchall()

    return [serialize_profile(row) for row in rows]


@app.post("/api/profiles", status_code=201)
def create_profile(profile: ProfileCreate):
    name = profile.name.strip()
    birthplace = profile.birthplace.strip()

    if not name or not birthplace:
        raise HTTPException(
            status_code=422,
            detail="Name and birthplace cannot be empty.",
        )

    # Basic input validation. Full timezone and birth-location
    # validation will be implemented with the astrology engine.
    try:
        datetime.strptime(profile.dob, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Date of birth must use YYYY-MM-DD format.",
        )

    if profile.birth_time_exact:
        try:
            datetime.strptime(profile.birth_time or "", "%H:%M")
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail="Provide a valid birth time or mark it as not exact.",
            )
        birth_time = profile.birth_time
    else:
        # Never treat an uncertain time as an exact birth time.
        birth_time = None

    profile_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO profiles (
                id, name, dob, birth_time,
                birth_time_exact, birthplace, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                profile_id,
                name,
                profile.dob,
                birth_time,
                int(profile.birth_time_exact),
                birthplace,
                created_at,
            ),
        )
        connection.commit()

        row = connection.execute(
            "SELECT * FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()

    return serialize_profile(row)


@app.get("/api/profiles/{profile_id}")
def get_profile(profile_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    return serialize_profile(row)


@app.get("/api/profiles/{profile_id}/conversations")
def list_conversations(profile_id: str):
    with get_connection() as connection:
        profile = connection.execute(
            "SELECT id FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()

        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found.")

        rows = connection.execute(
            """
            SELECT * FROM conversations
            WHERE profile_id = ?
            ORDER BY updated_at DESC
            """,
            (profile_id,),
        ).fetchall()

    return [dict(row) for row in rows]


@app.post("/api/profiles/{profile_id}/conversations", status_code=201)
def create_conversation(
    profile_id: str,
    conversation: ConversationCreate,
):
    title = conversation.title.strip()

    if not title:
        raise HTTPException(
            status_code=422,
            detail="Conversation title cannot be empty.",
        )

    with get_connection() as connection:
        profile = connection.execute(
            "SELECT id FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()

        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found.")

        conversation_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        connection.execute(
            """
            INSERT INTO conversations
                (id, profile_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (conversation_id, profile_id, title, now, now),
        )
        connection.commit()

        row = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()

    return dict(row)


@app.get("/api/conversations/{conversation_id}/messages")
def list_messages(conversation_id: str):
    with get_connection() as connection:
        conversation = connection.execute(
            "SELECT id,profile_id FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        rows = connection.execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (conversation_id,),
        ).fetchall()

    return [dict(row) for row in rows]


@app.post("/api/conversations/{conversation_id}/messages", status_code=201)
def create_message(
    conversation_id: str,
    message: MessageCreate,
):
    content = message.content.strip()

    if not content:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty.",
        )

    with get_connection() as connection:
        conversation = connection.execute(
            "SELECT id, profile_id FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        now = datetime.now(timezone.utc).isoformat()
        user_message_id = str(uuid.uuid4())

        connection.execute(
            """
            INSERT INTO messages
                (id, conversation_id, role, content, created_at)
            VALUES (?, ?, 'user', ?, ?)
            """,
            (user_message_id, conversation_id, content, now),
        )
        connection.commit()

        # Keep the most recent conversation context for the AI.
        history_rows = connection.execute(
            """
            SELECT role, content FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at DESC, rowid DESC
            LIMIT 12
            """,
            (conversation_id,),
        ).fetchall()

        history = [
            {"role": row["role"], "content": row["content"]}
            for row in reversed(history_rows)
            if row["role"] in ("user", "assistant")
        ]

        
        profile_row = connection.execute(
            "SELECT * FROM profiles WHERE id = ?",
            (conversation["profile_id"],),
        ).fetchone()

        if profile_row is None:
            raise HTTPException(
                status_code=404,
                detail="Birth profile for this conversation was not found.",
            )

        profile = dict(profile_row)


    try:
        chart_context = build_profile_chart_context(profile)
        # Add deterministic transits to the saved profile's AI context.
        if chart_context.get("chart_status") == "calculated":
            try:
                from app.astrology.transits import calculate_transits
                ascendant = chart_context["birth_chart"]["ascendant"]
                asc_longitude = ascendant.get(
                    "longitude_exact", ascendant.get("longitude")
                )
                if asc_longitude is not None:
                    chart_context["current_transits"] = calculate_transits(
                        datetime.now(timezone.utc).isoformat(),
                        float(asc_longitude),
                    )
            except Exception:
                logger.exception(
                    "Transit context unavailable; continuing without transits"
                )
                chart_context["transit_context_status"] = "unavailable"

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except Exception as error:
        logger.exception("AstroAgent chart calculation failed")
        raise HTTPException(
            status_code=500,
            detail="Astrology chart calculation failed. Check backend logs.",
        ) from error


    generation_metadata = deterministic_metadata()
    scoped = scope_result(content, history[:-1])
    if scoped is not None:
        routed_answer = scoped["answer"]
        generation_metadata = {k: v for k, v in scoped.items() if k != "answer"}
    else:
        routed_answer = route_chart_facts(content, chart_context)

    if routed_answer is not None:
        assistant_reply = routed_answer

    elif is_chart_facts_question(content):
        assistant_reply = format_chart_facts_answer(chart_context)

    elif is_birth_active_antardasha_question(content):
        if chart_context.get("chart_status") != "calculated":
            raise HTTPException(
                status_code=422,
                detail="Exact birth time and a resolvable birthplace are required for this calculation.",
            )
        assistant_reply = format_birth_active_antardasha_answer(chart_context)

    elif is_current_period_question(content) and not is_birth_period_question(content):
        if chart_context.get("chart_status") != "calculated":
            raise HTTPException(
                status_code=422,
                detail="Exact birth time and a resolvable birthplace are required for this calculation.",
            )
        assistant_reply = format_current_period_answer(chart_context)

    elif is_birth_period_question(content):
        if chart_context.get("chart_status") != "calculated":
            raise HTTPException(
                status_code=422,
                detail="Exact birth time and a resolvable birthplace are required for this calculation.",
            )
        assistant_reply = format_birth_period_answer(chart_context)

    else:
        try:
            result = generate_response_result(
                content,
                history=history[:-1],
                chart_context=chart_context,
            )
            assistant_reply = result["answer"]
            generation_metadata = {
                key: value
                for key, value in result.items()
                if key != "answer"
            }
        except Exception as error:
            logger.exception("AstroAgent AI generation failed")
            raise generation_error(error) from error

    assistant_message_id = str(uuid.uuid4())
    assistant_created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO messages
                (id, conversation_id, role, content, created_at)
            VALUES (?, ?, 'assistant', ?, ?)
            """,
            (
                assistant_message_id,
                conversation_id,
                assistant_reply,
                assistant_created_at,
            ),
        )

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (assistant_created_at, conversation_id),
        )
        connection.commit()

        saved_messages = connection.execute(
            """
            SELECT * FROM messages
            WHERE id IN (?, ?)
            ORDER BY created_at ASC, rowid ASC
            """,
            (user_message_id, assistant_message_id),
        ).fetchall()

    return {
        "user_message": dict(saved_messages[0]),
        "assistant_message": dict(saved_messages[1]),
        "generation": generation_metadata,
    }

class BirthChartRequest(BaseModel):
    local_birth_datetime: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@app.get("/api/profiles/{profile_id}/chart")
def get_profile_chart(profile_id: str):
    """Return the calculated chart context for a saved profile."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    try:
        return build_profile_chart_context(serialize_profile(row))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("AstroAgent profile chart endpoint failed")
        raise HTTPException(
            status_code=500,
            detail="Chart calculation failed. Check the backend terminal for details.",
        ) from error


@app.post("/api/astrology/chart")
def get_birth_chart(request: BirthChartRequest):
    try:
        return calculate_birth_chart(
            local_birth_datetime=request.local_birth_datetime,
            latitude=request.latitude,
            longitude=request.longitude,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

# Extended deterministic astrology and symbolic-reading APIs.
from app.astrology.advanced import build_varga_chart, calculate_kp_chart, calculate_numerology, draw_tarot

class VargaRequest(BaseModel):
    local_birth_datetime: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    divisions: list[int] = Field(default_factory=lambda: [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60], max_length=16)

class KPRequest(BaseModel):
    local_birth_datetime: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class NumerologyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    dob: str

class TarotRequest(BaseModel):
    spread: str = "three_card"
    count: int | None = Field(default=None, ge=1, le=10)

class ReadingRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    profile_id: str | None = None
    chart_context: dict | None = None
    history: list[dict] = Field(default_factory=list, max_length=30)

@app.post("/api/astrology/vargas")
def get_vargas(request: VargaRequest):
    try:
        chart = calculate_birth_chart(request.local_birth_datetime, request.latitude, request.longitude)
        return {"status": "calculated", "charts": build_varga_chart(chart, request.divisions),
                "warning": "Varga mapping uses the documented sign-starting rule. Some Vargas have school-specific exceptions; verify specialist interpretations before relying on them."}
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

@app.post("/api/astrology/kp")
def get_kp_chart(request: KPRequest):
    try:
        return calculate_kp_chart(request.local_birth_datetime, request.latitude, request.longitude)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("KP chart calculation failed")
        raise HTTPException(status_code=422, detail="KP Placidus calculation failed for these inputs/location.") from error

@app.post("/api/astrology/numerology")
def get_numerology(request: NumerologyRequest):
    try:
        return calculate_numerology(request.name, request.dob)
    except ValueError as error:
        raise HTTPException(status_code=422, detail="DOB must use YYYY-MM-DD format.") from error

@app.post("/api/readings/tarot")
def get_tarot_reading(request: TarotRequest):
    try:
        return draw_tarot(request.spread, request.count)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

@app.post("/api/readings/interpret")
def interpret_reading(request: ReadingRequest):
    """Generate a conversational reading using Groq and supplied facts."""
    scoped = scope_result(request.question, request.history)
    if scoped is not None:
        return {**scoped, "limitations": "Astrology and symbolic divination only."}
    context = request.chart_context

    if request.profile_id:
        context = _profile_chart_context_or_422(request.profile_id)

        try:
            from app.astrology.transits import calculate_transits

            ascendant = context["birth_chart"]["ascendant"]
            longitude = ascendant.get(
                "longitude_exact", ascendant.get("longitude")
            )

            if longitude is not None:
                context["current_transits"] = calculate_transits(
                    datetime.now(timezone.utc).isoformat(),
                    float(longitude),
                )
        except Exception:
            logger.exception("Standalone transit context unavailable")
            context["transit_context_status"] = "unavailable"

        routed_answer = route_chart_facts(
            request.question, context
        )

        if routed_answer is None:
            if is_birth_active_antardasha_question(request.question):
                routed_answer = format_birth_active_antardasha_answer(context)
            elif (
                is_current_period_question(request.question)
                and not is_birth_period_question(request.question)
            ):
                routed_answer = format_current_period_answer(context)
            elif is_birth_period_question(request.question):
                routed_answer = format_birth_period_answer(context)

        if routed_answer is not None:
            return {
                "answer": routed_answer,
                **deterministic_metadata(),
                "limitations": (
                    "Calculated facts, not guaranteed predictions."
                ),
            }

    try:
        result = generate_response_result(
            request.question,
            history=request.history,
            chart_context=context,
        )
        return {
            **result,
            "limitations": (
                "Interpretations are traditional/symbolic, "
                "not guaranteed predictions. Validation covers "
                "implemented checks only."
            ),
        }
    except Exception as error:
        logger.exception("Reading generation failed")
        raise generation_error(error) from error


# Profile-aware routes: these reuse saved birth details and do not require the UI
# to duplicate or hard-code coordinates.
class ProfileTarotRequest(BaseModel):
    spread: str = "three_card"
    count: int | None = Field(default=None, ge=1, le=10)

class ImageReadingRequest(BaseModel):
    reading_type: str = Field(pattern="^(palm|face)$")
    image_base64: str = Field(min_length=100, max_length=8_000_000)
    mime_type: str = Field(pattern="^(image/jpeg|image/png|image/webp)$")
    dominant_hand: str | None = Field(default=None, pattern="^(left|right|unknown)$")
    question: str = Field(default="Give a careful traditional symbolic reading of visible features.", max_length=2000)

def _profile_row_or_404(profile_id: str):
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return serialize_profile(row)

def _profile_chart_context_or_422(profile_id: str):
    profile = _profile_row_or_404(profile_id)
    try:
        context = build_profile_chart_context(profile)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if context.get("chart_status") != "calculated":
        raise HTTPException(status_code=422, detail="An exact birth time is required for this chart calculation.")
    return context

@app.get("/api/profiles/{profile_id}/vargas")
def get_profile_vargas(profile_id: str):
    context = _profile_chart_context_or_422(profile_id)
    return {"status": "calculated", "charts": build_varga_chart(context["birth_chart"]), "warning": "Varga calculation method is documented in each chart; some vargas have school-specific conventions."}

@app.get("/api/profiles/{profile_id}/kp")
def get_profile_kp(profile_id: str):
    context = _profile_chart_context_or_422(profile_id)
    birth = context["birth_details"]
    # Reuse the correctly timezone-aware local datetime saved in the chart calculation.
    profile = _profile_row_or_404(profile_id)
    birth_date = date.fromisoformat(profile["dob"])
    birth_clock = datetime_time.fromisoformat(profile["birth_time"])
    tz_name = birth["timezone"]
    local_dt = datetime.combine(birth_date, birth_clock, tzinfo=ZoneInfo(tz_name)).isoformat(timespec="seconds")
    return calculate_kp_chart(local_dt, birth["latitude"], birth["longitude"])

@app.get("/api/profiles/{profile_id}/numerology")
def get_profile_numerology(profile_id: str):
    profile = _profile_row_or_404(profile_id)
    return calculate_numerology(profile["name"], profile["dob"])

@app.post("/api/profiles/{profile_id}/tarot")
def get_profile_tarot(profile_id: str, request: ProfileTarotRequest):
    _profile_row_or_404(profile_id)
    try:
        return draw_tarot(request.spread, request.count)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

@app.post("/api/readings/image")
def get_image_reading(request: ImageReadingRequest):
    raise HTTPException(status_code=410, detail="Palmistry and face reading are disabled.")
# Deterministic profile-aware transit API.
@app.get("/api/profiles/{profile_id}/transits")
def get_profile_transits(profile_id: str, at: str | None = None):
    from datetime import datetime, timezone
    from app.astrology.transits import calculate_transits
    context = _profile_chart_context_or_422(profile_id)
    ascendant = context["birth_chart"]["ascendant"]
    asc_longitude = ascendant.get(
        "longitude_exact", ascendant.get("longitude")
    )
    if asc_longitude is None:
        raise HTTPException(
            status_code=422,
            detail="Natal ascendant longitude is unavailable."
        )
    moment = at or datetime.now(timezone.utc).isoformat()
    try:
        return calculate_transits(moment, float(asc_longitude))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error





# Phase 6H.4: deterministic timeline routing.

import re as _timeline_re

from app.date_parser import (
    parse_date_request,
    reference_date,
)
from app.dasha_retrieval import (
    get_dasha_at,
    get_dasha_range,
)

_original_chart_fact_router = route_chart_facts


def route_dasha_timeline(question, context):

    if not isinstance(context, dict):
        return None

    if context.get("chart_status") != "calculated":
        return None

    text = question.casefold()

    if not _timeline_re.search(
        r"\b(?:dasha|dashas|mahadasha|antardasha|"
        r"pratyantardasha|vimshottari|dasa|dasas)\b",
        text,
    ):
        return None

    if _timeline_re.search(
        r"\b(?:career|job|marriage|health|education|"
        r"finance|business|effect|effects|impact|"
        r"prediction|predict|interpret|interpretation|"
        r"analyse|analyze|analysis|success|"
        r"spirituality|kaisa|kaisi|kaise|"
        r"phal|asar|prabhav|favourable|"
        r"favorable|beneficial|good|bad)\b",
        text,
    ):
        return None

    if not _timeline_re.search(
        r"\b(?:show|list|give|tell|which|what|"
        r"timeline|schedule|dates|periods|"
        r"batao|btao|dikhao|kaunsi|konsi|"
        r"kaun|kya|kab)\b",
        text,
    ):
        return None

    parsed = parse_date_request(
        question, reference_date(context)
    )

    if parsed is None:
        return None

    if parsed["status"] != "parsed":
        return (
            "Invalid date request. Please provide "
            "a valid date or chronological date range."
        )

    if parsed["kind"] == "date":

        result = get_dasha_at(
            context, parsed["start"]
        )

        if result["status"] != "calculated":
            return (
                "No calculated Dasha data is available "
                "for the requested date."
            )

        lines = [
            "Calculated Vimshottari Dasha",
            "Date: " + parsed["start"],
            "Reference: local midnight",
            "",
        ]

        for key, lord_key in (
            ("mahadasha", "lord"),
            ("antardasha", "antardasha_lord"),
            ("pratyantardasha", "pratyantardasha_lord"),
        ):
            period = result.get(key)

            if period:
                lines.extend([
                    key.title() + ": " + str(
                        period.get(lord_key, "Unavailable")
                    ),
                    "Start: " + str(period["start"]),
                    "End: " + str(period["end"]),
                    "",
                ])

        return "\n".join(lines)

    from datetime import date

    days = (
        date.fromisoformat(parsed["end_exclusive"])
        - date.fromisoformat(parsed["start"])
    ).days

    if "pratyantardasha" in text:
        level = "pratyantardasha"
    elif "antardasha" in text:
        level = "antardasha"
    elif "mahadasha" in text:
        level = "mahadasha"
    elif days <= 366:
        level = "pratyantardasha"
    elif days <= 3653:
        level = "antardasha"
    else:
        level = "mahadasha"

    result = get_dasha_range(
        context,
        parsed["start"],
        parsed["end_exclusive"],
        level=level,
    )

    if result["period_count"] > 250:
        return (
            "The requested timeline contains "
            + str(result["period_count"])
            + " periods. Please request a shorter "
            "range or a coarser Dasha level."
        )

    lines = [
        "Calculated Vimshottari Dasha timeline",
        "Level: " + level.title(),
        "Start: " + result["requested_start"],
        "End (exclusive): "
        + result["requested_end_exclusive"],
        "Coverage status: " + result["status"],
        "",
    ]

    for index, row in enumerate(result["periods"], 1):

        lords = [
            str(row[key])
            for key in (
                "mahadasha",
                "antardasha",
                "pratyantardasha",
            )
            if row.get(key)
        ]

        lines.extend([
            str(index) + ". " + " / ".join(lords),
            "Period start: " + row["period_start"],
            "Period end: " + row["period_end"],
            "Requested coverage: "
            + row["coverage_start"]
            + " to "
            + row["coverage_end"],
            "",
        ])

    if result["coverage_gaps"]:
        lines.append("Uncovered intervals:")

        for gap in result["coverage_gaps"]:
            lines.append(
                gap["start"] + " to " + gap["end"]
            )

    lines.append(
        "Calculated periods only; not a prediction."
    )

    return "\n".join(lines)


def route_chart_facts(question, context):

    answer = route_dasha_timeline(question, context)

    if answer is not None:
        return answer

    return _original_chart_fact_router(
        question, context
    )



# Phase 7B.2: Varga API routing.

from app.varga_intelligence import route_varga_facts

_pre_varga_chart_router = route_chart_facts


def route_chart_facts(question, context):

    answer = route_varga_facts(question, context)

    if answer is not None:
        return answer

    return _pre_varga_chart_router(question, context)


@app.middleware("http")
async def ensure_utf8_json(request, call_next):
    response = await call_next(request)

    content_type = response.headers.get("content-type", "")

    if content_type.lower() == "application/json":
        response.headers["content-type"] = (
            "application/json; charset=utf-8"
        )

    return response

# BEGIN ASTROAGENT TAROT WORKSPACE ROUTER
from app.tarot_workspace import router as tarot_workspace_router
app.include_router(tarot_workspace_router)
# END ASTROAGENT TAROT WORKSPACE ROUTER
