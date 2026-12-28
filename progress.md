# BharatSahayak — Progress Log

## Current Baseline
- Branch `main` is clean and synced with `origin/main`.
- Existing app structure: `server.py`, `bharat_sahayak/`, `static/`, `tests/`, `Dockerfile`, `deploy.sh`.
- Test suite status: `pytest` passes (131/131 passed).
- Known non-blocking warnings: Google ADK deprecation warnings (`GOOGLE_GENAI_USE_VERTEXAI` → `GOOGLE_GENAI_USE_ENTERPRISE`, and `plugins` arg in `runners.py`).

## Completed Milestones
- **Single-Screen Login / Register + Phone OTP Auth Gate (28 Dec 2026):**
  - Strictly Google platforms only (Google Firebase Phone Auth + Google reCAPTCHA + `google.oauth2.id_token` + Google Cloud Firestore + Cloud Run FastAPI stdlib fallback; zero third-party SMS/auth providers or new dependencies).
  - Added `/api/auth/send-otp`, `/api/auth/verify-otp` (6-digit salted HMAC-SHA256 hashed OTP, 5-min expiry, 30s resend cooldown, 5-attempt lockout, `dev_otp` strictly gated on `ENV=dev`), `/api/auth/firebase` (ID token → signed `HttpOnly` cookie exchange), `/api/auth/session`, and `/api/auth/logout` in `bharat_sahayak/account.py`.
  - Updated `server.py` `GET /` to skip `data-gate="login"` when a valid signed `HttpOnly` `bs_session` cookie is already present (zero-flicker page refreshes).
  - Upgraded `static/account.js` and `static/look.css` with a single-screen two-tab **Login / Register** entry gate (Full name, phone, preferred language, state), live 30s resend countdown, and a top-bar **Log out** button while preserving `LOGIN_MODE`, `GUEST_LINK`, `#try=`, and all existing contracts.
  - Added 9 unit tests in `tests/test_account.py` covering registration, hashed OTP storage, `ENV=dev` gating, 5-min OTP expiry, 5-attempt lockout, resend cooldown, returning login, tampered/expired cookies, and Firebase ID token cookie exchange (131/131 tests passing).
- **Modern Indian Civic / DPI UI Redesign (28 Dec 2026):**
  - Redesigned `static/look.css` and `static/apply.css` to a warm khadi ivory (`#FAF7F2`), elevated white card (`#FFFFFF` + `#E4DDD2` hairline), deep Ashoka indigo (`#1A2B4C`), saffron/terracotta (`#C85A17`), emerald (`#157A4B`), and amber (`#B45309`) civic palette with a refined 3px top civic hairline.
  - Paired `Noto Sans`, `Noto Sans Telugu`, and `Noto Sans Devanagari` (with generous multiscript line-height and `tabular-nums`) alongside bundled local `Baloo` fonts for offline safety.
  - Upgraded the opening hero, language pills, quick-try chips, tactile `#mic` voice button (with compositor-only `transform`/`opacity` listening ripple), official ink-stamped card badges, `.gov.in` trust pills (`static/index.html`), and cohesive "Help me apply" drawer + letter sheet while keeping `@media print` `#apply-print-host` isolation and all backend/JS contracts untouched (122/122 tests passing).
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
