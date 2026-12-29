"""BharatSahayak web server: the mobile page plus a small JSON API around the ADK agents.
Run locally:  uvicorn server:app --reload --port 8080"""
import asyncio
import datetime
import io
import json
import os
import time
import uuid
import wave
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()  # reads GOOGLE_API_KEY from .env before the agents are created

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from google.adk.events import Event, EventActions
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import errors, types
from pydantic import BaseModel

from bharat_sahayak import account, apply_kit, benefits, languages, render, report, review, spotlights
from bharat_sahayak import agent as agents
from bharat_sahayak.agent import root_agent

APP_NAME = "bharat_sahayak"
VERSION = open(os.path.join(os.path.dirname(__file__), "VERSION")).read().strip()
FAST_MODEL = os.getenv("AGENT_MODEL", "gemini-3.5-flash-lite")  # transcription and photo check
TTS_MODEL = os.getenv("TTS_MODEL", "gemini-3.8-flash-tts")

# Daily cap on API calls, so public judging can't run up the bill. Counts live in memory, which is
# exact because the service runs as a single instance (--max-instances 1). Resets at midnight IST.
DAILY_LIMIT = int(os.getenv("DAILY_REQUEST_LIMIT", "400"))
usage = {"day": None, "count": 0}


def daily_cap():
    today = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if usage["day"] != today:
        usage.update(day=today, count=0)
    if usage["count"] >= DAILY_LIMIT:
        raise HTTPException(429, "Today's demo limit has been reached. Please try again after midnight IST.")
    usage["count"] += 1


app = FastAPI(title="BharatSahayak")
app.include_router(account.router)  # past checks, documents, news and login; all optional
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.middleware("http")
async def revalidate_static_assets(request: Request, call_next):
    """Ensure browsers never serve stale cached CSS/JS across reloads or updates (fonts remain cacheable)."""
    resp = await call_next(request)
    path = request.url.path
    if path.startswith("/static/") and path.endswith((".css", ".js")):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp
sessions = InMemorySessionService()
runner = Runner(app_name=APP_NAME, agent=root_agent, session_service=sessions)
_client = None


def gemini() -> genai.Client:
    """Created on first use, so the server starts (and /healthz answers) even before a key is set."""
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


class ChatIn(BaseModel):
    session_id: str | None = None
    text: str
    documents_have: list[str] | None = None  # documents the person ticked earlier; used when a chat starts
    lang: str | None = None  # the language picked on the page; it decides the reply, cards and voice


@app.get("/healthz")
def healthz():
    return {"ok": True, "key_configured": bool(os.getenv("GOOGLE_API_KEY")), "version": VERSION,
            "requests_today": usage["count"], "daily_limit": DAILY_LIMIT}


@app.get("/")
def index(request: Request):
    if account.login_mode() != "off" and not account.has_gate_access(request):
        html = open("static/auth.html", encoding="utf-8").read()
        resp = HTMLResponse(html, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
        # Proactively drop stale/invalid cookies (e.g. after a server restart) so normal browsers match incognito.
        if account.SESSION_COOKIE in request.cookies:
            resp.delete_cookie(key=account.SESSION_COOKIE, path="/")
        if account.GUEST_COOKIE in request.cookies:
            resp.delete_cookie(key=account.GUEST_COOKIE, path="/")
        return resp
    html = open("static/index.html", encoding="utf-8").read()
    return HTMLResponse(html, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})


AGENT_NAMES = {
    "intake_eligibility_agent": "Eligibility agent: checking the rules",
    "document_assistant_agent": "Document agent: building your checklist",
    "scheme_verifier_agent": "Verifier agent: checking official sources and dates",
}


async def remember_language(session, lang: str | None, text: str = ""):
    """Saves the language picked on the page (or clears it when none is sent), for the agents and the report.
    A message in another offered language's script switches to that language; the done event tells the page."""
    code = languages.for_message(lang, text)
    note = (f"The user chose to talk in {languages.name(code)} ({languages.ALL[code][1]}). Reply ONLY in "
            f"{languages.name(code)}, in its own script, whatever language they type in.") if code else ""
    if session.state.get("chosen_language") == code and session.state.get("chosen_language_note", "") == note:
        return session
    await sessions.append_event(session, Event(author="page", actions=EventActions(
        state_delta={"chosen_language": code, "chosen_language_note": note})))
    return await sessions.get_session(app_name=APP_NAME, user_id="web", session_id=session.id)


@app.get("/api/languages")
def list_languages():
    """The languages people can pick, with the page's words in each."""
    return {"languages": [{**l, "ui": render.ui(l["code"])} for l in languages.offered()]}


@app.get("/api/spotlights")
def get_spotlights(lang: str = "en"):
    """Curated scheme spotlights backed strictly by bharat_sahayak/schemes.json."""
    return spotlights.build_spotlights(lang)


async def run_turn(body: ChatIn):
    """Runs one chat turn and yields progress events as they really happen, then a final 'done' event.
    Each sub-agent start and finish comes from ADK's own function_call / function_response events."""
    t0 = time.perf_counter()
    sid = body.session_id or str(uuid.uuid4())
    session = await sessions.get_session(app_name=APP_NAME, user_id="web", session_id=sid)
    if not session:
        have = account.known_documents(body.documents_have)
        session = await sessions.create_session(app_name=APP_NAME, user_id="web", session_id=sid,
                                                state={"documents_have": have} if have else None)
    session = await remember_language(session, body.lang, body.text)
    before = json.dumps(session.state.get("matches"), sort_keys=True)
    cards_before = json.dumps(report.build_cards(session.state) if render.verified(session.state) else [],
                              sort_keys=True)
    msg = types.Content(role="user", parts=[types.Part(text=body.text)])
    reply, agents_used, started, timings, models, built = "", [], {}, [], [], False
    yield {"type": "start", "session_id": sid}
    async for event in runner.run_async(user_id="web", session_id=sid, new_message=msg):
        for call in event.get_function_calls() or []:
            agents_used.append(call.name)
            started[call.id] = (call.name, time.perf_counter())
            yield {"type": "agent_start", "agent": call.name,
                   "label": AGENT_NAMES.get(call.name, call.name), "at": round(time.perf_counter() - t0, 1)}
        for resp in event.get_function_responses() or []:
            name, t = started.pop(resp.id, (resp.name, t0))
            secs = round(time.perf_counter() - t, 1)
            timings.append({"agent": name, "seconds": secs})
            yield {"type": "agent_done", "agent": name, "label": AGENT_NAMES.get(name, name), "seconds": secs}
        built = built or (event.custom_metadata or {}).get("report") == "built-from-tool-results"
        answered = (event.custom_metadata or {}).get("answered_by")
        if answered and answered not in models:
            models.append(answered)
        if event.content and event.content.parts and not event.partial and not event.get_function_calls():
            text = "".join(p.text or "" for p in event.content.parts if not getattr(p, "thought", False))
            if text.strip():
                reply = text  # keep the last real text, in case the final event comes back empty
    session = await sessions.get_session(app_name=APP_NAME, user_id="web", session_id=sid)
    matches = session.state.get("matches")
    changed = json.dumps(matches, sort_keys=True) != before
    # Cards only once the Verifier has checked the schemes; before that they would be unchecked guesses.
    cards = report.build_cards(session.state) if render.verified(session.state) else []
    if not reply.strip():
        reply = ("Here is what I checked for you. Each scheme is shown in a card below with its official link."
                 if cards else "Sorry, I could not finish my answer. Please send your message again.")
    # Gemini 4 double-checks the report in the background; the page asks for the result later.
    lang = session.state.get("chosen_language") or session.state.get("reply_language", "en")
    review_id = review.start(reply, session.state, gemini()) if built else None
    send_cards = built or json.dumps(cards, sort_keys=True) != cards_before
    localized_cards = render.localize_cards(cards, lang, session.state.get("profile")) if send_cards else []
    if localized_cards:
        apply_kit.attach(localized_cards, session.state, lang)
        spotlights.enrich_cards(localized_cards, session.state, lang)
    yield {
        "type": "done", "session_id": sid, "review_id": review_id, "reply": reply, "agents_used": agents_used,
        # "How I decided": the rules engine's own pass/fail output, sent only when it changed this turn.
        "decisions": matches if changed else None,
        # Report cards from real tool output (rules engine + Verifier), labelled Verified / Verify / ...
        # Sent when a list was built this turn (e.g. a photo changed only the documents) or the cards changed.
        "cards": localized_cards,
        "language": lang, "ui": render.ui(lang),
        "documents": render.documents(session.state, lang) if cards else [],
        # Money the person keeps from schemes they can apply for now, only where adding up is honest
        "total": benefits.total(cards, session.state.get("profile") or {}, lang) if cards else None,
        # The short record "My schemes" keeps: scheme ids, status, state and document names only
        "check": account.check_record(session.state) if cards else None,
        # Gemini's own short text (intro, questions, next steps) without the code-built list, when a list was built
        "intro": session.state.get("reply_intro") if built else None,
        "timings": timings, "total_seconds": round(time.perf_counter() - t0, 1),
        "answered_by": models,  # which Gemini model(s) wrote the main agent's answers this turn
    }


@app.get("/api/review/{review_id}")
def get_review(review_id: str):
    """The background Gemini 4 check of a report: pending, done (agrees / issues, model, seconds) or failed."""
    return review.results.get(review_id, {"status": "unknown"})


def _friendly(e: Exception) -> tuple[int, str]:
    if "No API key" in str(e):
        return 503, "The Gemini API key is not set on the server yet."
    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
        return 429, "Free-tier limit reached. Wait a minute and try again."
    return 500, f"{type(e).__name__}: {str(e)[:300]}"


@app.post("/api/chat", dependencies=[Depends(daily_cap)])
async def chat(body: ChatIn):
    """One JSON answer at the end (used by tests and as a fallback)."""
    try:
        async for ev in run_turn(body):
            if ev["type"] == "done":
                ev.pop("type")
                return ev
    except Exception as e:
        raise HTTPException(*_friendly(e))


@app.post("/api/chat/stream", dependencies=[Depends(daily_cap)])
async def chat_stream(body: ChatIn):
    """Same turn, streamed as one JSON object per line, so the page can show each agent live."""
    async def lines():
        try:
            async for ev in run_turn(body):
                yield json.dumps(ev, ensure_ascii=False) + "\n"
        except Exception as e:
            code, detail = _friendly(e)
            yield json.dumps({"type": "error", "status": code, "detail": detail}) + "\n"
    # No buffering by proxies, so each agent's progress line reaches the page as it happens
    return StreamingResponse(lines(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


async def fast_generate(contents, config, purpose: str):
    """One Flash-Lite call for the mic or a photo, with the same backup as the chat: if one fast model is out of
    its free limit, busy or slow, the next one in FAST_MODELS is tried (both accept audio and images)."""
    last, tried = None, []
    while len(tried) < len(agents.FAST_MODELS):
        name = await agents.Pace.acquire([m for m in agents.FAST_MODELS if m not in tried], 5)
        if name is None:
            break
        tried.append(name)
        try:
            return await asyncio.wait_for(gemini().aio.models.generate_content(
                model=name, contents=contents, config=config), agents.ATTEMPT_TIMEOUT * 2)
        except errors.APIError as e:
            last = e
            agents.log.warning("%s on %s failed: %s", purpose, name, agents.describe_error(e))
            agents.Pace.after_error(name, e)
            if e.code not in agents.RETRYABLE:
                raise
        except asyncio.TimeoutError as e:
            last = e
            agents.log.warning("%s on %s timed out", purpose, name)
    raise HTTPException(503, f"The {purpose} service is busy right now. Please try again in a minute.") from last


@app.post("/api/transcribe", dependencies=[Depends(daily_cap)])
async def transcribe(audio: UploadFile = File(...), lang: str | None = Form(None)):
    data = await audio.read()
    code = languages.chosen(lang)
    hint = f" The speaker chose {languages.name(code)}, so expect that language." if code else ""
    resp = await fast_generate(
        [types.Part.from_bytes(data=data, mime_type=audio.content_type or "audio/wav"),
         "Transcribe this speech exactly, in its original language and script." + hint +
         " Return JSON with keys text and language (a two-letter code such as te, hi, ta or en)."],
        types.GenerateContentConfig(response_mime_type="application/json"), "voice input")
    return json.loads(resp.text)


class SpeakIn(BaseModel):
    text: str
    lang: str | None = None  # the voice reads the text in its own language; kept for the page's contract


_voice_client = None


def voice_client() -> genai.Client:
    """Speech generation is served on the v1beta API (the SDK's default version rejects speechConfig)."""
    global _voice_client
    if _voice_client is None:
        _voice_client = genai.Client(http_options=types.HttpOptions(api_version="v1beta"))
    return _voice_client


def as_wav(audio: bytes) -> bytes:
    """The TTS model returns a finished WAV file; older responses were raw 24 kHz 16-bit mono PCM."""
    if audio[:4] == b"RIFF":
        return audio
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(audio)
    return buf.getvalue()


@app.post("/api/speak", dependencies=[Depends(daily_cap)])
async def speak(body: SpeakIn):
    # The voice model's free limit is small (about 10 a day). Once it is used up, or the model is busy, this answers
    # 503 at once, without calling it, and the page reads the reply with the browser's own voice instead.
    if agents.Pace.wait_for(TTS_MODEL) > 0:
        raise HTTPException(503, "Gemini voice is not available right now; using the device's voice.")
    agents.Pace.calls.setdefault(TTS_MODEL, []).append(time.monotonic())
    try:
        # Only the reply is sent as the text to read; the speaking style goes in speech_metadata, so it isn't read.
        resp = await asyncio.wait_for(voice_client().aio.models.generate_content(
            model=TTS_MODEL,
            contents=[{"role": "user", "parts": [{"text": body.text[:1500],
                                                  "speech_metadata": {"style": "warm and clear"}}]}],
            config={"response_modalities": ["AUDIO"], "speech_config": {"voice_config": {"voice": "Kore"}}},
        ), 25)
    except errors.APIError as e:
        agents.Pace.after_error(TTS_MODEL, e)
        raise HTTPException(503, "Gemini voice is not available right now; using the device's voice.") from e
    except asyncio.TimeoutError as e:
        raise HTTPException(503, "Gemini voice is slow right now; using the device's voice.") from e
    return Response(as_wav(resp.candidates[0].content.parts[0].inline_data.data), media_type="audio/wav")


PHOTO_PREFILL_CATEGORIES = frozenset({"general", "sc", "st", "obc", "sebc"})
PHOTO_PREFILL_MAX_INCOME = 10_000_000
_DETECT_BASE_PROMPT = (
    "What kind of Indian document is this (for example Aadhaar card, PAN card, bank passbook, "
    "caste certificate, project report, SHG membership proof)? Do not read out any numbers or names. "
    "Return JSON with keys document_type (short English name), readable (true/false) and note."
)
_DETECT_PREFILL_PROMPT = (
    "What kind of Indian document is this (for example Aadhaar card, PAN card, bank passbook, "
    "income certificate, caste certificate, community certificate, project report, SHG membership proof)? "
    "Return JSON with keys document_type (short English label), readable (true/false), note, and suggested_facts. "
    "Only if readable is true and the document is an income certificate, set suggested_facts to "
    "{\"annual_family_income_inr\": <yearly family income in rupees as a whole number>}. "
    "Only if readable is true and the document is a caste or community certificate, set suggested_facts to "
    "{\"category\": \"general\"|\"sc\"|\"st\"|\"obc\"|\"sebc\"}. "
    "For any other document, or if unclear, omit suggested_facts. "
    "Never read or output any other personal details or numbers."
)


def photo_prefill_enabled() -> bool:
    return os.getenv("PHOTO_PREFILL", "").strip().lower() in ("1", "true", "yes", "on")


def _extract_suggested_facts(doc_type: str, readable: bool, raw_facts) -> dict | None:
    """Strictly validates optional certificate prefill values; drops any PII, out-of-range or unknown values."""
    if not readable or not isinstance(raw_facts, dict):
        return None
    dt = doc_type.lower()
    is_income_cert = "income" in dt and "certificate" in dt
    is_caste_cert = ("caste" in dt or "community" in dt) and "certificate" in dt
    if is_income_cert:
        income = raw_facts.get("annual_family_income_inr")
        if isinstance(income, int) and not isinstance(income, bool) and 1 <= income <= PHOTO_PREFILL_MAX_INCOME:
            return {"annual_family_income_inr": income}
        return None
    if is_caste_cert:
        cat = raw_facts.get("category")
        if isinstance(cat, str):
            norm_cat = cat.strip().lower()
            if norm_cat in PHOTO_PREFILL_CATEGORIES:
                return {"category": norm_cat}
        return None
    return None


@app.post("/api/detect-document", dependencies=[Depends(daily_cap)])
async def detect_document_type(photo: UploadFile = File(...)):
    data = await photo.read()  # kept in memory only, never saved
    prefill = photo_prefill_enabled()
    prompt = _DETECT_PREFILL_PROMPT if prefill else _DETECT_BASE_PROMPT
    resp = await fast_generate(
        [types.Part.from_bytes(data=data, mime_type=photo.content_type or "image/jpeg"), prompt],
        types.GenerateContentConfig(response_mime_type="application/json"), "photo check")
    raw = json.loads(resp.text)
    if not isinstance(raw, dict):
        return {"document_type": "", "readable": False, "note": ""}
    result = {
        "document_type": str(raw.get("document_type") or "").strip(),
        "readable": bool(raw.get("readable")),
        "note": str(raw.get("note") or "").strip(),
    }
    if prefill:
        facts = _extract_suggested_facts(result["document_type"], raw.get("readable") is True, raw.get("suggested_facts"))
        if facts:
            result["suggested_facts"] = facts
    return result
