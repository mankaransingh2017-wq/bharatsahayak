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
