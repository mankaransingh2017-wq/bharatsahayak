"""Runs a whole Lakshmi turn through the real ADK agents with a scripted stand-in for Gemini, and checks that
model errors on the last step still end in a visible reply. No API key or network needed."""
import asyncio
import pathlib
import os

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

import pytest
from google.adk.models import Gemini, LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import errors, types

from bharat_sahayak import agent, render, rules, tools
from tests.test_rules import LAKSHMI, LAKSHMI_SAYS_EN

ELIGIBLE = ["PMEGP", "MUDRA", "PMFME"]


def _call(name, **args):
    return LlmResponse(content=types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name=name, args=args))]))


def _calls(*pairs):
    return LlmResponse(content=types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name=n, args=a)) for n, a in pairs]))


def _text(t):
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=t)]))


def _done(req):
    return [p.function_response.name for c in req.contents for p in (c.parts or []) if p.function_response]


def make_fake(final):
    """final(model_name) decides what the root agent's last call does."""
    async def fake(self, req, stream=False):
        system = str(req.config.system_instruction or "")
        done = _done(req)
        if "You are BharatSahayak" in system:
            if "intake_eligibility_agent" not in done:
                yield _call("intake_eligibility_agent", request="woman, Nirmal, pickles, 4 lakh, 1 lakh")
            elif "scheme_verifier_agent" not in done:
                names = [rules.SCHEMES[i]["name"] for i in ELIGIBLE]  # the model passing names, as seen live
                yield _calls(("document_assistant_agent", {"request": f"Checklist for {names}"}),
                             ("scheme_verifier_agent", {"request": f"Verify {names}"}))
            else:
                result = final(req.model)
                if result == "hang":
                    await asyncio.sleep(3600)
                if isinstance(result, Exception):
                    raise result
                yield result
        elif "You receive facts about a user" in system:
            CALLS.append("intake")
            yield _call("collect_profile", facts=LAKSHMI)  # the helper stops after its tool: no second call
        elif "checklist_for_matches" in system:
            CALLS.append("docs")
            yield _call("checklist_for_matches")
        else:  # verifier
            CALLS.append("verifier")
            yield _call("verify_matched_schemes")
    return fake


CALLS = []


def run_turn(monkeypatch, final, main_ok=True):
    monkeypatch.setattr(Gemini, "generate_content_async", make_fake(final))
    monkeypatch.setattr(tools, "_check_page", lambda s, url: {"id": s["id"], "ok": True, "reachable": True, "url": url})
    monkeypatch.setattr(tools, "_opens", lambda url: True)
    CALLS.clear()
    agent.Pace.calls.clear()
    agent.Pace.blocked_until.clear()
    monkeypatch.setattr(agent, "PROBE_ENABLED", False)
    agent.Health.mark(main_ok)

    async def go():
        sessions = InMemorySessionService()
        runner = Runner(app_name="t", agent=agent.root_agent, session_service=sessions)
        session = await sessions.create_session(app_name="t", user_id="u")
        texts = []
        msg = types.Content(role="user", parts=[types.Part(text=LAKSHMI_SAYS_EN)])
        async for ev in runner.run_async(user_id="u", session_id=session.id, new_message=msg):
            if ev.content and ev.content.parts and not ev.get_function_calls():
                texts += [p.text for p in ev.content.parts if p.text]
        state = (await sessions.get_session(app_name="t", user_id="u", session_id=session.id)).state
        return texts, state
    return asyncio.run(go())


def test_normal_turn_saves_verifier_results_under_ids(monkeypatch):
    texts, state = run_turn(monkeypatch, lambda m: _text("Here is your report."))
    assert texts[-1].startswith("Here is your report.")
    # The full list is added in code from the tool results, every group included
    for heading in ("You can apply now", "Check first", "Not for you", "Documents", "not an approval"):
        assert heading in texts[-1]
    assert sorted(CALLS) == ["docs", "intake", "verifier"]  # one model call per helper
    assert all(f"verify_url:{i}" in state and f"verify_date:{i}" in state for i in ELIGIBLE)


def test_main_model_busy_falls_back_and_is_switched_off(monkeypatch):
    final = lambda m: errors.ServerError(503, {"error": {"code": 503, "message": "busy"}}) \
        if m == agent.ROOT_MODEL else _text("Report from fallback.")
    texts, _ = run_turn(monkeypatch, final)
    assert texts[-1].startswith("Report from fallback.")
    assert not agent.Health.usable()


def test_main_model_not_tried_until_it_answers_a_check(monkeypatch):
    calls = []
    def final(m):
        calls.append(m)
        return _text(f"answered by {m}")
    texts, _ = run_turn(monkeypatch, final, main_ok=False)
    assert texts[-1].startswith(f"answered by {agent.FALLBACK_MODEL}") and agent.ROOT_MODEL not in calls


@pytest.mark.parametrize("code", [429, 503])
def test_both_models_failing_still_shows_a_message(monkeypatch, code):
    monkeypatch.setattr(agent, "STEP_BUDGET", 3)
    texts, _ = run_turn(monkeypatch, lambda m: errors.APIError(code, {"error": {"code": code, "message": "x"}}))
    # Gemini was busy only for the last step: the real results are still shown, without the busy message
    assert texts[-1].startswith("Here is what I found for you.") and "You can apply now" in texts[-1]


def test_empty_final_answer_falls_back_then_shows_a_message(monkeypatch):
    monkeypatch.setattr(agent, "STEP_BUDGET", 3)
    texts, _ = run_turn(monkeypatch, lambda m: _text("") if m == agent.ROOT_MODEL else _text("Fallback report."))
    assert texts[-1].startswith("Fallback report.")
    texts, _ = run_turn(monkeypatch, lambda m: _text(""))
    assert texts[-1].startswith("Here is what I found for you.")


def test_one_hung_call_does_not_use_up_the_budget(monkeypatch):
    monkeypatch.setattr(agent, "MAIN_TIMEOUT", 0.2)
    monkeypatch.setattr(agent, "ATTEMPT_TIMEOUT", 0.3)
    state = {"n": 0}
    def final(m):
        if m == agent.ROOT_MODEL:
            return "hang"
        state["n"] += 1
        return "hang" if state["n"] == 1 else _text("Second try worked.")   # first Flash-Lite call hangs
    texts, _ = run_turn(monkeypatch, final)
    assert texts[-1].startswith("Second try worked.")


def test_hung_everything_shows_a_message(monkeypatch):
    monkeypatch.setattr(agent, "MAIN_TIMEOUT", 0.2)
    monkeypatch.setattr(agent, "ATTEMPT_TIMEOUT", 0.3)
    monkeypatch.setattr(agent, "STEP_BUDGET", 2)
    texts, _ = run_turn(monkeypatch, lambda m: "hang")
    assert texts[-1].startswith("Here is what I found for you.")


class _State(dict):
    def to_dict(self):
        return dict(self)


def test_reply_is_put_back_into_the_users_language(monkeypatch):
    async def fake_translate(items, language):
        return ["మీరు దరఖాస్తు చేయవచ్చు: PMEGP"] + ["అనువాదం"] * (len(items) - 1) if language == "Telugu" else None
    monkeypatch.setattr(agent, "_translate_all", fake_translate)

    class Ctx:
        user_content = types.Content(role="user", parts=[types.Part(text="నేను నిర్మల్ జిల్లాలో ఉంటాను")])
        state = _State()
    english = LlmResponse(content=types.Content(role="model", parts=[types.Part(text="You can apply now: PMEGP")]))
    out = asyncio.run(agent.finish_reply(Ctx, english))
    assert agent.script_of(out.content.parts[0].text) == "te"
    telugu = LlmResponse(content=types.Content(role="model", parts=[types.Part(text="మీరు PMEGP కి దరఖాస్తు చేయవచ్చు")]))
    assert asyncio.run(agent.finish_reply(Ctx, telugu)) is None        # already Telugu: left alone

    class En:
        user_content = types.Content(role="user", parts=[types.Part(text="I am a student in Pune")])
        state = _State()
    assert asyncio.run(agent.finish_reply(En, english)) is None        # English stays English


def test_telugu_report_is_fully_telugu_and_complete(monkeypatch):
    """Lakshmi's report in Telugu: fixed Telugu wording for headings, benefit types, documents and the
    disclaimer, every group listed, and the dead apply page replaced by where to get help."""
    texts, state = run_turn(monkeypatch, lambda m: _text("ok"))
    from bharat_sahayak import render
    st = dict(state)
    st["apply_ok:PMEGP"] = False      # as seen in testing: kviconline doesn't resolve, the PIB release does
    st["verify_url:PMEGP"] = {"id": "PMEGP", "ok": True, "reachable": True, "source_label": "PIB release, 28 Oct 2026",
                              "url": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2329819"}
    out = render.build(st, "te")
    for key in ("apply_now", "check_first", "not_for_you", "documents", "disclaimer"):
        assert render.t(key, "te") in out
    assert "ఆమోదం కాదు" in out                       # "not an approval"
    assert "Missing" not in out and "SUBSIDY" not in out and "Have" not in out
    assert "ఆధార్ కార్డు" in out and "సబ్సిడీ" in out
    assert "kviconline" not in out and "DIC" in out   # apply page down: help office instead
    assert "pib.gov.in" in out                        # the source link that was actually checked


def test_helpers_never_run_in_the_same_step_as_the_intake(monkeypatch):
    """If the model asks for all three helpers at once, only the intake runs; the other two follow together."""
    fake = make_fake(lambda m: _text("Here is your report."))
    async def eager(self, req, stream=False):
        system = str(req.config.system_instruction or "")
        if "You are BharatSahayak" in system and not _done(req):
            yield _calls(("intake_eligibility_agent", {"request": "woman, pickles"}),
                         ("document_assistant_agent", {"request": "for this person's matches"}),
                         ("scheme_verifier_agent", {"request": "for this person's matches"}))
            return
        async for r in fake(self, req, stream):
            yield r
    texts, state = run_turn(monkeypatch, lambda m: _text("Here is your report."))  # sets the other patches
    monkeypatch.setattr(Gemini, "generate_content_async", eager)
    CALLS.clear()
    async def go():
        sessions = InMemorySessionService()
        runner = Runner(app_name="t", agent=agent.root_agent, session_service=sessions)
        session = await sessions.create_session(app_name="t", user_id="u")
        out = []
        msg = types.Content(role="user", parts=[types.Part(text=LAKSHMI_SAYS_EN)])
        async for ev in runner.run_async(user_id="u", session_id=session.id, new_message=msg):
            if ev.content and ev.content.parts and not ev.get_function_calls():
                out += [p.text for p in ev.content.parts if p.text]
        return out, (await sessions.get_session(app_name="t", user_id="u", session_id=session.id)).state
    texts, state = asyncio.run(go())
    assert all(f"verify_url:{i}" in state for i in ELIGIBLE)          # the verifier saw the matches
    assert "Not checked against the official source" not in texts[-1]
    assert "Documents" in texts[-1]


def test_pacing_uses_the_second_model_and_honours_retry_delay(monkeypatch):
    agent.Pace.calls.clear(); agent.Pace.blocked_until.clear()
    monkeypatch.setattr(agent, "PER_MINUTE", 2)
    names = ["a", "b"]
    got = [asyncio.run(agent.Pace.acquire(names, 0)) for _ in range(5)]
    assert got == ["a", "a", "b", "b", None]
    e = errors.APIError(429, {"error": {"code": 429, "message": "Quota exceeded",
                                        "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo",
                                                     "retryDelay": "23s"}]}})
    assert agent.retry_delay(e) == 23.5
    agent.Pace.calls.clear(); agent.Pace.after_error("a", e)
    assert asyncio.run(agent.Pace.acquire(names, 0)) == "b"
    agent.Pace.after_error("b", errors.APIError(404, {"error": {"code": 404, "message": "not found"}}))
    assert agent.Pace.wait_for("b") > 3000
    agent.Pace.calls.clear(); agent.Pace.blocked_until.clear()


def test_reply_never_asks_for_id_numbers_or_gives_steps_before_results():
    t = agent.clean_reply("Thanks! Please share your Aadhaar number and PAN details. Which district do you live in?", True)
    assert "Aadhaar" not in t and "district" in t
    t = agent.clean_reply("దయచేసి మీ ఆధార్ నంబర్ చెప్పండి. మీ జిల్లా ఏది?", True)
    assert "ఆధార్" not in t and "జిల్లా" in t
    t = agent.clean_reply("Which state do you live in?\nNext steps:\n1. Visit the bank.\n2. Get a PAN card.", False)
    assert t == "Which state do you live in?"
    # Listing a document is fine
    assert "Aadhaar card" in agent.clean_reply("Keep your Aadhaar card ready.", True)


def test_daily_quota_429_stops_calls_until_the_reset():
    agent.Pace.calls.clear(); agent.Pace.blocked_until.clear()
    e = errors.APIError(429, {"error": {"code": 429, "message": "Quota exceeded for metric: "
                                       "generate_requests_per_model_per_day, GenerateRequestsPerDayPerProjectPerModel-FreeTier"}})
    agent.Pace.after_error("gemini-4-helium", e)
    assert agent.Pace.wait_for("gemini-4-helium") > 60
    agent.Pace.blocked_until.clear()


def test_gemini4_is_off_unless_switched_on():
    from bharat_sahayak import review
    assert agent.GEMINI4 == "off" and not agent.PROBE_ENABLED   # default: tests and rehearsals use none of it
    assert review.REVIEW_MODELS == [agent.ROOT_MODELS[0]]         # one model, one try per report


def test_translation_tries_the_other_fast_model(monkeypatch):
    from google.genai import errors as gerrors
    agent.Pace.calls.clear()
    agent.Pace.blocked_until.clear()
    used = []

    class Models:
        async def generate_content(self, model, contents, config):
            used.append(model)
            if len(used) == 1:
                raise gerrors.ServerError(503, {"error": {"code": 503, "status": "UNAVAILABLE", "message": "overloaded"}})
            return type("R", (), {"text": '["नमस्ते", "किसान"]'})()

    fake = type("C", (), {"aio": type("A", (), {"models": Models()})()})()
    monkeypatch.setattr(agent, "model", lambda name: type("M", (), {"api_client": fake})())
    out = asyncio.run(agent._translate_all(["hello", "farmer"], "Hindi"))
    assert out == ["नमस्ते", "किसान"]
    assert len(used) == 2 and used[0] != used[1]


def test_photo_message_keeps_the_chat_language():
    photo = f"{agent.PHOTO_MESSAGE} Aadhaar card (clear). Please update my checklist."
    assert agent.reply_language(photo, "te") == "te"
    assert agent.reply_language(photo, "hi") == "hi"
    assert agent.reply_language(photo, None) == "en"
    assert agent.reply_language("Hello, I need a loan", "te") == "en"  # a real English message still switches
    page = (pathlib.Path(__file__).resolve().parents[1] / "static" / "index.html").read_text()
    assert f"PHOTO_MSG='{agent.PHOTO_MESSAGE}'" in page


def test_list_copied_from_history_is_not_shown_twice(monkeypatch):
    copied = ("I've noted your Aadhaar card.\n\n**You can apply now**\n- **PMEGP** · Subsidy\n\n**Documents**\n"
              "- Aadhaar card: you have it\n\nThis is guidance, not an approval.")
    texts, state = run_turn(monkeypatch, lambda m: _text(copied))
    final = texts[-1]
    assert final.startswith("I've noted your Aadhaar card.")
    assert final.count("You can apply now") == 1 and final.count("not an approval") == 1
    assert state["reply_intro"].startswith("I've noted your Aadhaar card.")
    assert "₹1,40,000" in state["reply_intro"]  # the biggest benefit, added in code
    # a heading word mid-sentence is not a list
    assert render.without_copied_list("Keep your Documents ready.") == "Keep your Documents ready."
    assert render.without_copied_list("**आप अभी आवेदन कर सकते हैं**\n- x") == ""
