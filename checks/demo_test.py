"""Runs both demo conversations through the real agents, with no browser. Uses about 25 requests.
Run from the project folder:  python checks/demo_test.py"""
import asyncio
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # so "bharat_sahayak" imports from checks/

from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bharat_sahayak.agent import root_agent

DEMOS = {
    "Lakshmi (Telugu)": [
        "నేను నిర్మల్ జిల్లాలో ఒక గ్రామంలో ఉంటాను. పచ్చళ్ళ వ్యాపారం ప్రారంభించాలనుకుంటున్నాను. నా దగ్గర ఒక లక్ష రూపాయలు ఉన్నాయి.",
        "మొత్తం ప్రాజెక్ట్ ఖర్చు 4 లక్షలు. నేను మహిళను, జనరల్ కేటగిరీ. ఇది కొత్త వ్యాపారం.",
    ],
    "Pune student (English)": [
        "I'm an engineering student in Pune, Maharashtra, admitted through CAP. Family income is 6 lakh. What scholarships can I get?",
        "I'm male, general category, first-year UG. My Class 12 percentile was 88, and my college is on the PM Vidyalaxmi list.",
    ],
}


async def main():
    sessions = InMemorySessionService()
    runner = Runner(app_name="demo", agent=root_agent, session_service=sessions)
    totals = []
    for name, turns in DEMOS.items():
        print(f"\n=== {name} ===")
        session = await sessions.create_session(app_name="demo", user_id="test")
        for turn, text in enumerate(turns, 1):
            print(f"\nUSER: {text}")
            start, calls, reply, started, models = time.perf_counter(), [], "", {}, []
            msg = types.Content(role="user", parts=[types.Part(text=text)])
            async for event in runner.run_async(user_id="test", session_id=session.id, new_message=msg):
                for c in event.get_function_calls() or []:
                    started[c.id] = (c.name, time.perf_counter())
                for r in event.get_function_responses() or []:
                    agent_name, t = started.pop(r.id, (r.name, start))
                    calls.append(f"{agent_name} {time.perf_counter() - t:.1f}s")
                answered = (event.custom_metadata or {}).get("answered_by")
                if answered and answered not in models:
                    models.append(answered)
                if event.content and event.content.parts and not event.get_function_calls():
                    text = "".join(p.text or "" for p in event.content.parts if not getattr(p, "thought", False))
                    reply = text if text.strip() else reply
                if event.error_code or event.error_message:
                    print(f"MODEL ERROR: {event.error_code} {event.error_message}")
            total = time.perf_counter() - start
            totals.append((f"{name}, turn {turn}", total, ", ".join(models)))
            print(f"AGENTS: {calls}")
            print(f"TOTAL: {total:.1f}s   ANSWERED BY: {', '.join(models) or 'unknown'}")
            print(f"BHARATSAHAYAK: {reply or '(no text reply: see any MODEL ERROR line above)'}")
    print("\n=== Response times (aim for under 20s per turn on stage) ===")
    for label, secs, used in totals:
        print(f"{label}: {secs:.1f}s ({used or 'model unknown'})")


asyncio.run(main())
