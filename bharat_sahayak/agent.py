"""BharatSahayak agents: one orchestrator and three sub-agents (Google ADK)."""
import asyncio
import datetime
import json
import re
import logging
import os
import time

import httpx

from google.adk.agents import Agent
from google.adk.models import Gemini, LlmResponse
from google.adk.tools.agent_tool import AgentTool
from google.genai import errors, types

from . import benefits, languages, render, report, rules, tools

# Orchestrator: a Gemini 4 model when one answers fast enough, else Flash-Lite. ROOT_MODELS (in .env) is the
# list the background check goes through, in order; the first one that answers in time is used.
ROOT_MODELS = [m for m in os.getenv(
    "ROOT_MODELS", "gemini-4-helium,gemini-4-hydrogen"
).replace(" ", ",").split(",") if m]
ROOT_MODEL = ROOT_MODELS[0]
# Gemini 4 thinks before answering. Per model, as model=LEVEL pairs: Helium answers much faster with MINIMAL
# (about 20s instead of 51s on the free tier); Hydrogen rejects MINIMAL, so it keeps its default.
THINKING_LEVELS = dict(pair.split("=", 1) for pair in os.getenv(
    "MAIN_THINKING_LEVELS", "gemini-4-helium=MINIMAL").replace(" ", ",").split(",") if "=" in pair)


def main_config(config: types.GenerateContentConfig | None = None, name: str | None = None
                ) -> types.GenerateContentConfig:
    config = config.model_copy() if config else types.GenerateContentConfig()
    if THINKING_LEVELS.get(name):
        config.thinking_config = types.ThinkingConfig(thinking_level=THINKING_LEVELS[name])
    return config
AGENT_MODEL = os.getenv("AGENT_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "gemini-3.5-flash-lite")
# Fast models that share the work. Each has its own free-tier quota (15 requests a minute each), so when one is
# at its limit the next is used. A model that is not available to this key is set aside for an hour.
FAST_MODELS = list(dict.fromkeys([FALLBACK_MODEL, AGENT_MODEL] + [m for m in os.getenv(
    "FAST_MODELS", "gemini-3.1-flash-lite").replace(" ", ",").split(",") if m]))
PER_MINUTE = int(os.getenv("MODEL_REQUESTS_PER_MINUTE", "14"))
TODAY = datetime.date.today().isoformat()
log = logging.getLogger(__name__)


RETRYABLE = (404, 429, 500, 503)
# Time limits, all settable in .env. One model call may take at most ATTEMPT seconds; a hung call is dropped and
# a fresh one is made. All tries for one step share STEP_BUDGET seconds, then the busy message is shown.
MAIN_TIMEOUT = float(os.getenv("MAIN_MODEL_TIMEOUT_SECONDS", "12"))
ATTEMPT_TIMEOUT = float(os.getenv("MODEL_ATTEMPT_TIMEOUT_SECONDS", "12"))
STEP_BUDGET = float(os.getenv("MODEL_STEP_BUDGET_SECONDS", "30"))
# The main model (Gemini 4) is only used once it has answered a small background check recently, so users never
# wait on it while it is down. It is re-checked at most every PROBE_EVERY seconds.
PROBE_EVERY = float(os.getenv("MAIN_MODEL_PROBE_SECONDS", "900"))
HEALTHY_FOR = 600.0
# Gemini 4's free tier allows only 20 requests a day per model, so it is OFF unless switched on:
#   GEMINI4=off     no Gemini 4 calls at all (use this for tests and rehearsals)
#   GEMINI4=review  one background second check per report, on the first model in ROOT_MODELS (the demo setting)
#   GEMINI4=live    also try Gemini 4 for the main agent's replies (checked at most every PROBE_EVERY seconds)
GEMINI4 = os.getenv("GEMINI4", "off").lower()
PROBE_ENABLED = GEMINI4 == "live"


def next_quota_reset() -> float:
    """Seconds until the Gemini API's daily quotas reset (midnight Pacific time, 1:30 PM IST in winter)."""
    from zoneinfo import ZoneInfo
    now = datetime.datetime.now(ZoneInfo("America/Los_Angeles"))
    reset = (now + datetime.timedelta(days=1)).replace(hour=0, minute=1, second=0, microsecond=0)
    return (reset - now).total_seconds()
BUSY_MESSAGE = ("Sorry, Gemini is very busy right now, so I could not finish. Please wait a minute and send your "
                "message again. / క్షమించండి, ఇప్పుడు చాలా రద్దీగా ఉంది. ఒక నిమిషం తర్వాత మళ్ళీ పంపండి. / "
                "क्षमा करें, अभी बहुत व्यस्त है। एक मिनट बाद फिर भेजें।")


class Health:
    """Shared record of whether the main model has answered recently."""
    healthy_until = 0.0
    last_probe = -1e9
    probing = False
    last_answer = None  # which model answered the latest call, for logs and the web page
    model = ROOT_MODEL  # the Gemini 4 model that passed the latest background check

    @classmethod
    def usable(cls) -> bool:
        return time.monotonic() < cls.healthy_until

    @classmethod
    def mark(cls, ok: bool, model: str | None = None):
        cls.healthy_until = time.monotonic() + HEALTHY_FOR if ok else 0.0
        if ok and model:
            cls.model = model


class Pace:
    """Keeps each model under its per-minute limit and honours Google's retryDelay after a 429, so calls wait for
    a free slot (or move to the next fast model) instead of failing. Shared by every agent in the process."""
    calls: dict[str, list[float]] = {}
    blocked_until: dict[str, float] = {}

    @classmethod
    def wait_for(cls, name: str) -> float:
        now = time.monotonic()
        q = cls.calls.setdefault(name, [])
        q[:] = [t for t in q if now - t < 60]
        wait = max(0.0, cls.blocked_until.get(name, 0) - now)
        if len(q) >= PER_MINUTE:
            wait = max(wait, q[0] + 60 - now)
        return wait

    @classmethod
    async def acquire(cls, names: list[str], max_wait: float) -> str | None:
        """Returns the first model with a free slot, waiting up to max_wait seconds; None if none frees up."""
        deadline = time.monotonic() + max_wait
        while True:
            waits = {n: cls.wait_for(n) for n in names}
            name = min(names, key=lambda n: (waits[n] > 0, waits[n]))
            if waits[name] == 0:
                cls.calls[name].append(time.monotonic())
                return name
            left = deadline - time.monotonic()
            if waits[name] > left:
                return None
            log.warning("All fast models are at their limit; waiting %.1fs for %s", waits[name], name)
            await asyncio.sleep(waits[name])

    @classmethod
    def after_error(cls, name: str, e: errors.APIError) -> None:
        text = describe_error(e)
        if e.code == 404 or "limit: 0" in text:  # not available to this key at all
            cls.blocked_until[name] = time.monotonic() + 3600
        elif e.code == 429 and "PerDay" in text:  # daily quota used up: nothing works until the reset
            cls.blocked_until[name] = time.monotonic() + next_quota_reset()
            log.warning("Daily quota for %s used up; not calling it again until the reset", name)
        elif e.code == 429:
            cls.blocked_until[name] = time.monotonic() + retry_delay(e)


def retry_delay(e: errors.APIError, default: float = 30.0) -> float:
    """Google's suggested wait (RetryInfo.retryDelay, e.g. "23s") from a 429, or a default."""
    import re
    m = re.search(r'"retryDelay":\s*"([\d.]+)s"', json.dumps(getattr(e, "details", None) or {}))
    return float(m.group(1)) + 0.5 if m else default


def describe_error(e: errors.APIError) -> str:
    """Code, status, message and details (for a 429 this names the quota that ran out, e.g. requests per minute)."""
    details = getattr(e, "details", None)
    try:
        details = json.dumps(details, ensure_ascii=False)[:1500]
    except (TypeError, ValueError):
        details = str(details)[:1500]
    return f"{e.code} {getattr(e, 'status', '')}: {getattr(e, 'message', '')} | details: {details}"


async def _collect(gen) -> list:
    return [r async for r in gen]


def _has_output(response) -> bool:
    parts = (response.content.parts if response.content else None) or []
    return any(p.function_call or (p.text and p.text.strip() and not p.thought) for p in parts)


class ResilientGemini(Gemini):
    """Gemini that answers fast or says it is busy, and never ends a turn silently.

    - Main model (Gemini 4): used only while a background check shows it answering. One try, MAIN_TIMEOUT seconds.
    - Fallback / sub-agent model (Flash-Lite): fresh tries of at most ATTEMPT_TIMEOUT seconds each, within
      STEP_BUDGET seconds in total, with a short pause after a rate limit.
    - Empty answers count as failures. If nothing works, a short visible busy message is returned.
    Each answer is tagged with the model that gave it (custom_metadata["answered_by"]).
    """
    fallback_model: str | None = None
    _fallback: Gemini | None = None

    async def generate_content_async(self, llm_request, stream: bool = False):
        start = time.monotonic()
        if self.fallback_model:
            self._maybe_probe()
            if Health.usable():
                async for r in self._try(Health.model, super(), llm_request, MAIN_TIMEOUT, main=True):
                    yield r
                    return
        impl = self._fallback_impl()
        while (left := STEP_BUDGET - (time.monotonic() - start)) > 1:
            name = await Pace.acquire(FAST_MODELS, left - 1)
            if name is None:
                break
            left = STEP_BUDGET - (time.monotonic() - start)
            got = False
            async for r in self._try(name, impl, llm_request, max(1.0, min(ATTEMPT_TIMEOUT, left))):
                got = True
                yield r
            if got:
                return
        log.warning("No model answered within %ss", STEP_BUDGET)
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=BUSY_MESSAGE)]),
                          custom_metadata={"answered_by": "busy-message"})

    async def _try(self, name, impl, llm_request, limit, main=False):
        """One call. Yields the answer if it is good; yields nothing if it failed, hung or was empty."""
        llm_request.model = name
        saved = llm_request.config
        if main:  # Gemini 4's thinking setting; put back afterwards so a fallback call doesn't get it
            llm_request.config = main_config(saved, name)
        try:
            responses = await asyncio.wait_for(_collect(impl.generate_content_async(llm_request, False)), limit)
        except asyncio.TimeoutError:
            log.warning("Model %s gave no answer within %ss", name, limit)
            responses = None
        except errors.APIError as e:
            if e.code not in RETRYABLE:
                raise
            log.warning("Model %s failed: %s", name, describe_error(e))
            responses = None
            Pace.after_error(name, e)
        except (httpx.TimeoutException, httpx.NetworkError) as e:
            log.warning("Model %s unreachable (%s)", name, type(e).__name__)
            responses = None
        finally:
            llm_request.config = saved
        if responses and any(_has_output(r) for r in responses):
            if main:
                Health.mark(True)
            Health.last_answer = name
            for r in responses:
                r.custom_metadata = {**(r.custom_metadata or {}), "answered_by": name}
                yield r
            return
        if responses is not None:
            log.warning("Model %s returned an empty answer", name)
        if main:
            Health.mark(False)

    def _fallback_impl(self) -> Gemini:
        if self._fallback is None:
            self._fallback = Gemini(model=FAST_MODELS[0], retry_options=types.HttpRetryOptions(attempts=1))
        return self._fallback

    def _maybe_probe(self):
        now = time.monotonic()
        if not PROBE_ENABLED or Health.probing or Health.usable() or now - Health.last_probe < PROBE_EVERY:
            return
        Health.probing, Health.last_probe = True, now
        asyncio.get_running_loop().create_task(self._probe())

    async def _probe(self):
        """Tries each model in ROOT_MODELS in turn and uses the first that answers within MAIN_TIMEOUT."""
        try:
            for name in ROOT_MODELS:
                if Pace.wait_for(name) > 0:
                    continue
                Pace.calls.setdefault(name, []).append(time.monotonic())
                start = time.monotonic()
                try:
                    r = await asyncio.wait_for(self.api_client.aio.models.generate_content(
                        model=name, contents="Reply with one word: ok", config=main_config(None, name)), MAIN_TIMEOUT)
                    if r.text and r.text.strip():
                        Health.mark(True, name)
                        log.warning("Background check: %s answered in %.1fs; using it", name, time.monotonic() - start)
                        return
                    log.warning("Background check: %s gave no text", name)
                except errors.APIError as e:
                    log.warning("Background check: %s failed: %s", name, describe_error(e))
                    Pace.after_error(name, e)
                except Exception as e:  # noqa: BLE001 - any failure just means "not this one"
                    log.warning("Background check: %s not answering within %ss (%s)", name, MAIN_TIMEOUT,
                                type(e).__name__)
            Health.mark(False)
        finally:
            Health.probing = False


# ---------- Reply language ----------

def script_of(text: str) -> str:
    """The language a message is written in, from its script (en, hi, te, ta, ...)."""
    return languages.detect(text)


# The page's photo button sends this fixed English line; it must not switch a Telugu or Hindi chat to English.
PHOTO_MESSAGE = "I showed a document photo:"


def reply_language(text: str, earlier: str | None, chosen: str | None = None) -> str:
    """The language to answer in: the one the person picked on the page if any; otherwise the script of their
    message, except for the photo button's fixed message, which keeps the language the chat was already in."""
    if chosen:
        return chosen
    if text.strip().startswith(PHOTO_MESSAGE) and earlier:
        return earlier
    return script_of(text)


async def _translate_all(items: list[str], language: str) -> list[str] | None:
    """Translates a list of strings (the reply and any new phrases from the scheme data) in one Gemini call.
    If a fast model fails (503, 429, a hang or a wrong answer), the other fast model is tried, all within
    STEP_BUDGET seconds. Returns None if no model managed it; the caller then keeps the original text."""
    prompt = (f"Translate each string in this JSON list into simple {language}, in {language} script. "
              "Keep scheme names, numbers, amounts, dates and links exactly as they are. "
              "Return only a JSON list of the translations, in the same order and of the same length.\n\n"
              + json.dumps(items, ensure_ascii=False))
    client = model(FALLBACK_MODEL).api_client
    deadline = time.monotonic() + STEP_BUDGET
    tried: list[str] = []
    while len(tried) < len(FAST_MODELS):
        left = deadline - time.monotonic()
        if left < 3:
            break
        name = await Pace.acquire([m for m in FAST_MODELS if m not in tried], min(ATTEMPT_TIMEOUT, left - 3))
        if name is None:
            log.warning("Translation to %s skipped: fast models at their limit", language)
            break
        tried.append(name)
        try:
            r = await asyncio.wait_for(client.aio.models.generate_content(
                model=name, contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json")),
                max(1.0, min(ATTEMPT_TIMEOUT * 2, deadline - time.monotonic())))
            out = json.loads(r.text)
            if isinstance(out, list) and len(out) == len(items) and all(isinstance(x, str) for x in out):
                return out
            log.warning("Translation to %s on %s came back in the wrong shape", language, name)
        except errors.APIError as e:
            log.warning("Translation to %s on %s failed: %s", language, name, describe_error(e))
            Pace.after_error(name, e)
        except Exception as e:  # noqa: BLE001 - try the other model, else keep the original text
            log.warning("Translation to %s on %s failed (%s)", language, name, type(e).__name__)
    return None


async def finish_reply(callback_context, llm_response):
    """Runs after each model answer of the main agent. On the final text of a turn:
    - if the helpers produced new results, the full scheme list is built in code from those results
      (render.build), in the user's language, and added under Gemini's own introduction and next steps;
    - if the user wrote in Telugu or Hindi and Gemini's text came back mostly in English, it is translated.
    The reply text and any new data phrases are translated together in one call."""
    parts = (llm_response.content.parts if llm_response.content else None) or []
    user = callback_context.user_content
    state = callback_context.state
    want = reply_language(" ".join(p.text or "" for p in (user.parts if user and user.parts else [])),
                          state.get("reply_language"), state.get("chosen_language"))
    state["reply_language"] = want
    if any(p.function_call for p in parts):
        return run_intake_first(parts, llm_response)
    text = "".join(p.text or "" for p in parts if not p.thought).strip()
    if text != BUSY_MESSAGE:
        text = clean_reply(text, has_results=bool(state.get("matches")))
        if not state.get("matches"):  # still asking for facts: no amount can come from a tool yet
            now = " ".join(p.text or "" for p in (user.parts if user and user.parts else []))
            text = without_unsaid_amounts(text, [*(state.get("user_said") or []), now], state.get("profile") or {})
    # A list is shown only once the Verifier has checked the schemes: never unchecked guesses on a busy turn.
    pending = bool(state.get("report_pending")) and render.verified(state.to_dict())
    busy = text == BUSY_MESSAGE
    translate_reply = bool(text) and not busy and not languages.in_script(text, want)
    phrases = render.phrases_to_translate(state.to_dict(), want) if pending and want != "en" else []
    original = "".join(p.text or "" for p in parts if not p.thought).strip()
    if not pending and not translate_reply and text == original:
        return None
    meta = dict(llm_response.custom_metadata or {})
    if translate_reply or phrases:
        items = ([text] if translate_reply else []) + phrases
        out = await _translate_all(items, languages.name(want))
        if out:
            if translate_reply and languages.in_script(out[0], want):
                text = out[0]
                meta["translated_to"] = want
            render.remember(want, phrases, out[1:] if translate_reply else out)
    if pending:
        text = "" if busy else render.without_copied_list(text)
        # The biggest benefit, worked out in code, so the written and spoken answer always says it
        main = benefits.main_sentence(report.build_cards(state.to_dict()), state.get("profile") or {}, want)
        if main and not busy:
            text = (text + "\n\n" if text else "") + main
        state["reply_intro"] = text  # the page shows this above the cards
        if busy:  # Gemini was too busy for the last step; the results are still real, so show them
            text = render.t("intro_found", want)
        text = (text + "\n\n" if text else "") + render.build(state.to_dict(), want)
        state["report_pending"] = False
        meta["report"] = "built-from-tool-results"
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]), custom_metadata=meta)


_ID_WORDS = r"aadhaa?r|\bpan\b|bank account|आधार|पैन|बैंक खाता|ఆధార్|పాన్|బ్యాంక్ ఖాతా"
_NUMBER_WORDS = r"number|\bno\b|details|digits|नंबर|संख्या|विवरण|नम्बर|నంబర్|నెంబర్|సంఖ్య|వివరాలు"


def clean_reply(text: str, has_results: bool) -> str:
    """Code-level guards on Gemini's own words:
    - never ask for ID numbers (Aadhaar, PAN, bank account): any sentence that does is removed;
    - no next steps before there are any results (on a first turn the reply is only the questions)."""
    if not text:
        return text
    lines = text.split("\n")
    if not has_results:
        lines = [x for x in lines if "?" in x  # numbered questions stay
                 or not re.match(r"\s*(\d+[.)]\s|[-*•]\s|\**(next steps|अगले कदम|తదుపరి))", x, re.I)]
    out = []
    for line in lines:
        parts = re.split(r"(?<=[.?!।])\s+", line)
        parts = [x for x in parts if not (re.search(_ID_WORDS, x, re.I) and re.search(_NUMBER_WORDS, x, re.I))]
        out.append(" ".join(parts))
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return cleaned or text


_UNITS = {"lakh": 100000, "लाख": 100000, "లక్ష": 100000, "crore": 10000000, "करोड़": 10000000, "కోట": 10000000,
          "thousand": 1000, "हज़ार": 1000, "हजार": 1000, "వేల": 1000, "వేయి": 1000}
_AMOUNT = r"(\d[\d,]*(?:\.\d+)?)\s*(" + "|".join(_UNITS) + ")?"


def _amounts(text: str) -> list[float]:
    """Sums of money in a sentence (1,000 or more). A bare number that looks like a year is left out."""
    out = []
    for number, unit in re.findall(_AMOUNT, text.lower()):
        value = float(number.replace(",", "")) * _UNITS.get(unit, 1)
        if value >= 1000 and not (not unit and "," not in number and 1900 <= value <= 2100):
            out.append(value)
    return out


def without_unsaid_amounts(text: str, said: list[str], profile: dict) -> str:
    """While facts are still being asked for, removes any statement with an amount the person never said (such as
    "I have noted your cost as 5 lakh"). Questions stay, because they may hold an example amount. If nothing is
    left, the app asks for the missing facts itself."""
    heard = rules.numbers_said(said)
    known = [v for v in profile.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]

    def unsaid(sentence: str) -> bool:
        return not sentence.rstrip().endswith("?") and any(
            not rules.grounded(v, heard) and not any(abs(v - k) < 1 for k in known) for v in _amounts(sentence))
    lines = [[s for s in re.split(r"(?<=[.?!।])\s+", line) if not unsaid(s)] for line in text.split("\n")]
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(" ".join(x) for x in lines)).strip()
    if cleaned or not text.strip():
        return cleaned
    ask = [rules.fact_label(f) for f in rules.missing_facts(profile)[:2]]
    return f"Please tell me {' and '.join(ask)}. Can you share that?" if ask else text


AFTER_INTAKE = {"document_assistant_agent", "scheme_verifier_agent"}
ASK_NOW = ("Ask the user for at most two of these facts now and wait for their answer. Do not call any helper again "
           "for this message, and do not say you noted a fact they did not give.")


def run_intake_first(parts, llm_response):
    """The checklist and the verifier work on the intake's results, so they must not run in the same step as
    the intake. If the model asks for all three at once, only the intake runs now; the main agent then calls
    the other two together (in parallel) in its next step."""
    names = {p.function_call.name for p in parts if p.function_call}
    if "intake_eligibility_agent" not in names or not names & AFTER_INTAKE:
        return None
    keep = [p for p in parts if not (p.function_call and p.function_call.name in AFTER_INTAKE)]
    log.warning("Held back %s until the intake has finished", sorted(names & AFTER_INTAKE))
    return LlmResponse(content=types.Content(role="model", parts=keep), custom_metadata=llm_response.custom_metadata)


class HelperTool(AgentTool):
    """Runs a helper agent. The helpers stop right after their tool runs (no second model call to repeat the
    result), so the main agent is given a short summary of the saved results instead."""

    async def run_async(self, *, args, tool_context):
        state = tool_context.state
        turn = tool_context.invocation_id
        read = state.get("intake_read_turn") == turn  # the intake has already read this message
        if self.agent.name in AFTER_INTAKE and not state.get("matches"):
            if read:
                return {"error": "No matched schemes yet: facts are still missing. " + ASK_NOW}
            return {"error": "No matched schemes yet. Call intake_eligibility_agent first, then call "
                             "document_assistant_agent and scheme_verifier_agent together."}
        if self.agent.name == "intake_eligibility_agent":
            if read:  # no new words from the user, so a second call could only add guesses
                return self._summary(state)
            # The user's own words, so the intake can tell e.g. a pickle business is food processing
            user = tool_context.user_content
            said = " ".join(p.text or "" for p in (user.parts if user and user.parts else [])).strip()
            if said and state.get("user_said_turn") != turn:  # a retry after "busy" is still the same message
                state["user_said_turn"] = turn
                state["user_said"] = (list(state.get("user_said") or []) + [said])[-6:]
        result = await super().run_async(args=args, tool_context=tool_context)
        if isinstance(result, str) and result.strip() == BUSY_MESSAGE:
            return {"error": "busy", "note": "Gemini was too busy for this helper, so nothing was saved yet. "
                    "Do NOT ask the user again for facts they already gave. Call this helper again with the same "
                    "request; if it is still busy, tell the user to wait a minute and send the same message."}
        if self.agent.name == "intake_eligibility_agent":
            state["intake_read_turn"] = turn
        if isinstance(result, str) and result.strip():
            return result
        return self._summary(state)

    def _summary(self, state) -> dict:
        out = render.summary_for(self.agent.name, state.to_dict())
        return {**out, "note": ASK_NOW} if "still_missing" in out else out


def model(name: str = AGENT_MODEL) -> Gemini:
    if name == FALLBACK_MODEL:
        return ResilientGemini(model=name, retry_options=types.HttpRetryOptions(attempts=1))
    return ResilientGemini(model=name, fallback_model=FALLBACK_MODEL, retry_options=types.HttpRetryOptions(attempts=1))


intake_agent = Agent(
    name="intake_eligibility_agent",
    model=model(),
    description="Saves the user's facts, reports which are missing, and runs the rules engine to match schemes.",
    instruction=f"""Today is {TODAY}. You receive facts about a user.
1. Call collect_profile with every fact in the request (convert lakh to rupees: 4 lakh = 400000).
2. If still_missing is not empty, return ONLY the list of missing facts. Do not guess them.
   When nothing is missing, collect_profile runs the rules engine itself. You never decide eligibility yourself.""",
    tools=[tools.collect_profile],
)

document_agent = Agent(
    name="document_assistant_agent",
    model=model(),
    description="Builds the document checklist for the person's matched schemes and records documents shown by photo.",
    instruction="""If the request says the user showed a document photo, call record_document with its type first.
Then call checklist_for_matches (it already knows the person's schemes and leaves out documents that don't apply).
Use generate_checklist only if the request names other schemes.
If you used generate_checklist, return its checklist: document, which schemes need it, and Have or Missing.""",
    tools=[tools.record_document, tools.checklist_for_matches, tools.generate_checklist],
)

verifier_tools = [tools.verify_matched_schemes, tools.check_end_date, tools.check_official_url]
if os.getenv("ENABLE_SEARCH_GROUNDING", "false").lower() == "true":
    # Needs a billed project or event credits: Search grounding is not on the free tier.
    from google.adk.tools.google_search_tool import GoogleSearchTool
    verifier_tools.append(GoogleSearchTool(bypass_multi_tools_limit=True))

verifier_agent = Agent(
    name="scheme_verifier_agent",
    model=model(),
    description="Verifies the person's matched schemes against status, end dates and official pages.",
    instruction=f"""Today is {TODAY}. Call verify_matched_schemes once. It already knows which schemes to check.
Use check_end_date / check_official_url only for a single extra scheme the request asks about.
If a google_search tool is available, use it only to confirm whether a flagged scheme was extended,
and only trust .gov.in results.
For a single extra scheme, return what the tools found in two or three plain sentences.""",
    tools=verifier_tools,
)

root_agent = Agent(
    name="bharat_sahayak",
    model=model(ROOT_MODEL),
    description="Multilingual guide from a citizen's need to a verified, source-linked scheme application plan.",
    instruction=f"""You are BharatSahayak, a patient helper for Indian citizens. Today is {TODAY}.
{{chosen_language_note?}}
Otherwise reply in the language and script of the user's latest message, headings included.
Use short, simple sentences.

Flow:
1. Work out the life situation: business, farmer, student or women_welfare. Anyone who wants to start or run a
   business (a woman too) is "business": never ask a business owner whether they want business or welfare schemes.
   women_welfare is the welfare group, for ANYONE (men too): support for women and girls, a house, an LPG
   connection, a pension, or life or accident insurance. A short opener like "I need help with a house" or
   "pension and insurance" is enough to pick the situation; then ask for the missing facts.
2. Send every fact the user gives to intake_eligibility_agent, in their own words; never add a number they didn't say. If it returns still_missing, ask the user for
   at most TWO of those facts, in plain words. Never ask for a fact you already have.
3. When it returns matched schemes, call document_assistant_agent AND scheme_verifier_agent in the SAME step,
   so they run in parallel. They read the results themselves; just say "for this person's matches".
4. If the user says they uploaded a document photo, send that to document_assistant_agent.

After the helpers return, ALWAYS write a short text (never end a turn with only tool calls). The app adds the
full scheme list, links, documents and disclaimer below your text, in the user's language, straight from the
helpers' results, so do NOT list schemes, links or documents yourself. Write only:
- one or two warm sentences on what you found (for example how many schemes they can apply for now);
- if need_details is not empty, a question for at most TWO of the facts it needs;
- NEVER ask for Aadhaar, PAN, bank account or any other ID number, name or address. Documents are only listed.
- three numbered next steps. They may name ONLY schemes from apply_now, or the alternatives in check_first.
  Never tell anyone to apply for a scheme whose term ended or whose status is not active.
While you are still asking for facts (no helper results yet), write ONLY your questions: no next steps, no advice.
Never invent a scheme, number, date or link that a tool did not return. No source, no claim.""",
    tools=[HelperTool(intake_agent), HelperTool(document_agent), HelperTool(verifier_agent)],
    after_model_callback=finish_reply,
)
