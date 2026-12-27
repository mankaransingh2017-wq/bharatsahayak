"""Checks the streaming chat endpoint with a stand-in for the agents (no Gemini calls, no key needed)."""
import json
import os

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

from fastapi.testclient import TestClient
from google.adk.events import Event, EventActions
from google.genai import types

import server
from bharat_sahayak import rules, tools
from tests.test_rules import LAKSHMI


VERIFY = True


async def fake_run_async(user_id, session_id, new_message):
    session = await server.sessions.get_session(app_name=server.APP_NAME, user_id=user_id, session_id=session_id)
    call = types.FunctionCall(id="c1", name="intake_eligibility_agent", args={"request": "x"})
    yield Event(author="bharat_sahayak", content=types.Content(role="model", parts=[types.Part(function_call=call)]))

    class TC:
        state = {}
    TC.state["matches"] = rules.match(LAKSHMI)
    if VERIFY:  # the Verifier checked every eligible scheme
        for m in TC.state["matches"]:
            if m["status"] == "eligible":
                tools.check_end_date(m["id"], TC)
    # Save state the way ADK does: through an event's state_delta
    await server.sessions.append_event(session, Event(author="test", actions=EventActions(state_delta=TC.state)))
    resp = types.FunctionResponse(id="c1", name="intake_eligibility_agent", response={"result": "ok"})
    yield Event(author="bharat_sahayak", content=types.Content(role="user", parts=[types.Part(function_response=resp)]))
    yield Event(author="bharat_sahayak", content=types.Content(role="model", parts=[types.Part(text="Here are your schemes.")]))


def test_stream_reports_agents_and_cards(monkeypatch):
    monkeypatch.setattr(server.runner, "run_async", fake_run_async)
    r = TestClient(server.app).post("/api/chat/stream", json={"text": "hello"})
    events = [json.loads(line) for line in r.text.splitlines() if line.strip()]
    kinds = [e["type"] for e in events]
    assert kinds == ["start", "agent_start", "agent_done", "done"]
    done = events[-1]
    assert done["reply"] == "Here are your schemes."
    assert {c["id"]: c["label"] for c in done["cards"]}["PMFME"] == "Verify"
    assert done["timings"][0]["agent"] == "intake_eligibility_agent"


def test_daily_cap(monkeypatch):
    monkeypatch.setattr(server, "DAILY_LIMIT", 0)
    r = TestClient(server.app).post("/api/chat", json={"text": "hello"})
    assert r.status_code == 429 and "midnight IST" in r.json()["detail"]


def test_server_starts_and_reports_health_without_a_key(monkeypatch):
    import server
    from fastapi.testclient import TestClient
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    r = TestClient(server.app).get("/healthz").json()
    assert r["ok"] and r["key_configured"] is False and r["version"]


def test_no_cards_before_the_verifier_has_checked(monkeypatch):
    """A busy turn where only the intake ran must not show unchecked cards as if they were results."""
    global VERIFY
    monkeypatch.setattr(server.runner, "run_async", fake_run_async)
    VERIFY = False
    try:
        r = TestClient(server.app).post("/api/chat/stream", json={"text": "hello"})
    finally:
        VERIFY = True
    done = [json.loads(line) for line in r.text.splitlines() if line.strip()][-1]
    assert done["cards"] == []


def test_speak_sends_only_the_reply_and_keeps_the_wav(monkeypatch):
    import io, wave
    import server
    sent = {}
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b"\0\0" * 10)
    wav = buf.getvalue()

    class Models:
        async def generate_content(self, model, contents, config):
            sent.update(contents=contents, config=config)
            part = type("P", (), {"inline_data": type("D", (), {"data": wav})()})()
            return type("R", (), {"candidates": [type("C", (), {"content": type("X", (), {"parts": [part]})()})()]})()

    fake = type("Client", (), {"aio": type("A", (), {"models": Models()})()})()
    monkeypatch.setattr(server, "voice_client", lambda: fake)
    r = TestClient(server.app).post("/api/speak", json={"text": "नमस्ते"})
    assert r.status_code == 200 and r.content == wav  # one header, not two
    part = sent["contents"][0]["parts"][0]
    assert part["text"] == "नमस्ते" and part["speech_metadata"] == {"style": "warm and clear"}
    assert sent["config"]["speech_config"] == {"voice_config": {"voice": "Kore"}}
    assert server.as_wav(b"\0\0" * 4)[:4] == b"RIFF"


def test_cards_sent_again_when_a_photo_only_changes_the_documents(monkeypatch):
    # second turn: same schemes, a list was built again (documents changed) -> cards must still be sent
    monkeypatch.setattr(server.runner, "run_async", fake_run_async)
    client = TestClient(server.app)
    first = [json.loads(x) for x in client.post("/api/chat/stream", json={"text": "hello"}).text.splitlines() if x.strip()][-1]
    assert first["cards"]

    async def photo_turn(user_id, session_id, new_message):
        yield Event(author="bharat_sahayak", content=types.Content(role="model", parts=[types.Part(text="Updated.")]),
                    custom_metadata={"report": "built-from-tool-results"})
    monkeypatch.setattr(server.runner, "run_async", photo_turn)
    second = [json.loads(x) for x in client.post("/api/chat/stream", json={"session_id": first["session_id"],
              "text": "I showed a document photo: Aadhaar card (clear)."}).text.splitlines() if x.strip()][-1]
    assert second["cards"] and second["documents"]


def _quota_error(day=True):
    from google.genai import errors as gerrors
    msg = "Quota exceeded for metric GenerateRequestsPerDayPerProjectPerModel-FreeTier" if day else "busy"
    return gerrors.ClientError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": msg}})


def test_mic_and_photo_use_the_backup_model(monkeypatch):
    from bharat_sahayak import agent
    agent.Pace.calls.clear()
    agent.Pace.blocked_until.clear()
    used = []

    class Models:
        async def generate_content(self, model, contents, config):
            used.append(model)
            if model == agent.FAST_MODELS[0]:
                raise _quota_error()
            body = '{"text": "నమస్తే", "language": "te"}' if "Transcribe" in str(contents[-1]) else \
                '{"document_type": "Aadhaar card", "readable": true, "note": ""}'
            return type("R", (), {"text": body})()

    monkeypatch.setattr(server, "gemini", lambda: type("C", (), {"aio": type("A", (), {"models": Models()})()})())
    client = TestClient(server.app)
    r = client.post("/api/transcribe", files={"audio": ("a.wav", b"RIFF0000", "audio/wav")})
    assert r.status_code == 200 and r.json()["text"] == "నమస్తే"
    assert used == [agent.FAST_MODELS[0], agent.FAST_MODELS[1]]
    r = client.post("/api/detect-document", files={"photo": ("p.jpg", b"\xff\xd8", "image/jpeg")})
    assert r.status_code == 200 and r.json()["document_type"] == "Aadhaar card"
    assert used[-1] == agent.FAST_MODELS[1]   # the used-up model is not called again until the reset
    agent.Pace.blocked_until.clear()


def test_voice_limit_fails_fast_so_the_page_uses_the_device_voice(monkeypatch):
    from bharat_sahayak import agent
    agent.Pace.calls.clear()
    agent.Pace.blocked_until.clear()
    calls = []

    class Models:
        async def generate_content(self, model, contents, config):
            calls.append(model)
            raise _quota_error()

    monkeypatch.setattr(server, "voice_client", lambda: type("C", (), {"aio": type("A", (), {"models": Models()})()})())
    client = TestClient(server.app)
    assert client.post("/api/speak", json={"text": "hello"}).status_code == 503
    assert client.post("/api/speak", json={"text": "hello again"}).status_code == 503
    assert len(calls) == 1   # after the daily limit, no more calls until the reset
    agent.Pace.blocked_until.clear()
