"""The language picked on the page decides the reply, the cards and the page's words."""
import json
import os

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

from fastapi.testclient import TestClient

import server
from bharat_sahayak import agent, languages, render, rules
from tests import test_server


def test_picked_language_wins_over_english_letters_but_another_script_switches(monkeypatch):
    monkeypatch.setattr(languages, "OFFERED", ["en", "hi", "te", "mr"])
    assert languages.for_message("hi", "mujhe loan chahiye") == "hi"         # Hindi picked, typed in English letters
    assert languages.for_message("hi", "నాకు రుణం కావాలి") == "te"            # Telugu script: switch to Telugu
    assert languages.for_message("mr", "मला कर्ज हवे आहे") == "mr"             # Marathi and Hindi share a script
    assert languages.for_message(None, "నాకు రుణం కావాలి") is None             # nothing picked: detect as before
    assert languages.for_message("xx", "hello") is None                       # not an offered language
    assert languages.for_message("hi", "I showed a document photo: x") == "hi"


def test_reply_language_follows_the_pick():
    assert agent.reply_language("hello", "en", "hi") == "hi"
    assert agent.reply_language("hello", "te", None) == "en"
    assert languages.detect("நான் ஒரு விவசாயி") == "ta" and languages.in_script("நான் ஒரு விவசாயி", "ta")


def test_other_languages_use_pack_or_english_never_break(monkeypatch):
    profile = {"situation": "farmer", "state": "Karnataka", "gender": "male", "category": "general",
               "is_farmer": True, "owns_cultivable_land": True}
    state = {"profile": profile, "matches": rules.match(profile)}
    wanted = render.phrases_to_translate(state, "ta")
    assert "You can apply now" in wanted and "Not eligible" in wanted   # fixed words are translated for Tamil
    monkeypatch.setitem(render._cache, ("ta", "You can apply now"), "நீங்கள் இப்போதே விண்ணப்பிக்கலாம்")
    assert render.t("apply_now", "ta") == "நீங்கள் இப்போதே விண்ணப்பிக்கலாம்"
    assert render.t("check_first", "ta") == "Check first"                   # missing: English, not an error
    assert render.build(state, "ta") and render.ui("ta")["newchat"]
    assert render.localize_cards([], "ta") == []


def test_page_sends_lang_and_server_saves_it(monkeypatch):
    monkeypatch.setattr(languages, "OFFERED", ["en", "hi", "te"])
    monkeypatch.setattr(server.runner, "run_async", test_server.fake_run_async)
    client = TestClient(server.app)
    events = [json.loads(x) for x in client.post("/api/chat/stream", json={"text": "hello", "lang": "hi"}).text.splitlines()
              if x.strip()]
    done = events[-1]
    session = __import__("asyncio").run(server.sessions.get_session(app_name=server.APP_NAME, user_id="web",
                                                                    session_id=done["session_id"]))
    assert session.state["chosen_language"] == "hi" and "Hindi" in session.state["chosen_language_note"]
    assert done["ui"]["newchat"] == render.UI["hi"]["newchat"]
    listed = client.get("/api/languages").json()["languages"]
    assert [l["code"] for l in listed] == ["en", "hi", "te"] and listed[2]["ui"]["placeholder"]


def test_root_instruction_takes_the_pick():
    assert "{chosen_language_note?}" in agent.root_agent.instruction
    assert "men too" in agent.root_agent.instruction  # a man asking about a house or pension is understood


def test_number_words_in_more_languages():
    assert {4.0, 2.0, 5.0} <= rules.numbers_said(["நான்கு லட்சம்", "ಎರಡು ಎಕರೆ", "পাঁচ লাখ"])
    assert rules.canonical_state("ಮಹಾರಾಷ್ಟ್ರ") == "Maharashtra"


def test_every_document_has_telugu_and_hindi_names():
    docs = {rules.canonical_document(d) for s in rules.SCHEMES.values() for d in s.get("documents") or []}
    for lang in ("te", "hi"):
        english = [d for d in docs if render.doc_name(d, lang) == d]
        assert not english, f"{lang}: {english}"


def test_sample_story_text_has_fixed_translations():
    from bharat_sahayak import tools
    from tests.test_rules import LAKSHMI
    state = {"profile": LAKSHMI, "matches": rules.match(LAKSHMI)}

    class Ctx:
        pass
    Ctx.state = state
    for m in state["matches"]:
        if m["status"] == "eligible":
            tools.check_end_date(m["id"], Ctx)
    assert render.phrases_to_translate(state, "te") == [] and render.phrases_to_translate(state, "hi") == []
