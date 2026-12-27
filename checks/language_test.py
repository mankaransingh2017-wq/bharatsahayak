"""Tests whole chats in each language, the way the page sends them (language picked, messages in that language),
and checks the RESULTS in code, not the wording:
- the reply, card labels, card text and documents are in the chosen language's script;
- every fact saved matches what the person said (a fact the app missed is fine: it must then ASK, not guess);
- no scheme is wrongly ruled out, and no ID number is asked for;
- short topic openers ("I need help with a house") lead to questions, not to results.
A language should be offered in the picker (LANGUAGES in .env) only after it passes here.

The test messages are written in English below and translated once into each language with Flash-Lite.
Each language uses about 40 requests and no Gemini 4 (set GEMINI4=off in .env). It waits between turns to stay
under the free per-minute limit, so allow about 5 minutes per language.

Run from the project folder:   python checks/language_test.py ta kn       (default: en hi te ta kn mr bn)"""
import asyncio
import os
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

import server  # noqa: E402
from bharat_sahayak import agent, languages, render  # noqa: E402

# (name, messages in English, facts that must be right IF saved, schemes that must NOT be "Not eligible",
#  whether results are expected after the last message)
SCENARIOS = [
    ("farming opener", ["I need help with farming."], {"situation": "farmer"}, [], False),
    ("house, asked by a man", ["I am a man and I need help to get a house."],
     {"situation": "women_welfare", "gender": "male"}, [], False),
    ("pension and insurance opener", ["I want to know about pension and insurance schemes."],
     {"situation": "women_welfare"}, [], False),
    ("farmer in Karnataka",
     ["I am a farmer in Mandya district, Karnataka. I am a 38 year old man from the general category. I own 1 hectare "
      "of farm land. I do not pay income tax and nobody in my family has a government job or a pension."],
     {"situation": "farmer", "is_farmer": True, "owns_cultivable_land": True, "gender": "male", "category": "general",
      "age": 38, "land_hectares": 1, "is_income_tax_payer": False, "is_govt_employee_or_pensioner": False},
     ["PMKISAN", "KCC"], True),
    ("tailoring shop, two turns",
     ["I want to start a small tailoring shop. I am a woman.",
      "I live in a town in Andhra Pradesh, Guntur district. I am from the OBC category. It is a new shop. The shop will "
      "cost 3 lakh rupees and I can put in 30 thousand rupees myself."],
     {"situation": "business", "gender": "female", "category": "obc", "state": "Andhra Pradesh",
      "project_cost_inr": 300000, "own_contribution_inr": 30000, "is_new_unit": True},
     ["MUDRA"], True),
]


# A reply that asks for facts: a question mark, or a polite request ("Please tell me your age ...") in any language
ASKS = re.compile(r"[?？]|\b(?:tell me|let me know|please (?:tell|share|say|give|provide)|could you|can you|share your)\b"
                  r"|बताइए|बताइये|बताएं|बताएँ|बताओ|बता दें|दीजिए|सांगा|कळवा|చెప్పండి|తెలపండి|తెలియజేయండి|ఇవ్వండి"
                  r"|சொல்லுங்கள்|தெரிவிக்கவும்|கூறுங்கள்|தெரிவியுங்கள்|ತಿಳಿಸಿ|ಹೇಳಿ|বলুন|জানান|জানাবেন|કહો|જણાવો|പറയൂ|അറിയിക്കുക"
                  r"|ਦੱਸੋ|ଜଣାନ୍ତୁ|କୁହନ୍ତୁ", re.I)


def same(a, b) -> bool:
    if isinstance(b, bool) or isinstance(a, bool):
        return a is b
    if isinstance(b, (int, float)):
        try:
            return abs(float(a) - b) < 0.01
        except (TypeError, ValueError):
            return False
    return str(a).strip().lower().replace(" ", "_") == str(b).lower().replace(" ", "_")


async def translate(texts: list[str], code: str) -> list[str]:
    if code == "en":
        return texts
    for _ in range(3):
        out = await agent._translate_all(texts, languages.name(code))
        if out and all(languages.in_script(t, code) for t in out):
            return out
        await asyncio.sleep(20)
    raise SystemExit(f"Could not translate the test messages into {languages.name(code)}; try again later.")


async def chat(code: str, messages: list[str]):
    sid, done = None, None
    for text in messages:
        body = server.ChatIn(session_id=sid, text=text, lang=code)
        async for ev in server.run_turn(body):
            if ev["type"] == "done":
                done, sid = ev, ev["session_id"]
        await asyncio.sleep(12)  # stay under the free per-minute limit
    session = await server.sessions.get_session(app_name=server.APP_NAME, user_id="web", session_id=sid)
    return done, dict(session.state)


def check(code, done, state, expected, must_not_exclude, results_expected):
    profile, reply = state.get("profile", {}), done["reply"]
    labels = {c["id"]: c["label"] for c in done.get("cards") or []}
    problems = []
    if done.get("language") != code:
        problems.append(f"answered in {done.get('language')}")
    if not languages.in_script(reply, code):
        problems.append("reply not in the language's script")
    for k, v in expected.items():
        if k in profile and not same(profile[k], v):
            problems.append(f"WRONG FACT {k}={profile[k]!r} (said {v!r})")
    invented = [k for k in ("age", "annual_family_income_inr", "project_cost_inr", "own_contribution_inr",
                            "land_hectares") if k in profile and k not in expected]
    if invented:
        problems.append("invented numbers: " + ", ".join(invented))
    for i in must_not_exclude:
        if labels.get(i) == "Not eligible":
            problems.append(f"WRONGLY RULED OUT {i}")
    if results_expected and not done.get("cards"):
        if not ASKS.search(reply):
            problems.append("no results and no question")
    if not results_expected and done.get("cards"):
        problems.append("results shown before the facts were asked")
    if not results_expected and not ASKS.search(reply):
        problems.append("did not ask a question")
    for c in done.get("cards") or []:
        if code != "en" and not languages.in_script(c["label_text"] + " " + (c.get("benefit_summary") or ""), code):
            problems.append(f"card {c['id']} not in the language")
            break
    for d in done.get("documents") or []:
        if code != "en" and not languages.in_script(d["document"], code):
            problems.append(f"document '{d['document']}' not in the language")
            break
    for s in re.split(r"(?<=[.?!।])\s+|\n", reply):
        if re.search(agent._ID_WORDS, s, re.I) and re.search(agent._NUMBER_WORDS, s, re.I):
            problems.append("asked for an ID number")
            break
    return problems


async def main(codes):
    summary = {}
    for code in codes:
        name = languages.name(code)
        if code not in languages.OFFERED:
            languages.OFFERED.append(code)  # test a language before it is offered
        english = [m for _, msgs, *_ in SCENARIOS for m in msgs]
        translated = dict(zip(english, await translate(english, code)))
        failures = 0
        for title, msgs, expected, keep, results in SCENARIOS:
            start = time.perf_counter()
            done, state = await chat(code, [translated[m] for m in msgs])
            problems = check(code, done, state, expected, keep, results)
            failures += bool(problems)
            print(f"{name} | {title}: {time.perf_counter() - start:.0f}s "
                  + ("PASS" if not problems else "FAIL: " + "; ".join(problems)))
            if problems:
                print("   saved facts:", state.get("profile"))
                print("   reply:", done["reply"][:300].replace("\n", " "))
        summary[code] = failures
    print("\nSummary (offer a language only with 0 failures over at least two runs):")
    for code, f in summary.items():
        print(f"  {languages.name(code)} ({code}): {'all passed' if not f else f'{f} of {len(SCENARIOS)} failed'}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["en", "hi", "te", "ta", "kn", "mr", "bn"]))
