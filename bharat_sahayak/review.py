"""A second check by Gemini 4, done in the background so it never delays the reply.

Gemini 4 on the free tier takes 20s or more per answer, too slow for the live reply. Instead, after each report,
it compares the report the person saw with the rules engine's own output (the source of truth) and says whether
they agree. The page shows the result when it arrives, labelled with the model that did it; if it never arrives,
the page simply goes without it."""
import asyncio
import json
import logging
import os
import time
import uuid

from google import genai
from google.genai import errors, types

from . import agent

log = logging.getLogger(__name__)
REVIEW_MODELS = [m for m in os.getenv("REVIEW_MODELS", agent.ROOT_MODELS[0]).replace(" ", ",").split(",") if m]
ATTEMPT_LIMIT = float(os.getenv("REVIEW_ATTEMPT_SECONDS", "150"))    # the one try
# Only when GEMINI4 is review or live: each check is one of Gemini 4's 20 free requests a day.
ENABLED = agent.GEMINI4 in ("review", "live") and os.getenv("BACKGROUND_REVIEW", "true").lower() == "true"
results: dict[str, dict] = {}
_tasks: set = set()

PROMPT = """You are a careful second reviewer for BharatSahayak, which helps Indian citizens find government schemes.
Check the report the person was shown against the data below. Look for:
- a fact saved in the profile that the person never said, or a fact they said that is missing from the profile;
- a scheme missing from the report, or in the wrong group (Verified = apply now, Verify = check first,
  Needs info, Not eligible) compared with the rules engine and the verifier;
- a scheme whose term ended or whose status is unclear being recommended for applying;
- a missing documents list, or a document that does not apply to this person;
- any request for ID numbers (Aadhaar, PAN, bank account).
Return JSON: {"ok": true or false, "issues": [up to 3 short plain-English sentences; empty when ok]}.

(1) What the person said: %s

(2) Facts saved: %s

(3) Rules engine result (source of truth): %s

(4) Verifier labels: %s

(5) Documents list: %s

(6) Report shown:
%s"""


def start(report_text: str, state: dict, client: genai.Client | None = None) -> str | None:
    """Starts a background review and returns its id, or None when reviews are switched off."""
    if not ENABLED or not REVIEW_MODELS:
        return None
    rid = uuid.uuid4().hex[:12]
    results[rid] = {"status": "pending"}
    if len(results) > 300:  # keep memory small: drop the oldest
        for old in list(results)[:100]:
            results.pop(old, None)
    task = asyncio.get_running_loop().create_task(_run(rid, report_text, state, client))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return rid


async def _run(rid, report_text, state, client):
    """ONE Gemini 4 call per report (its free tier allows 20 a day): no retries, no second model."""
    from . import report
    matches = [{k: m.get(k) for k in ("id", "name", "status", "reasons", "missing_facts", "estimated_benefit_inr")}
               for m in state.get("matches") or []]
    labels = [{"name": c["name"], "label": c["label"], "why": c["why"],
               "alternative": (c["alternative"] or {}).get("name")} for c in report.build_cards(state)]
    docs = [{"document": d["document"], "status": d["status"]} for d in render_checklist(state)]
    dump = lambda x: json.dumps(x, ensure_ascii=False)
    prompt = PROMPT % (dump(state.get("user_said") or []), dump(state.get("profile") or {}), dump(matches),
                       dump(labels), dump(docs), report_text)
    client = client or genai.Client()
    name = next((m for m in REVIEW_MODELS if agent.Pace.wait_for(m) == 0), None)
    if name is None:
        log.warning("Background review skipped: Gemini 4 is at its limit")
        results[rid] = {"status": "failed"}
        return
    agent.Pace.calls.setdefault(name, []).append(time.monotonic())
    start_t = time.monotonic()
    try:
        r = await asyncio.wait_for(client.aio.models.generate_content(
            model=name, contents=prompt,
            config=agent.main_config(types.GenerateContentConfig(response_mime_type="application/json"), name)),
            ATTEMPT_LIMIT)
        out = json.loads(r.text)
        results[rid] = {"status": "done", "model": name, "seconds": round(time.monotonic() - start_t, 1),
                        "ok": bool(out.get("ok")), "issues": [str(i) for i in (out.get("issues") or [])][:3]}
        log.warning("Background review %s by %s: %s", rid, name, results[rid])
        return
    except errors.APIError as e:
        log.warning("Background review by %s failed: %s", name, agent.describe_error(e))
        agent.Pace.after_error(name, e)
    except Exception as e:  # noqa: BLE001 - the review is optional
        log.warning("Background review by %s failed (%s)", name, type(e).__name__)
    results[rid] = {"status": "failed"}


def render_checklist(state):
    from . import render
    return render.checklist(state)
