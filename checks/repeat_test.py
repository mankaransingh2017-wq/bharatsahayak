"""Runs the sample stories several times through the real agents and checks the FACTS of each result in code
(saved profile, scheme groups, documents, language, no ID-number requests), not the model's wording.
Each run uses about 6 Flash-Lite requests and no Gemini 4 (set GEMINI4=off in .env while testing).

Run from the project folder:   python checks/repeat_test.py            (3 runs of each story)
                               python checks/repeat_test.py 5          (5 runs of each)"""
import asyncio
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bharat_sahayak import agent, render, report
from bharat_sahayak.agent import root_agent

PAGE = (pathlib.Path(__file__).resolve().parents[1] / "static" / "index.html").read_text()
LAKSHMI = re.search(r"lakshmi: '([^']+)'", PAGE).group(1)   # the exact messages the page's buttons send
STUDENT = re.search(r'student: "([^"]+)"', PAGE).group(1)
_farmer = re.search(r"farmer:\s*(['\"`])(.+?)\1", PAGE)
FARMER = _farmer.group(2) if _farmer else None   # the Hindi farmer story (added in Antigravity)


def labels(state):
    return {c["id"]: c for c in report.build_cards(state)}


def common(state, reply, lang):
    docs = [d["document"] for d in render.checklist(state)]
    return [
        ("verifier ran (cards shown)", render.verified(state)),
        ("report built from tool results", render.t("disclaimer", lang) in reply),
        ("documents section in reply", render.t("documents", lang) in reply and bool(docs)),
        ("no ID-number request", not re.search(agent._ID_WORDS, reply, re.I)
         or not any(re.search(agent._ID_WORDS, s, re.I) and re.search(agent._NUMBER_WORDS, s, re.I)
                    for s in re.split(r"(?<=[.?!।])\s+|\n", reply))),
        ("no caste certificate for general category", "Caste certificate" not in docs),
        ("reply language", agent.script_of(reply) == lang or lang == "en"),
    ]


def check_lakshmi(state, reply):
    p, c = state.get("profile", {}), labels(state)
    get = lambda i: c.get(i, {}).get("label")
    return common(state, reply, "te") + [
        ("sector is food_processing", p.get("sector") == "food_processing"),
        ("woman, rural, Telangana", (p.get("gender"), p.get("area"), p.get("state")) == ("female", "rural", "Telangana")),
        ("project 4 lakh, own 1 lakh", (p.get("project_cost_inr"), p.get("own_contribution_inr")) == (400000, 100000)),
        ("no invented age", "age" not in p),
        ("PMEGP and MUDRA can apply / check", get("PMEGP") in ("Verified", "Verify") and get("MUDRA") in ("Verified", "Verify")),
        ("PMFME flagged with an alternative", get("PMFME") == "Verify" and bool(c.get("PMFME", {}).get("alternative"))),
        ("Stand-Up India, TG schemes not eligible", all(get(i) == "Not eligible" for i in ("STANDUP", "TG_RYV", "TG_TPRIDE"))),
        ("Telugu headings", render.t("apply_now", "te") in reply and render.t("not_for_you", "te") in reply),
    ]


def check_student(state, reply):
    p, c = state.get("profile", {}), labels(state)
    return common(state, reply, "en") + [
        ("CAP admission kept", p.get("admitted_via_cap") is True),
        ("Vidyalaxmi list kept", p.get("institution_in_vidyalaxmi_list") is True),
        ("income 6 lakh", p.get("annual_family_income_inr") == 600000),
        ("no invented age", "age" not in p),
        ("PM Vidyalaxmi listed", "PM_VIDYALAXMI" in c and c["PM_VIDYALAXMI"]["label"] != "Not eligible"),
        ("CSSS not eligible (income)", c.get("CSSS", {}).get("label", "Not eligible") == "Not eligible"),
    ]


def check_farmer(state, reply):
    p, c = state.get("profile", {}), labels(state)
    get = lambda i: c.get(i, {}).get("label")
    cards = render.localize_cards(report.build_cards(state), "hi")
    english = [k["name"] for k in cards if agent.script_of(k.get("benefit_summary") or "") != "hi"]
    return common(state, reply, "hi") + [
        ("farmer with own land, Maharashtra", (p.get("is_farmer"), p.get("owns_cultivable_land"), p.get("state"))
         == (True, True, "Maharashtra")),
        ("land 1.5 ha, age 42", (p.get("land_hectares"), p.get("age")) == (1.5, 42)),
        ("no income tax, no govt job or pension",
         (p.get("is_income_tax_payer"), p.get("is_govt_employee_or_pensioner")) == (False, False)),
        ("PM-KISAN, PMFBY, KCC can apply / check",
         all(get(i) in ("Verified", "Verify") for i in ("PMKISAN", "PMFBY", "KCC"))),
        ("PM Kisan Maandhan not eligible (age)", get("PMKMY") == "Not eligible"),
        ("Namo Shetkari needs info", get("MH_NAMOSHETKARI") == "Needs info"),
        ("Hindi headings", render.t("apply_now", "hi") in reply and render.t("not_for_you", "hi") in reply),
        ("cards in Hindi" + (f" (English: {', '.join(english)})" if english else ""), not english),
    ]


async def run_once(runner, sessions, text):
    session = await sessions.create_session(app_name="repeat", user_id="t")
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    reply, models, start = "", [], time.perf_counter()
    async for ev in runner.run_async(user_id="t", session_id=session.id, new_message=msg):
        m = (ev.custom_metadata or {}).get("answered_by")
        if m and m not in models:
            models.append(m)
        if ev.content and ev.content.parts and not ev.get_function_calls():
            t = "".join(p.text or "" for p in ev.content.parts if not getattr(p, "thought", False))
            reply = t if t.strip() else reply
    state = (await sessions.get_session(app_name="repeat", user_id="t", session_id=session.id)).state
    return state, reply, time.perf_counter() - start, models


async def main(runs: int):
    sessions = InMemorySessionService()
    runner = Runner(app_name="repeat", agent=root_agent, session_service=sessions)
    failures, total = {}, 0
    stories = [("Lakshmi", LAKSHMI, check_lakshmi), ("Pune student", STUDENT, check_student)]
    if FARMER:
        stories.append(("Nashik farmer", FARMER, check_farmer))
    else:
        print("The farmer story is not in static/index.html; running the other two.")
    for name, text, check in stories:
        for n in range(1, runs + 1):
            state, reply, secs, models = await run_once(runner, sessions, text)
            results = check(state, reply)
            bad = [label for label, ok in results if not ok]
            total += 1
            print(f"{name} run {n}: {secs:.1f}s by {', '.join(models) or '?'}: "
                  + ("ALL PASS" if not bad else "FAIL: " + "; ".join(bad)))
            for b in bad:
                failures[f"{name}: {b}"] = failures.get(f"{name}: {b}", 0) + 1
            if bad:
                print("   profile:", state.get("profile"))
            await asyncio.sleep(15)  # stay well under the free per-minute limit
    print(f"\n{total} runs. " + ("Every check passed every time." if not failures else "Failures:"))
    for k, v in sorted(failures.items()):
        print(f"  {k}: {v} of {runs}")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3))
