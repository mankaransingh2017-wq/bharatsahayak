# BharatSahayak — Progress Log

## Current Baseline
- Branch `main` is clean and synced with `origin/main`.
- Existing app structure: `server.py`, `bharat_sahayak/`, `static/`, `tests/`, `Dockerfile`, `deploy.sh`.
- Test suite status: `pytest` passes (122/122 passed).
- Known non-blocking warnings: Google ADK deprecation warnings (`GOOGLE_GENAI_USE_VERTEXAI` → `GOOGLE_GENAI_USE_ENTERPRISE`, and `plugins` arg in `runners.py`).

## Completed Milestones
- **"Help me apply" Kit Implementation (28 Dec 2026):**
  - Created `bharat_sahayak/apply_kit.py` reading strictly from `bharat_sahayak/apply_steps.json` (deterministic Python, zero Gemini calls, zero PII persisted, `APPLY_KIT` env flag on by default).
  - Implemented per-scheme confirmation tiers (`official`, `partly_confirmed`, `not_confirmed`), warnings, IST `last_date` handling (including `CSSS` `31 December 2026` open/expired boundary), `lead_with_office` for unreachable/down portals, rule-gated privacy for `category`/`annual_family_income_inr`/`age`, fixed Telugu & Hindi translations for UI/letters/sample-story schemes, bilingual letters (`[te/hi, en]` vs `[en]`), and `pause_warning` guidance for `PMEGP` without attaching a kit.
  - Wired `apply_kit.attach` into `server.py` (6 lines) and added `static/apply.js`, `static/apply.css` (44px touch targets, 360px phone layout, letter-only `@media print` via `#apply-print-host`), and 3 hook lines in `static/index.html`.
  - Added 14 tests in `tests/test_apply_kit.py` covering all 12 criteria in `docs/HELP_ME_APPLY.md` §7 plus static asset serving; all 122/122 tests pass with protected files untouched.
- **Pre-Demo Data Corrections & Demo-Flow Alignment (28 Dec 2026):**
  - Updated `bharat_sahayak/schemes.json` per `docs/CORRECTIONS.md`: marked `PMEGP` as `verify` with the official portal pause note and new `apply_url` (`https://pmegp.msme.gov.in/`), updated `MUDRA` `apply_url` to `https://www.jansamarth.in/`, and updated `MH_MAHADBT`, `MH_RCSM_EBC`, and `MH_GIRLSFEE` `apply_url` to `https://mahadbt2.maharashtra.gov.in/` (`last_checked: 2026-12-27`), plus added fixed Telugu and Hindi translations for the PMEGP pause notice in `bharat_sahayak/translations.json`.
  - Fixed `#restart` in `static/index.html` to call `showLang(chosen||'en')` so New chat preserves the user's selected language (and added a regression test in `tests/test_look.py`).
  - Aligned affected test assertions in `tests/test_rules.py`, `tests/test_benefits.py`, and `tests/test_resilience.py` (108/108 passing).
  - Updated `docs/DEMO_SCRIPT.md` and `docs/WRITEUP.md` to reflect PMEGP's pause and MUDRA/CGTMSE as Lakshmi's apply-now schemes.

## Next Step
- Deploy to Cloud Run (`deploy.sh`) when ready and rehearse the live voice/demo flow.
