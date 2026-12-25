# Changelog — consolidated release candidate

## Consolidation and hardening
- Combined the existing backend, frontend, setup scripts, API endpoints, and tests into one source package.
- Added traditional rule-specific mapping labels for common Parashari Vargas: D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, and D60.
- Kept generic mappings for other divisions but explicitly label them as not school-validated.
- Preserved unrounded ascendant and midheaven longitudes and calculate Ketu from the unrounded Rahu longitude.
- Added regression tests for varga method labels and precise angular values.
- Backend tests: 25 passed in the build environment.
- Frontend production build remains to be verified on the target Windows machine because npm dependency installation did not complete in this build environment.

## Important remaining limitations
- This release does not claim a complete, specialist-validated KP event/horary engine.
- Divisional rules may differ by lineage; generic fallback divisions are exploratory only.
- Transits, Guna Milan, Muhurta, Prashna, Lal Kitab and other unimplemented specialist rules are not complete modules.
- Palm/face interpretation depends on a compatible vision-capable Ollama model.
