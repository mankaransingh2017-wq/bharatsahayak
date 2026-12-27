"""Around the chat: the login screen people see first, past checks ("My schemes"), a document tick-list and news.

Kept apart from the agents on purpose. With ACCOUNT_FEATURES empty, the page and the chat work as before.

Where data lives:
- As a guest, and with the demo login, past checks and ticks stay in the person's own browser.
- With LOGIN_MODE=sms, Firebase sends and checks the code, and the same small record is kept in Firestore under
  the Firebase user id, because Cloud Run's own disk does not last.
A record holds only the date, state, situation, scheme ids with their status, and document names. It never holds
the person's words, income, phone number, ID numbers or files.
"""
import datetime
import json
import logging
import os
import pathlib
from zoneinfo import ZoneInfo

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from . import render, report, rules

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

ALL_FEATURES = ("history", "news", "login")
MAX_CHECKS = 30
SAVED_LABELS = ("Verified", "Verify")  # the person passes the rules; "Verify" also needs a check at the office
NEWS = json.loads(pathlib.Path(__file__).with_name("news.json").read_text(encoding="utf-8"))
DOCUMENTS = {rules.canonical_document(d) for s in rules.SCHEMES.values() for d in s.get("documents", [])}


def features() -> list[str]:
    wanted = os.getenv("ACCOUNT_FEATURES", ",".join(ALL_FEATURES)).split(",")
    return [f for f in ALL_FEATURES if f in {w.strip() for w in wanted}]


def firebase_config() -> dict | None:
    """The web app's public Firebase settings (these are identifiers, not secrets), or None if incomplete."""
    project, key, app_id = (os.getenv(k, "").strip() for k in
                            ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID"))
    if not (project and key and app_id):
        return None
    return {"apiKey": key, "projectId": project, "appId": app_id, "authDomain": f"{project}.firebaseapp.com"}


def login_mode() -> str:
    """'sms' only when it was asked for and is fully set up. Anything else is the labelled demo."""
    if "login" not in features():
        return "off"
    if os.getenv("LOGIN_MODE", "demo").strip().lower() == "sms":
        if firebase_config():
            return "sms"
        log.warning("LOGIN_MODE=sms but the FIREBASE_ settings are incomplete, so the demo login is shown")
    return "demo"


def guest_link() -> bool:
    """Whether the login screen offers 'Continue as guest'. GUEST_LINK=off removes it."""
    return os.getenv("GUEST_LINK", "on").strip().lower() not in ("off", "false", "0", "no")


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


# ---------- Signed-in storage (LOGIN_MODE=sms only) ----------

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
    if login_mode() != "sms":  # the demo login proves nothing, so it never reaches stored data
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
