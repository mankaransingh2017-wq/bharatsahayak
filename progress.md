# BharatSahayak — Progress Log

## Current Baseline
- Branch `main` is clean and synced with `origin/main`.
- Existing app structure: `server.py`, `bharat_sahayak/`, `static/`, `tests/`, `Dockerfile`, `deploy.sh`.
- Test suite status: `pytest` passes (107/107 passed).
- Known non-blocking warnings: Google ADK deprecation warnings (`GOOGLE_GENAI_USE_VERTEXAI` → `GOOGLE_GENAI_USE_ENTERPRISE`, and `plugins` arg in `runners.py`).

## Completed Milestones
- **Pre-Demo Data Corrections & Demo-Flow Alignment (28 Dec 2026):**
  - Updated `bharat_sahayak/schemes.json` per `docs/CORRECTIONS.md`: marked `PMEGP` as `verify` with the official portal pause note and new `apply_url` (`https://pmegp.msme.gov.in/`), updated `MUDRA` `apply_url` to `https://www.jansamarth.in/`, and updated `MH_MAHADBT`, `MH_RCSM_EBC`, and `MH_GIRLSFEE` `apply_url` to `https://mahadbt2.maharashtra.gov.in/` (`last_checked: 2026-12-27`), plus added fixed Telugu and Hindi translations for the PMEGP pause notice in `bharat_sahayak/translations.json`.
  - Fixed `#restart` in `static/index.html` to call `showLang(chosen||'en')` so New chat preserves the user's selected language (and added a regression test in `tests/test_look.py`).
  - Aligned affected test assertions in `tests/test_rules.py`, `tests/test_benefits.py`, and `tests/test_resilience.py` (108/108 passing).
  - Updated `docs/DEMO_SCRIPT.md` and `docs/WRITEUP.md` to reflect PMEGP's pause and MUDRA/CGTMSE as Lakshmi's apply-now schemes.

## Next Step
- Choose between implementing the "Help me apply" kit (`docs/HELP_ME_APPLY.md`) or deploying to Cloud Run (`deploy.sh`) for live voice/demo rehearsal.
