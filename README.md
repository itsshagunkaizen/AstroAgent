# AstroAgent — Groq-powered astrology workspace

A Vedic astrology and symbolic divination workspace built with FastAPI, React + TypeScript, SQLite, Swiss Ephemeris and Groq cloud inference (openai/gpt-oss-120b).

## Included in this source package

- `backend/` — FastAPI, SQLite persistence, chart calculations, Mahadasha/Antardasha/Pratyantardasha timeline calculations, profile-aware reading APIs and tests.
- `frontend/` — saved profiles and chat, chart overview, divisional chart / KP / numerology / tarot controls, and profile-aware chat.
- `setup.ps1`, `start-backend.ps1`, `start-frontend.ps1`, `backup-database.ps1`, `verify.ps1` — Windows helper scripts.

The included tests verify implemented calculations, routing and validation checks. They do not certify every interpretation or prove traditional astrological predictions. Run the verification script against your actual installed source.

## Quick setup on Windows

1. Extract the ZIP into your existing `C:\Users\Asus\Astroagent` folder (or another folder of your choice). Extract over the existing source files only after backing up your project. **Do not delete `backend\astroagent.db`; it contains your saved profiles and conversations.**
2. Open PowerShell in the project root and run:

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\setup.ps1
   ```

3. Open two terminals in the project root:

   ```powershell
   .\start-backend.ps1
   ```

   ```powershell
   .\start-frontend.ps1
   ```

4. Open `http://localhost:5173`. API documentation is at `http://127.0.0.1:8000/docs`.

## Manual setup

Backend terminal:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q --ignore=_migration_backups
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Frontend terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run build
npm.cmd run dev
```

## Cloud AI

The backend uses the Groq SDK and the configured `openai/gpt-oss-120b` model.
Set `GROQ_API_KEY` in the backend process environment (or Windows user environment,
which the startup script reads). Never put a provider key in frontend source,
browser configuration, a shared ZIP or Git. A network connection and available
Groq quota are required for free-form interpretations.

Exact chart facts and Dasha timeline answers are calculated in Python without
calling the language model. The assistant automatically selects relevant
calculated charts and modules; ask natural questions about career, relationships,
education, Dasha, tarot, numerology or KP. Palmistry, face reading and unrelated
requests are not supported. Provider limits are account/model dependent; a
corrective attempt can use additional quota. No unrestricted or unlimited
access is promised.

The response reports calculated-only fallback when the generated reading
cannot be accepted by implemented validation checks. Passing validation does
not guarantee correctness of every statement or future outcome. Historical
chat messages may not retain per-message generation metadata; the UI displays
it for new messages during the current session.

## Birthplace and timezones

Common Indian cities in `backend/app/astrology/locations.py` are resolved locally. For other places, AstroAgent geocodes the name using OpenStreetMap Nominatim and resolves the timezone using an optional local `timezonefinder` install or a no-key online timezone fallback. An internet connection is therefore required for unlisted places unless local lookup data is available. Use `City, Region, Country` to avoid ambiguous place names.

## Calculation conventions and limitations

- Main Vedic chart: sidereal zodiac, Lahiri ayanamsha, Whole Sign houses.
- Vimshottari Mahadasha, Antardasha and Pratyantardasha use a 365.2425-day year consistently. Other software can use different conventions and show slightly different dates.
- The first Antardasha of the full birth Mahadasha is distinct from the Antardasha active at birth.
- Unknown or approximate birth times do not produce a verified ascendant or time-dependent placements.
- Divisional charts use implemented traditional mappings, and unsupported divisions should be disclosed rather than represented as verified. Some lineages use different rules; higher Vargas are particularly sensitive to birth-time accuracy. D60 is school-dependent and not independently verified.
- KP provides Krishnamurti ayanamsha, Placidus cusps, star/sub-lords and a basic occupancy/ownership layer. It is not a complete KP event judgement, ruling-planets or horary engine.
- Palmistry and face reading are disabled. No image upload is needed for the supported tools.
- Tarot is a simulated digital draw, not a physical deck. Numerology and divination are symbolic traditions, not scientifically established prediction methods.
- Yogas/doshas, transits, compatibility/Guna Milan, Muhurta, Prashna and Lal Kitab need additional dedicated validated rules before being described as complete systems.
- Review Swiss Ephemeris licensing before redistribution or commercial use.

## Data and privacy

The source ZIP intentionally excludes the SQLite database, virtual environments, `node_modules`, build outputs and secret `.env` files. Your existing `backend/astroagent.db` is not removed by these scripts. Back it up before any manual migration. Saved profiles and conversations reside in the local database. For cloud AI interpretation, the backend sends selected chart/profile facts, the question and relevant recent chat history to Groq; this is not a fully offline or local-only AI app. Online birthplace lookup may send place names/coordinates to the respective services. Do not submit another person's details without permission.

## Additional modules

- `GET /api/profiles/{id}/vargas` — profile-aware D1–D60 chart mappings.
- `GET /api/profiles/{id}/kp` — profile-aware KP chart, Placidus cusps and star/sub-lords.
- `GET /api/profiles/{id}/numerology` — profile name/date numerology.
- `POST /api/profiles/{id}/tarot` — simulated card draw with disclosed spread/orientation.
- `POST /api/readings/interpret` — profile-aware Groq or deterministic interpretation with optional history.
- `GET /health` — backend health and provider configuration (not a live Groq quota/connectivity test).

API docs are available at `http://127.0.0.1:8000/docs` after starting the backend.
