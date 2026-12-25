# AstroAgent — local-first astrology workspace

AstroAgent is a local web app with a FastAPI backend, React/TypeScript frontend, SQLite storage, Swiss Ephemeris chart calculations, Vimshottari Mahadasha/Antardasha timelines, and an optional local Ollama model.

## What is implemented

- Local profile, conversation and message persistence in `backend/astroagent.db`.
- Sidereal planetary positions using Lahiri ayanamsha, ascendant and Whole Sign houses.
- Janma Nakshatra, Vimshottari Mahadasha balance, full Mahadasha start/end, first Antardasha and Antardasha active at birth.
- Current Mahadasha/Antardasha calculated from timezone-aware periods.
- Saved-profile chart endpoint and a frontend chart overview with planetary placements and dasha checkpoints.
- Common Indian cities resolved offline. Other birthplaces use OpenStreetMap Nominatim for coordinates and a no-key online timezone lookup when an optional local timezone polygon package is unavailable.
- AI chat through local Ollama. Deterministic dasha questions use backend-calculated periods rather than asking the model to do arithmetic.

## Requirements

- Python 3.11+ (Python 3.13 supported by the pinned `pysweph` package on supported Windows x64 systems).
- Node.js 20.19+ or 22.12+ for Vite 8.
- Ollama installed locally and the model configured in `backend/app/ollama_client.py` for AI chat. The chart engine works without Ollama.
- Internet is required for geocoding non-listed places and for the online timezone fallback. Public geocoding services are rate-limited; use specific `City, Region, Country` values and avoid bulk requests.

## Windows setup

Open two PowerShell terminals.

### Terminal 1 — backend

```powershell
cd C:\Users\Asus\Astroagent\backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

If `.venv` already exists, do not recreate it; run only the `pip install` and later commands. API docs: `http://127.0.0.1:8000/docs`.

### Terminal 2 — frontend

```powershell
cd C:\Users\Asus\Astroagent\frontend
npm ci
npm run build
npm run dev
```

Open `http://localhost:5173`. The frontend uses `http://127.0.0.1:8000` by default. To override it, create `frontend/.env.local` with:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Database preservation

`backend/astroagent.db` is application data and is intentionally not distributed in the source ZIP. Existing profile/conversation data is not deleted by normal startup. Back up that file before manually migrating or replacing the project.

## Calculation conventions and limitations

- Zodiac: sidereal; ayanamsha: Lahiri; house model: Whole Sign.
- Vimshottari timeline uses a documented 365.2425-day year consistently for Mahadasha balance, Mahadasha durations and Antardashas. Other astrology software may use a different year convention and show small date differences.
- `first_antardasha` is the first sub-period of the full birth Mahadasha; `birth_antardasha` is the sub-period active at the birth instant. They are intentionally distinct.
- Exact-time houses and ascendant are withheld when birth time is marked unknown/approximate.
- This version does not claim to implement every divisional chart (D1–D60), every yoga/dosha, or a complete transit/prediction engine. Those should be added only with separately validated calculation rules and tests.
- Swiss Ephemeris licensing should be reviewed before redistribution or commercial use.

## Extended calculation and reading endpoints

The API now includes deterministic endpoints for additional modules:

- `POST /api/astrology/vargas` — calculates requested D1–D60 sign divisions for the supplied birth datetime and coordinates. The response labels its mapping method; specialist interpretations should account for school-specific exceptions.
- `POST /api/astrology/kp` — KP ayanamsha, Placidus cusps, planetary positions, star lords, sub lords, and a basic occupancy/ownership significator layer. This is not a full event-judgement engine.
- `POST /api/astrology/numerology` — basic Chaldean/Pythagorean and date numerology values.
- `POST /api/readings/tarot` — simulated random draw for one-card, three-card, past-present-future, Celtic Cross, relationship, career, and decision spreads.
- `POST /api/readings/interpret` — local Ollama interpretation with optional history and calculated chart context.

These APIs are available through the backend. The current frontend has not yet gained dedicated interactive screens for every new endpoint. Palmistry/face-reading image upload and multimodal image interpretation are not implemented in this package yet; do not treat a text-only response as an image analysis.


## Profile-aware extensions

- `GET /api/profiles/{profile_id}/vargas` returns the configured D1–D60 sign mappings.
- `GET /api/profiles/{profile_id}/kp` returns KP ayanamsha, Placidus cusps, star/sub-lords, and a basic significator layer.
- `GET /api/profiles/{profile_id}/numerology` calculates date/name numbers for that profile.
- `POST /api/profiles/{profile_id}/tarot` draws simulated cards.
- `POST /api/readings/image` accepts a base64 JPEG/PNG/WebP under 5 MB and uses the configured local Ollama model for a symbolic palm/face reading. The model must support images.

Vimshottari chart contexts now include Pratyantardasha sequences nested under each calculated Antardasha. The tests validate timeline continuity; specialist astrology conventions should still be checked for the chosen school.


## Consolidated release status

The backend test suite passed in the build environment (25 tests). The frontend build must still be run on the target Windows installation after dependencies are installed. Varga methods are explicitly returned per chart; uncommon divisional charts use a generic fallback rather than claiming classical validation. KP event prediction, ruling planets/horary, transits, Guna Milan, Muhurta, Prashna, and Lal Kitab remain incomplete specialist modules.
