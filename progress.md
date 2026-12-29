# BharatSahayak — Progress Log

## Current Baseline
- Live on Cloud Run: https://bharatsahayak-576495991994.asia-south1.run.app (min 0, max 1 instance, `PHOTO_PREFILL=true`, `GEMINI4=review`).
- Existing app structure: `server.py`, `bharat_sahayak/`, `static/`, `tests/`, `Dockerfile`, `deploy.sh`.
- Test suite status: `pytest` passes (147/147 passed).
- Known non-blocking warnings: Google ADK deprecation warnings (`GOOGLE_GENAI_USE_VERTEXAI` → `GOOGLE_GENAI_USE_ENTERPRISE`, and `plugins` arg in `runners.py`).

## Completed Milestones
- **Live Deploy & Fixes (29 Dec 2026, outside Antigravity):**
  - Deployed to Cloud Run; tested signed out with real Gemini answers.
  - Fixed `#try=` links stopping at the login page, styled the spotlight filter buttons, replaced the untrue "Zero PII stored" line, and added a PIB release as MUDRA's backup page (mudra.org.in gives Google's servers a page without the scheme's name).
  - Added the Apache 2.0 licence and brought the README up to date.
- **Optional Certificate Photo Prefill (`PHOTO_PREFILL`) (29 Dec 2026):**
  - Updated `/api/detect-document` in `server.py` to support optional `PHOTO_PREFILL=true` (default off): in the same `fast_generate` call, income certificates and caste/community certificates can return one validated `suggested_facts` entry (`{"annual_family_income_inr": int}` in `1..10_000_000` or `{"category": "general"|"sc"|"st"|"obc"|"sebc"}`). Strictly drops any PII, unreadable results, out-of-range/text/float incomes, unknown categories, or non-certificate facts; photos stay in memory only and the prompt never asks for names, ID numbers, certificate numbers, addresses, or dates of birth.
  - Added a localized EN / TE / HI confirm box (`showPrefillConfirm`) in `static/index.html` right under the photo message with ≥44px phone-friendly Yes/No buttons (Yes sends `"My yearly family income is <digits> rupees"` or `"My category is <CAT>"`; No dismisses with no change). When `PHOTO_PREFILL` is off, behavior is completely unchanged.
  - Added 11 unit tests in `tests/test_photo_prefill.py` using a fake Gemini client (146/146 tests passing).
- **OTP Concept Completely Removed (Direct Registration & Login) (28 Dec 2026):**
  - Removed all OTP endpoints (`/api/auth/send-otp`, `/api/auth/verify-otp`, `/api/auth/firebase`), challenge/rate-limit stores, and demo OTP flags from `bharat_sahayak/account.py`.
  - Simplified registration (`POST /api/auth/register`) to a single-step form (Full Name + `+91` Mobile Number + Preferred Language + State + Password ≥8 chars + Confirm Password), storing only salted `hashlib.scrypt` hashes and setting a signed `HttpOnly` `bs_session` cookie.
  - Preserved returning Mobile + Password login (`POST /api/auth/login` with 5-attempt lockout), the gate-only opening screen (`static/auth.html` when unauthenticated; full `static/index.html` once authenticated), `"Continue as guest"`, and EN/TE/HI UI in `static/account.js` and `static/look.css` (assets bumped to `?v=20261228v5`).
  - Updated `tests/test_account.py` (`test_otp_endpoints_and_ui_are_completely_removed`, `test_register_and_returning_phone_password_login`, `test_register_validates_name_phone_and_password`) — 135/135 tests passing.
- **Non-Production Temporary Demo OTP Registration Flow (28 Dec 2026):**
  - Added fail-closed `is_production()` and `demo_otp_enabled()` gating in `bharat_sahayak/account.py`: temporary `demo_otp` is returned strictly in non-production demo mode (hard-blocked under `ENV=prod`/`production`, Cloud Run `K_SERVICE` without non-prod `ENV`, `DEMO_OTP=off`, or when Google Firebase SMS is active), while `_otp_challenges` still stores only salted HMAC hashes and zero secrets leak.
  - Updated `static/account.js` and `static/look.css` with explicit localized **Temporary Demo OTP (Non-Production)** labelling on Register steps 1–2 (no auto-fill), preserving returning Phone + Password login and the gate-only opening screen (`static/auth.html` & `static/index.html` bumped to `?v=20261228v4`).
  - Updated `tests/test_account.py` with `test_demo_otp_strictly_gated_to_non_production_without_leaking_secrets` (139/139 tests passing).
- **Cloud Run Operations & Hardening Audit (28 Dec 2026):**
  - Audited `deploy.sh` against a \$5/month cap (flagged `--min-instances 1 --no-cpu-throttling --memory 1Gi` running ~\$47–\$65/month in `asia-south1`, plus missing dedicated runtime SA, `AUTH_SECRET`, and Artifact Registry cleanup).
  - Drafted minimal budget-safe `cloudbuild.yaml` (`--min-instances=0`, `--cpu-throttling`, `--cpu-boost`, `--no-invoker-iam-check`, dedicated runtime SA) and dry-run-by-default `infra/teardown.sh` (validated with `bash -n`, not executed; 139/139 tests green).
- **Auth Gate Layout, Backdrop & Normal-Browser Consistency Fix (28 Dec 2026):**
  - Fixed split auth card clipping/overflow in `static/look.css`: overridden `account.css`'s `max-width: 440px`, enforced `min-width: 0` across `.login-showcase`, `.login-form-pane`, `.phone`, `.auth-field-grid`, and `.buttons`, made language pills flex-wrap cleanly, and set single-column responsive stacking below `860px`.
  - Replaced the hard-stop `52% / 52%` diagonal gradient on `body[data-gate]` with a smooth full-bleed fixed atmospheric Indigo-Teal Jaali backdrop at `z-index: 0` cleanly behind the elevated card (`z-index: 1`).
  - Added immediate frame-1 auth gate rendering in `static/account.js` (eliminating blank screen during config fetch), legacy `localStorage` cleanup (`bs:demo`, `bs:signedin`), cache-busting query versions (`?v=20261228v3`) in `static/auth.html` & `static/index.html`, `Cache-Control: no-cache, must-revalidate` middleware for `/static/*.css` & `/static/*.js` in `server.py`, and automatic stale `bs_session`/`bs_guest` cookie cleanup on `GET /`.
  - Added regression test `test_static_css_js_revalidate_and_stale_cookies_are_cleared` in `tests/test_account.py` (139/139 tests passing).
- **Gate-Only Auth Screen, OTP + Password Registration & Zero Demo OTP Leakage (28 Dec 2026):**
  - Added standalone gate-only `static/auth.html` and updated `server.py` `GET /` so unauthenticated requests return ONLY the auth screen (no `<header class="bar">`, `#view-ask`, `#spotlights-mount`, `#mic`, or scheme cards in HTML or DOM); authenticated (or allowed guest) sessions mount the full `static/index.html`.
  - Removed all `dev_otp` API exposure and demo/dev OTP UI banners/hints from `bharat_sahayak/account.py` and `static/account.js`, replacing them with live OTP progress states (`Sending OTP…`, `OTP sent`, `Resend in 30s`, `Verifying OTP…`, `Mobile number verified ✓`).
  - Implemented 3-step Register (Details → OTP verification via Google Firebase Phone Auth or backend OTP → Set Password hashed server-side with salted `hashlib.scrypt`) and returning Phone + Password login (`POST /api/auth/login` with 5-attempt lockout + signed `HttpOnly` `bs_session` cookie), plus `POST /api/auth/guest` honoring `GUEST_LINK`.
  - Updated and expanded `tests/test_account.py` covering salted KDF password hashing, OTP+password registration, phone+password login & rate limiting, unauthenticated main-page leakage blocking, and zero `dev_otp` leakage in API/UI responses (138/138 tests passing).
- **Flagship Civic Experience, Curated Spotlights & Deeper Card Detailing (28 Dec 2026):**
  - Added deterministic `bharat_sahayak/spotlights.py` + `GET /api/spotlights` in `server.py` backing 4 curated tracks strictly from `schemes.json` / `about.json` / `benefits.py` / `apply_steps.json`: **Women in Telangana** (`TG_MAHALAKSHMI`, `TG_VADDILENI`, `TG_INDLU`, `TG_KALYANALAKSHMI`, `MUDRA`), **Students & Scholarships**, **Women Entrepreneurs & Food Business**, and **Farmers & Rural Welfare** in EN / TE / HI.
  - Added `spotlights.enrich_cards()` in `server.py` and upgraded `renderCard()` in `static/index.html` with an **At-a-Glance Strip** (agency, benefit type, deadline, live status), **What you get**, **Why you qualify / why not** (deterministic rule highlights + *How I decided*), **Important watch-out** callouts, and photo-aware inline **Documents you'll need** chips.
  - Upgraded `static/account.js` into a flagship split Auth Gate showcase (`.login-showcase` with `.gov.in verified`, `Telugu · Hindi · English`, `Voice + Photo` trust badges alongside the elevated Login/Register OTP pane).
  - Upgraded `static/look.css` and `static/apply.css` with a layered Ashoka-indigo → royal-teal (`#0F1D3A` → `#163A5F`) Jaali SVG atmospheric hero & auth backdrop, warm saffron/gold glows (`#E06D1F`, `#F59E0B`), textured `#F6F2EA` khadi canvas, pulsing `#mic` voice orb, bold `6px` left-accent status stripes, and untouched `#apply-print-host` print isolation.
  - Added `static/spotlights.js` (interactive discovery cards + scannable preview drawer + one-tap localized eligibility check) and 4 tests in `tests/test_spotlights.py` (135/135 tests passing).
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
- Record the demo video and submit the Kaggle writeup.
