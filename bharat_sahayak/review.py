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
REVIEW_MODELS = [m for m in os.getenv("REVIEW_MODELS", ",".join(agent.ROOT_MODELS)).replace(" ", ",").split(",") if m]
REVIEW_TIMEOUT = float(os.getenv("REVIEW_TIMEOUT_SECONDS", "300"))  # whole window, all tries
ATTEMPT_LIMIT = float(os.getenv("REVIEW_ATTEMPT_SECONDS", "90"))     # one try
RETRY_PAUSE = 10.0
ENABLED = os.getenv("BACKGROUND_REVIEW", "true").lower() == "true"
results: dict[str, dict] = {}
_tasks: set = set()

PROMPT = """You are a careful second reviewer for BharatSahayak, which helps Indian citizens find government schemes.
Below is (1) the rules engine's result, which is the source of truth, (2) the verifier's labels, and (3) the report
the person was shown. Check the report against (1) and (2) only:
- every scheme appears, in the right group (Verified = apply now, Verify = check first, Needs info, Not eligible);
- no scheme whose term ended or whose status is unclear is recommended for applying;
- amounts and reasons match.
Return JSON: {"agrees": true or false, "issues": [up to 3 short plain-English sentences, empty if it agrees]}.

(1) Rules engine: %s

(2) Verifier labels: %s

(3) Report shown:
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
    from . import report
    matches = [{k: m.get(k) for k in ("id", "name", "status", "reasons", "missing_facts", "estimated_benefit_inr")}
               for m in state.get("matches") or []]
    labels = [{"name": c["name"], "label": c["label"], "why": c["why"],
               "alternative": (c["alternative"] or {}).get("name")} for c in report.build_cards(state)]
    prompt = PROMPT % (json.dumps(matches, ensure_ascii=False), json.dumps(labels, ensure_ascii=False), report_text)
    client = client or genai.Client()
    deadline = time.monotonic() + REVIEW_TIMEOUT
    # Gemini 4 on the free tier is slow and sometimes busy, and nobody waits on this: keep trying each model,
    # with a pause between rounds, until the deadline.
    while (left := deadline - time.monotonic()) > 5:
        for name in REVIEW_MODELS:
            left = deadline - time.monotonic()
            if left < 5:
                break
            if agent.Pace.wait_for(name) > 0:
                continue
            agent.Pace.calls.setdefault(name, []).append(time.monotonic())
            start_t = time.monotonic()
            try:
                r = await asyncio.wait_for(client.aio.models.generate_content(
                    model=name, contents=prompt,
                    config=agent.main_config(types.GenerateContentConfig(response_mime_type="application/json"),
                                             name)), min(ATTEMPT_LIMIT, left))
                out = json.loads(r.text)
                results[rid] = {"status": "done", "model": name, "seconds": round(time.monotonic() - start_t, 1),
                                "agrees": bool(out.get("agrees")),
                                "issues": [str(i) for i in (out.get("issues") or [])][:3]}
                log.warning("Background review %s by %s: %s", rid, name, results[rid])
                return
            except errors.APIError as e:
                log.warning("Background review by %s failed: %s", name, agent.describe_error(e))
                agent.Pace.after_error(name, e)
            except Exception as e:  # noqa: BLE001 - the review is optional
                log.warning("Background review by %s failed (%s)", name, type(e).__name__)
        await asyncio.sleep(min(RETRY_PAUSE, max(0.0, deadline - time.monotonic())))
    results[rid] = {"status": "failed"}
