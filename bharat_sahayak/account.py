"""Around the chat: gate-only Login / Register (OTP + salted scrypt password), past checks ("My schemes"),
a document tick-list, and official news.

Built strictly on Google platforms + Python stdlib:
- Real SMS OTP & identity: Google Firebase Authentication (Google Identity Platform) + Google reCAPTCHA,
  verified server-side via google.oauth2.id_token.verify_firebase_token.
- Cloud persistence: Google Cloud Firestore via Cloud Run's Google Cloud service account.
- Password hashing & persistent sessions: Python stdlib salted scrypt password hashes + HMAC-SHA256 signed
  HttpOnly cookies on Cloud Run (zero third-party SMS/auth providers; zero OTP leakage to clients).

A saved check record holds only the date, state, situation, scheme ids with their status, and document names.
It never holds the person's words, income, phone number, ID numbers or files.
"""
import base64
import datetime
import hashlib
import hmac
import json
import logging
import math
import os
import pathlib
import re
import secrets
import time
from typing import Literal
from zoneinfo import ZoneInfo

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from . import languages, render, report, rules

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

ALL_FEATURES = ("history", "news", "login")
MAX_CHECKS = 30
SAVED_LABELS = ("Verified", "Verify")  # the person passes the rules; "Verify" also needs a check at the office
NEWS = json.loads(pathlib.Path(__file__).with_name("news.json").read_text(encoding="utf-8"))
DOCUMENTS = {rules.canonical_document(d) for s in rules.SCHEMES.values() for d in s.get("documents", [])}

# ---------- Auth, OTP & Password policy (pure Python stdlib, Cloud Run single-instance safe) ----------
SESSION_COOKIE = "bs_session"
GUEST_COOKIE = "bs_guest"
SESSION_TTL_SECONDS = 7 * 86400
GUEST_TTL_SECONDS = 86400
VERIFY_TOKEN_TTL_SECONDS = 600   # 10 minutes to finish setting password after OTP check
OTP_TTL_SECONDS = 300            # 5 minutes
OTP_COOLDOWN_SECONDS = 30        # resend cooldown per phone
OTP_MAX_ATTEMPTS = 5             # wrong-OTP lockout threshold
OTP_WINDOW_SECONDS = 900         # 15-minute send window
OTP_WINDOW_MAX = 5               # max OTP sends per phone per window
LOGIN_WINDOW_SECONDS = 900       # 15-minute password-failure window
LOGIN_MAX_ATTEMPTS = 5           # max failed password logins per phone per window
PASSWORD_MIN_LEN = 8
PASSWORD_MAX_LEN = 128
ALLOWED_STATES = {"telangana", "andhra_pradesh", "maharashtra", "other"}

_PROCESS_SECRET = secrets.token_bytes(32)
_otp_challenges: dict[str, dict] = {}
_otp_sends: dict[str, list[float]] = {}
_login_failures: dict[str, list[float]] = {}
_users: dict[str, dict] = {}
_users_by_phone: dict[str, str] = {}


def _now() -> float:
    return time.time()


def _generate_otp() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def _auth_secret() -> bytes:
    env_secret = os.getenv("AUTH_SECRET", "").strip()
    return env_secret.encode("utf-8") if env_secret else _PROCESS_SECRET


def features() -> list[str]:
    wanted = os.getenv("ACCOUNT_FEATURES", ",".join(ALL_FEATURES)).split(",")
    return [f for f in ALL_FEATURES if f in {w.strip() for w in wanted}]


def firebase_config() -> dict | None:
    """The web app's public Google Firebase settings (identifiers, not secrets), or None if incomplete."""
    project, key, app_id = (os.getenv(k, "").strip() for k in
                            ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID"))
    if not (project and key and app_id):
        return None
    return {"apiKey": key, "projectId": project, "appId": app_id, "authDomain": f"{project}.firebaseapp.com"}


def login_mode() -> str:
    """'sms' when Google Firebase Phone Auth env vars are configured (unless LOGIN_MODE=demo).
    Otherwise 'demo' (rate-limited backend OTP + password auth with signed HttpOnly cookies)."""
    if "login" not in features():
        return "off"
    mode = os.getenv("LOGIN_MODE", "").strip().lower()
    if mode == "demo":
        return "demo"
    if firebase_config():
        return "sms"
    if mode == "sms":
        log.warning("LOGIN_MODE=sms but the FIREBASE_ settings are incomplete, so backend OTP auth is used")
    return "demo"


def guest_link() -> bool:
    """Whether the login screen offers 'Continue as guest'. GUEST_LINK=off removes it."""
    return os.getenv("GUEST_LINK", "on").strip().lower() not in ("off", "false", "0", "no")


# ---------- Salted scrypt / PBKDF2 password hashing (stdlib only, never plaintext) ----------

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    raw = password.encode("utf-8")
    if hasattr(hashlib, "scrypt"):
        n, r, p = 16384, 8, 1
        dk = hashlib.scrypt(raw, salt=salt, n=n, r=r, p=p, dklen=32)
        return f"scrypt${n}${r}${p}${_b64url_encode(salt)}${_b64url_encode(dk)}"
    iters = 260_000
    dk = hashlib.pbkdf2_hmac("sha256", raw, salt, iters, dklen=32)
    return f"pbkdf2_sha256${iters}${_b64url_encode(salt)}${_b64url_encode(dk)}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not password or not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$")
    try:
        if parts[0] == "scrypt" and len(parts) == 6:
            n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
            salt = _b64url_decode(parts[4])
            expected = _b64url_decode(parts[5])
            derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=len(expected))
            return hmac.compare_digest(derived, expected)
        if parts[0] == "pbkdf2_sha256" and len(parts) == 4:
            iters = int(parts[1])
            salt = _b64url_decode(parts[2])
            expected = _b64url_decode(parts[3])
            derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters, dklen=len(expected))
            return hmac.compare_digest(derived, expected)
    except Exception:
        return False
    return False


# ---------- Signed HttpOnly session & verification tokens ----------

def _sign_token(payload: dict) -> str:
    body = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = _b64url_encode(hmac.new(_auth_secret(), body.encode("ascii"), hashlib.sha256).digest())
    return f"{body}.{sig}"


def _read_token(token: str | None, now: float | None = None) -> dict | None:
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    body, sig = parts
    expected = _b64url_encode(hmac.new(_auth_secret(), body.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
    except Exception:
        return None
    ts = _now() if now is None else now
    if not isinstance(payload, dict) or int(payload.get("exp", 0)) <= int(ts):
        return None
    return payload


def _public_user(user: dict) -> dict:
    return {
        "uid": user["uid"],
        "name": user.get("name") or "",
        "phone_hint": user.get("phone_hint") or "",
        "language": user.get("language") or "en",
        "state": user.get("state") or "",
        "mode": user.get("mode") or "password",
    }


def sign_session(user: dict, now: float | None = None) -> str:
    ts = _now() if now is None else now
    payload = {**_public_user(user), "typ": "session", "exp": int(ts) + SESSION_TTL_SECONDS}
    return _sign_token(payload)


def read_session(token: str | None, now: float | None = None) -> dict | None:
    payload = _read_token(token, now=now)
    if not payload or payload.get("typ", "session") != "session" or not payload.get("uid"):
        return None
    return _public_user(payload)


def _sign_verified_phone(phone: str, pending_profile: dict, now: float | None = None) -> str:
    ts = _now() if now is None else now
    return _sign_token({
        "typ": "phone_verified",
        "phone": phone,
        "name": pending_profile.get("name") or "",
        "language": pending_profile.get("language") or "en",
        "state": pending_profile.get("state") or "",
        "exp": int(ts) + VERIFY_TOKEN_TTL_SECONDS,
    })


def _read_verified_phone(token: str | None, phone: str, now: float | None = None) -> dict | None:
    payload = _read_token(token, now=now)
    if not payload or payload.get("typ") != "phone_verified":
        return None
    if not hmac.compare_digest(str(payload.get("phone", "")), phone):
        return None
    return payload


def session_from_request(request: Request) -> dict | None:
    return read_session(request.cookies.get(SESSION_COOKIE))


def guest_from_request(request: Request) -> bool:
    if not guest_link():
        return False
    payload = _read_token(request.cookies.get(GUEST_COOKIE))
    return bool(payload and payload.get("typ") == "guest")


def has_gate_access(request: Request) -> bool:
    """True if the caller holds a valid authenticated session cookie or allowed guest pass cookie."""
    return bool(session_from_request(request)) or guest_from_request(request)


def _is_https(request: Request) -> bool:
    return (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower() == "https"
    )


def _set_session_cookie(response: Response, request: Request, user: dict) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=sign_session(user),
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        path="/",
    )
    response.delete_cookie(key=GUEST_COOKIE, path="/")


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    digits = re.sub(r"^(?:91|0)(?=\d{10}$)", "", digits)
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return digits


def _normalize_state(raw: str | None) -> str:
    if not raw or not raw.strip():
        return ""
    canon = rules.norm(rules.canonical_state(raw))
    return canon if canon in ALLOWED_STATES else "other"


def _normalize_lang(raw: str | None) -> str:
    code = languages.chosen(raw)
    return code if code else "en"


def _uid_for_phone(phone: str) -> str:
    digest = hmac.new(_auth_secret(), phone.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    return f"u_{digest}"


def _hash_otp(otp: str, salt: bytes) -> str:
    return hmac.new(salt, otp.encode("utf-8"), hashlib.sha256).hexdigest()


# ---------- Auth endpoints (OTP + Password Registration, Phone+Password Login, Firebase, Guest) ----------

class SendOtpIn(BaseModel):
    phone: str
    mode: Literal["register", "login"] = "register"
    full_name: str | None = None
    language: str | None = None
    state: str | None = None


class VerifyOtpIn(BaseModel):
    phone: str
    code: str


class RegisterIn(BaseModel):
    phone: str
    password: str
    full_name: str | None = None
    language: str | None = None
    state: str | None = None
    verification_token: str | None = None


class LoginIn(BaseModel):
    phone: str
    password: str


class FirebaseSessionIn(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    language: str | None = None
    state: str | None = None


@router.post("/auth/send-otp")
def send_otp(body: SendOtpIn):
    if login_mode() == "off":
        raise HTTPException(404, "Login is switched off.")
    try:
        phone = normalize_phone(body.phone)
    except ValueError as e:
        raise HTTPException(400, str(e))

    pending_profile: dict = {}
    if body.mode == "register":
        if phone in _users_by_phone:
            raise HTTPException(409, "This phone number is already registered. Please log in with your password.")
        name = re.sub(r"\s+", " ", (body.full_name or "").strip())
        if len(name) < 2 or len(name) > 80:
            raise HTTPException(400, "Please enter your full name (2 to 80 characters).")
        pending_profile = {
            "name": name,
            "language": _normalize_lang(body.language),
            "state": _normalize_state(body.state),
        }

    now = _now()
    history = [ts for ts in _otp_sends.get(phone, []) if now - ts < OTP_WINDOW_SECONDS]
    if history:
        since_last = now - history[-1]
        if since_last < OTP_COOLDOWN_SECONDS:
            wait = max(1, math.ceil(OTP_COOLDOWN_SECONDS - since_last))
            raise HTTPException(
                429,
                detail=f"Please wait {wait} seconds before requesting another OTP.",
                headers={"Retry-After": str(wait)},
            )
    if len(history) >= OTP_WINDOW_MAX:
        raise HTTPException(429, "Too many OTP requests. Please wait a few minutes and try again.")

    otp = _generate_otp()
    salt = secrets.token_bytes(16)
    _otp_challenges[phone] = {
        "salt": salt,
        "otp_hash": _hash_otp(otp, salt),
        "expires_at": now + OTP_TTL_SECONDS,
        "attempts": 0,
        "mode": body.mode,
        "pending_profile": pending_profile,
    }
    history.append(now)
    _otp_sends[phone] = history

    # Never expose OTP codes in API responses or client UI.
    return {
        "ok": True,
        "phone_hint": phone[-4:],
        "expires_in": OTP_TTL_SECONDS,
        "cooldown": OTP_COOLDOWN_SECONDS,
    }


@router.post("/auth/verify-otp")
def verify_otp(body: VerifyOtpIn):
    if login_mode() == "off":
        raise HTTPException(404, "Login is switched off.")
    try:
        phone = normalize_phone(body.phone)
    except ValueError as e:
        raise HTTPException(400, str(e))
    code = (body.code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise HTTPException(400, "Enter the 6-digit OTP code.")

    challenge = _otp_challenges.get(phone)
    if not challenge:
        raise HTTPException(400, "No active OTP for this number. Please request a new code.")

    now = _now()
    if now > challenge["expires_at"]:
        _otp_challenges.pop(phone, None)
        raise HTTPException(400, "OTP has expired. Please request a new code.")

    if challenge["attempts"] >= OTP_MAX_ATTEMPTS:
        _otp_challenges.pop(phone, None)
        raise HTTPException(429, "Too many wrong attempts. Please request a new OTP.")

    candidate_hash = _hash_otp(code, challenge["salt"])
    if not hmac.compare_digest(candidate_hash, challenge["otp_hash"]):
        challenge["attempts"] += 1
        remaining = OTP_MAX_ATTEMPTS - challenge["attempts"]
        if remaining <= 0:
            _otp_challenges.pop(phone, None)
            raise HTTPException(429, "Too many wrong attempts. Please request a new OTP.")
        raise HTTPException(400, f"Incorrect OTP. {remaining} tries left.")

    # Single-use OTP verified: issue short-lived signed verification token for password step
    _otp_challenges.pop(phone, None)
    vtoken = _sign_verified_phone(phone, challenge.get("pending_profile") or {}, now=now)
    return {
        "ok": True,
        "verified": True,
        "phone_hint": phone[-4:],
        "verification_token": vtoken,
    }


@router.post("/auth/register")
async def register_account(body: RegisterIn, request: Request, response: Response,
                           authorization: str = Header(default="")):
    """Completes registration after mobile OTP verification (Firebase or backend OTP) by setting a password."""
    if login_mode() == "off":
        raise HTTPException(404, "Registration is switched off.")
    try:
        phone = normalize_phone(body.phone)
    except ValueError as e:
        raise HTTPException(400, str(e))

    password = body.password or ""
    if len(password) < PASSWORD_MIN_LEN or len(password) > PASSWORD_MAX_LEN:
        raise HTTPException(400, f"Password must be between {PASSWORD_MIN_LEN} and {PASSWORD_MAX_LEN} characters.")

    if phone in _users_by_phone:
        raise HTTPException(409, "This phone number is already registered. Please log in with your password.")

    verified_meta: dict = {}
    if authorization.startswith("Bearer ") and login_mode() == "sms":
        try:
            uid = await run_in_threadpool(verify_token, authorization[7:])
        except Exception:
            raise HTTPException(401, "Your Firebase verification expired. Please verify your mobile number again.")
        mode = "firebase"
    else:
        verified_meta = _read_verified_phone(body.verification_token, phone)
        if not verified_meta:
            raise HTTPException(401, "Please verify your mobile number with OTP before setting a password.")
        uid = _uid_for_phone(phone)
        mode = "password"

    name = re.sub(r"\s+", " ", (body.full_name or verified_meta.get("name") or "").strip())
    if len(name) < 2 or len(name) > 80:
        raise HTTPException(400, "Please enter your full name (2 to 80 characters).")

    lang = _normalize_lang(body.language or verified_meta.get("language"))
    state = _normalize_state(body.state or verified_meta.get("state"))
    record = {
        "uid": uid,
        "name": name,
        "phone_hint": phone[-4:],
        "language": lang,
        "state": state,
        "mode": mode,
        "password_hash": hash_password(password),
    }
    _users[uid] = record
    _users_by_phone[phone] = uid
    public = _public_user(record)
    _set_session_cookie(response, request, public)
    return {"ok": True, "user": public}


@router.post("/auth/login")
def login_with_password(body: LoginIn, request: Request, response: Response):
    """Returning login using phone number + password -> signed HttpOnly session cookie."""
    if login_mode() == "off":
        raise HTTPException(404, "Login is switched off.")
    try:
        phone = normalize_phone(body.phone)
    except ValueError as e:
        raise HTTPException(400, str(e))
    password = body.password or ""
    if not password:
        raise HTTPException(400, "Please enter your password.")

    now = _now()
    fails = [ts for ts in _login_failures.get(phone, []) if now - ts < LOGIN_WINDOW_SECONDS]
    if len(fails) >= LOGIN_MAX_ATTEMPTS:
        raise HTTPException(429, "Too many failed login attempts. Please wait a few minutes and try again.")

    uid = _users_by_phone.get(phone)
    record = _users.get(uid) if uid else None
    if not record or not verify_password(password, record.get("password_hash", "")):
        fails.append(now)
        _login_failures[phone] = fails
        if len(fails) >= LOGIN_MAX_ATTEMPTS:
            raise HTTPException(429, "Too many failed login attempts. Please wait a few minutes and try again.")
        raise HTTPException(401, "Invalid phone number or password.")

    _login_failures.pop(phone, None)
    public = _public_user(record)
    _set_session_cookie(response, request, public)
    return {"ok": True, "user": public}


@router.post("/auth/firebase")
async def firebase_session(body: FirebaseSessionIn, request: Request, response: Response,
                           authorization: str = Header(default="")):
    """Exchanges a verified Google Firebase ID token for a signed HttpOnly session cookie."""
    if login_mode() != "sms":
        raise HTTPException(404, "Firebase phone login is not enabled.")
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing Firebase token.")
    try:
        uid = await run_in_threadpool(verify_token, authorization[7:])
    except Exception:
        raise HTTPException(401, "Your Firebase login has expired. Please log in again.")

    existing = _users.get(uid, {})
    name = re.sub(r"\s+", " ", (body.full_name or "").strip())[:80]
    hint = ""
    if body.phone:
        digits = re.sub(r"\D", "", body.phone)
        hint = digits[-4:] if len(digits) >= 4 else ""
    record = {
        **existing,
        "uid": uid,
        "name": name or existing.get("name") or "",
        "phone_hint": hint or existing.get("phone_hint") or "",
        "language": _normalize_lang(body.language) if body.language else (existing.get("language") or "en"),
        "state": _normalize_state(body.state) if body.state else (existing.get("state") or ""),
        "mode": "firebase",
    }
    _users[uid] = record
    public = _public_user(record)
    _set_session_cookie(response, request, public)
    return {"ok": True, "user": public}


@router.post("/auth/guest")
def enter_guest(request: Request, response: Response):
    """Grants a signed HttpOnly guest pass cookie when GUEST_LINK is enabled."""
    if login_mode() == "off":
        return {"ok": True, "guest": True}
    if not guest_link():
        raise HTTPException(403, "Guest access is turned off.")
    token = _sign_token({"typ": "guest", "exp": int(_now()) + GUEST_TTL_SECONDS})
    response.set_cookie(
        key=GUEST_COOKIE,
        value=token,
        max_age=GUEST_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        path="/",
    )
    return {"ok": True, "guest": True}


@router.get("/auth/session")
def get_session(request: Request):
    user = session_from_request(request)
    return {"authenticated": bool(user), "user": user}


@router.post("/auth/logout")
def logout_session(response: Response):
    response.delete_cookie(key=SESSION_COOKIE, path="/")
    response.delete_cookie(key=GUEST_COOKIE, path="/")
    return {"ok": True}


# ---------- What a finished check looks like ----------

def known_documents(names: list[str] | None) -> list[str]:
    """Only document names the app itself uses, so nothing else reaches the agents' state."""
    return [d for d in dict.fromkeys(names or []) if d in DOCUMENTS]


def check_record(state: dict) -> dict | None:
    """The part of a finished check worth remembering, or None if no scheme was found."""
    schemes = [{"id": c["id"], "label": c["label"]} for c in report.build_cards(state) if c["label"] in SAVED_LABELS]
    if not schemes:
        return None
    profile = rules.derive(state.get("profile") or {})
    items = render.checklist(state)
    return {"state": profile.get("state") if profile.get("state") in render.STATE_TEXT else None,
            "situation": profile.get("situation") if profile.get("situation") in rules.REQUIRED else None,
            "schemes": schemes, "documents": [d["document"] for d in items],
            "documents_have": [d["document"] for d in items if d["status"] == "Have"]}


# ---------- Page data ----------

@router.get("/account/config")
def config():
    mode, on = login_mode(), features()
    out = {"features": on, "login": mode, "guest": mode != "off" and guest_link(), "firebase": firebase_config() if mode == "sms" else None}
    if "history" in on:
        out["schemes"] = {s["id"]: {"name": s["name"], "url": s.get("source_url"), "status": s.get("status", "active")}
                          for s in rules.SCHEMES.values()}
        out["documents"] = {d: {lang: render.doc_name(d, lang) for lang in ("en", "te", "hi")} for d in sorted(DOCUMENTS)}
        out["states"] = {k: dict(zip(("en", "te", "hi"), v)) for k, v in render.STATE_TEXT.items()}
        out["labels"] = {k: dict(zip(("en", "te", "hi"), render.LABELS[k])) for k in SAVED_LABELS}
    return out


def current_news(today: datetime.date | None = None) -> list[dict]:
    """News in order: last dates still to come (soonest first), then everything else, newest first."""
    today = today or datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date()
    open_, rest = [], []
    for n in NEWS["items"]:
        if n["deadline"]:
            if datetime.date.fromisoformat(n["deadline"]) >= today:
                open_.append(n)
        else:
            rest.append(n)
    return sorted(open_, key=lambda n: n["deadline"]) + sorted(rest, key=lambda n: n["date"], reverse=True)


@router.get("/news")
def news():
    if "news" not in features():
        raise HTTPException(404, "News is switched off.")
    return {"checked_on": NEWS["checked_on"], "items": current_news()}


# ---------- Signed-in storage (Google Firebase Auth + Google Cloud Firestore) ----------

class SavedScheme(BaseModel):
    id: str
    label: str

    @field_validator("id")
    @classmethod
    def known_scheme(cls, v):
        if v not in rules.SCHEMES:
            raise ValueError("unknown scheme")
        return v

    @field_validator("label")
    @classmethod
    def known_label(cls, v):
        if v not in SAVED_LABELS:
            raise ValueError("unknown label")
        return v


class Check(BaseModel):
    id: str = Field(pattern=r"^[0-9a-f-]{8,40}$")
    at: datetime.datetime
    state: str | None = None
    situation: str | None = None
    sample: bool = False
    schemes: list[SavedScheme] = Field(max_length=60)
    documents: list[str] = Field(default=[], max_length=80)

    @field_validator("state")
    @classmethod
    def known_state(cls, v):
        return v if v in render.STATE_TEXT else None

    @field_validator("situation")
    @classmethod
    def known_situation(cls, v):
        return v if v in rules.REQUIRED else None

    @field_validator("documents")
    @classmethod
    def known_docs(cls, v):
        return known_documents(v)


class Record(BaseModel):
    checks: list[Check] = Field(default=[], max_length=MAX_CHECKS)
    have: list[str] = Field(default=[], max_length=200)

    @field_validator("have")
    @classmethod
    def known_docs(cls, v):
        return known_documents(v)


def verify_token(token: str) -> str:
    """The Firebase user id for a valid sign-in token. Google's library checks signature, expiry and project."""
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token
    project = firebase_config()["projectId"]
    claims = id_token.verify_firebase_token(token, google_requests.Request(), audience=project)
    if not claims or claims.get("iss") != f"https://securetoken.google.com/{project}" or not claims.get("sub"):
        raise ValueError("not a sign-in token for this app")
    return claims["sub"]


async def signed_in(authorization: str = Header(default="")) -> str:
    if login_mode() != "sms":  # the demo/local mode never reaches Firestore stored data
        raise HTTPException(404, "Accounts are not switched on.")
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please log in.")
    try:
        return await run_in_threadpool(verify_token, authorization[7:])
    except Exception:
        raise HTTPException(401, "Your login has expired. Please log in again.")


class FirestoreStore:
    """One small Firestore document per person, through the REST API with Cloud Run's own service account."""

    def __init__(self):
        self._session = None

    def _request(self, method: str, uid: str, **kw):
        host = os.getenv("FIRESTORE_EMULATOR_HOST")  # set only for local tests
        if self._session is None:
            if host:
                self._session = httpx.Client(headers={"Authorization": "Bearer owner"})
            else:
                import google.auth
                from google.auth.transport.requests import AuthorizedSession
                creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"])
                self._session = AuthorizedSession(creds)
        base = f"http://{host}" if host else "https://firestore.googleapis.com"
        r = self._session.request(method, f"{base}/v1/projects/{firebase_config()['projectId']}"
                                          f"/databases/(default)/documents/people/{uid}", timeout=10, **kw)
        if r.status_code == 404 and method != "PATCH":
            return None
        r.raise_for_status()
        return r.json()

    def get(self, uid: str) -> dict | None:
        doc = self._request("GET", uid)
        return json.loads(doc["fields"]["record"]["stringValue"]) if doc else None

    def put(self, uid: str, record: dict) -> None:
        self._request("PATCH", uid, json={"fields": {
            "record": {"stringValue": json.dumps(record, ensure_ascii=False)},
            "updated": {"timestampValue": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}}})

    def delete(self, uid: str) -> None:
        self._request("DELETE", uid)


store = FirestoreStore()


async def _stored(fn, *args):
    try:
        return await run_in_threadpool(fn, *args)
    except Exception:
        log.exception("Saved data could not be reached")
        raise HTTPException(503, "Your saved data can't be reached right now. Please try again later.")


@router.get("/account/data")
async def get_data(uid: str = Depends(signed_in)):
    return await _stored(store.get, uid) or Record().model_dump(mode="json")


@router.put("/account/data", status_code=204)
async def put_data(body: Record, uid: str = Depends(signed_in)):
    await _stored(store.put, uid, body.model_dump(mode="json"))
    return Response(status_code=204)


@router.delete("/account/data", status_code=204)
async def delete_data(uid: str = Depends(signed_in)):
    await _stored(store.delete, uid)
    return Response(status_code=204)
