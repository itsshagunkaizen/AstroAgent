# AstroAgent astrology engine

## Calculation conventions

- Zodiac: sidereal.
- Ayanamsha: Lahiri (Swiss Ephemeris).
- Houses: Whole Sign.
- Dasha: Vimshottari, using a documented 365.2425-day year for fractional Mahadasha balance, Mahadasha periods, and Antardasha periods.
- Birth Mahadasha: the Mahadasha lord is determined from the Moon's nakshatra. The timeline's first entry represents only the remaining balance after birth; `original_start` records the full Mahadasha start before birth.
- `first_antardasha` means the first Antardasha in the full Mahadasha sequence. `birth_antardasha` means the Antardasha whose interval contains the actual birth instant. These must not be conflated.
- Current periods are selected from timezone-aware intervals using `[start, end)` boundaries.

Different traditional astrology software may use a different year-length convention, ephemeris version, or ayanamsha settings. Those settings should be matched before comparing exact dates.

## Birthplace and timezone

- A small local coordinate table supports common Indian cities offline.
- Other places are geocoded through OpenStreetMap Nominatim (internet required, no API key). Nominatim public service is rate-limited and should not be treated as a high-volume production geocoder.
- An optional local `timezonefinder` install maps coordinates to an IANA timezone; if it is unavailable, a no-key online timezone lookup is used. Python `zoneinfo` applies the timezone's historical offset and daylight-saving rules for the entered birth date/time. `tzdata` is included for Windows systems without an IANA database.
- Users should enter a specific birthplace such as `City, State/Region, Country`, especially for ambiguous city names.

## Install and test

From the `backend` directory:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

The database file is local application data and is intentionally not included in source distribution ZIPs.
