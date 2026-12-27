"""Tools the agents call. They look up data and apply rules; Gemini only asks, explains and writes."""
import asyncio
import datetime
import html
import re
import ssl
import time
from typing import Any

import httpx
from google.adk.tools import ToolContext

from . import rules

PROFILE_KEY = "profile"

try:
    # Use the computer's own certificate store, like a browser does. Certificate checks stay ON.
    # On macOS this can also complete a government site's certificate chain when the site leaves out an
    # intermediate certificate, which Python's default store cannot do.
    import truststore
    SSL_CONTEXT: ssl.SSLContext | bool = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:
    SSL_CONTEXT = True


# ---------- Intake & Eligibility ----------

def collect_profile(facts: dict[str, Any], tool_context: ToolContext) -> dict:
    """Saves facts the user has told you into their profile and returns which facts are still missing.

    Args:
      facts: new facts only, using these keys:
        situation ("business", "farmer", "student" or "women_welfare"; women_welfare is the welfare group for
        anyone, men too: a house, LPG, pension, insurance, and support for women and girls), state, district,
        area ("rural"/"urban"), gender ("female"/"male"/"other"), age,
        category ("general", "sc", "st", "obc", "sebc", "minority"), annual_family_income_inr,
        sector ("manufacturing", "food_processing", "service", "trading"; making ANY food product, such as pickles,
        papad, snacks, sweets, spices, bakery items or millet products, is "food_processing", not "manufacturing"),
        business_activity (what the business makes or does, in a few English words, e.g. "pickle making"),
        project_cost_inr,
        own_contribution_inr, is_new_unit, is_farmer, owns_cultivable_land, course_level ("ug", "pg", "diploma"),
        course_type (for example "engineering"), class12_percentile, admitted_via_cap,
        institution_in_vidyalaxmi_list. Money in rupees as numbers (4 lakh = 400000).
        Yes/no facts as true/false. Other keys that scheme rules use are listed below.
    """
    said = tool_context.state.get("user_said") or []
    profile = dict(tool_context.state.get(PROFILE_KEY, {}))
    new = {k: v for k, v in facts.items() if v is not None and v != ""}
    keep, dropped = rules.check_against_words(new, profile, said)
    profile.update(keep)
    if profile.get("situation") == "business" and rules.welfare_not_business(said):
        profile["situation"] = "women_welfare"  # e.g. a man asking for a house: the welfare group, not business
    if profile.get("state"):
        profile["state"] = rules.canonical_state(profile["state"])
    profile = rules.infer_food_processing(profile, said)
    tool_context.state[PROFILE_KEY] = profile
    missing = rules.missing_facts(profile)
    result = {"profile": profile, "still_missing": missing}
    if dropped:
        result["not_saved"] = {"facts": dropped, "why": (
            "The user's words do not support these values: a number they never said, or a family income they never "
            "mentioned (do not reuse the project cost or loan as income). Ask them instead of guessing, and ask them "
            "to write numbers in digits, for example 400000.")}
    if not missing:  # run the rules engine straight away: saves a model call per turn
        result["results"] = match_schemes(tool_context)["results"]
    _finish(tool_context)
    return result


def _finish(tool_context) -> None:
    """Ends the helper agent's turn right after this tool: the app builds the reply from the saved results,
    so a second model call just to repeat them would only add time and use up the rate limit."""
    actions = getattr(tool_context, "actions", None)
    if actions is not None:
        actions.skip_summarization = True


collect_profile.__doc__ += "\n    All fact keys used by scheme rules: " + ", ".join(rules.all_rule_fields()) + "\n"


def match_schemes(tool_context: ToolContext) -> dict:
    """Runs the deterministic rules engine on the saved profile against every scheme for the user's situation.
    Each result is eligible, not_eligible (with reasons) or needs_info (with the facts to ask for)."""
    profile = tool_context.state.get(PROFILE_KEY, {})
    missing = rules.missing_facts(profile)
    if missing:
        return {"error": "Profile incomplete", "still_missing": missing}
    results = rules.match(profile)
    tool_context.state["matches"] = results
    return {"results": results}


# ---------- Scheme Verifier ----------

def check_end_date(scheme_id: str, tool_context: ToolContext) -> dict:
    """Checks a scheme's status, end date and how old its knowledge-base entry is.
    Returns Verified or Verify with reasons, plus a note if its rules are still a draft summary.

    Args:
        scheme_id: the scheme's id exactly as match_schemes returned it, for example "PMEGP".
    """
    sid = rules.resolve_scheme_id(scheme_id)
    s = rules.SCHEMES.get(sid)
    if not s:
        return {"id": scheme_id, "label": "Verify", "issues": ["Unknown scheme id: use the id from match_schemes."]}
    today = datetime.date.today()
    issues = []
    if s.get("status", "active") != "active":
        issues.append(s.get("status_note") or f"Status is {s.get('status')}.")
    if s.get("end_date") and datetime.date.fromisoformat(s["end_date"]) < today and not issues:  # note says it already
        issues.append(f"Scheme term ended on {s['end_date']}.")
    age = (today - datetime.date.fromisoformat(s["last_checked"])).days
    if age > 90:
        issues.append(f"Our record was last checked {age} days ago.")
    note = None if s.get("rules_reviewed") else "Eligibility rules are a draft summary: confirm on the official site."
    result = {"id": s["id"], "label": "Verify" if issues else "Verified", "issues": issues,
              "end_date": s.get("end_date"), "last_checked": s["last_checked"], "rules_note": note}
    tool_context.state[f"verify_date:{s['id']}"] = result  # one key per scheme: safe when calls run in parallel
    return result


async def check_official_url(scheme_id: str, tool_context: ToolContext) -> dict:
    """Opens the scheme's official source page (allow-listed government domains only) and checks
    that it loads and mentions the scheme.

    Args:
        scheme_id: the scheme's id exactly as match_schemes returned it, for example "PMEGP".
    """
    sid = rules.resolve_scheme_id(scheme_id)
    if not sid:
        return {"id": scheme_id, "ok": False, "issue": "Unknown scheme id: use the id from match_schemes."}
    # Runs in a worker thread, so several pages are fetched at the same time and the server stays responsive.
    result = await asyncio.to_thread(_fetch_and_check, sid)
    tool_context.state[f"verify_url:{sid}"] = result
    return result


def _fetch_and_check(scheme_id: str) -> dict:
    """Tries the scheme's main official page, then its backup government pages, and reports the page
    that was actually checked. A page that could not be opened is never reported as checked."""
    s = rules.SCHEMES.get(scheme_id)
    if not s:
        return {"id": scheme_id, "ok": False, "issue": "Unknown scheme id."}
    urls = [u for u in [s.get("source_url"), *s.get("alt_source_urls", [])] if u]
    if not urls:
        return {"id": scheme_id, "ok": False, "issue": "No official URL recorded yet."}
    tried, results = [], []
    for url in urls:
        result = _check_page(s, url)
        # What was opened, in words: e.g. "PIB release, 28 Oct 2026". A dated release shows the scheme exists;
        # whether it is open today comes from the separate status and end-date check.
        result["source_label"] = s.get("source_labels", {}).get(url, "Official scheme page")
        results.append(result)
        tried.append({"url": url, "ok": result["ok"], "note": result.get("error") or result.get("issue")})
        if result["ok"]:
            return {**result, "tried": tried}
    # No page confirmed the scheme. Prefer reporting a page that loaded but didn't mention it;
    # "unreachable" only when no page could be opened at all.
    loaded = [r for r in results if r.get("reachable")]
    return {**(loaded[0] if loaded else results[-1]), "tried": tried}


def _opens(url: str | None) -> bool | None:
    """Whether an apply page opens at all (any HTTP answer below 500). None when there is no link."""
    if not url:
        return None
    for attempt in range(2):
        try:
            with httpx.Client(verify=SSL_CONTEXT, timeout=8, follow_redirects=True,
                              headers={"User-Agent": "Mozilla/5.0 BharatSahayak"}) as c:
                return c.get(url).status_code < 500
        except httpx.HTTPError:
            if attempt == 0:
                time.sleep(1)
    return False


def _check_page(s: dict, url: str) -> dict:
    scheme_id = s["id"]
    host = re.sub(r"^https?://", "", url).split("/")[0].lower()
    if not any(host.endswith(d) for d in rules.KB["allowed_source_domains"]):
        return {"id": scheme_id, "ok": False, "url": url, "issue": "Source is not on the allow-list."}
    r, error = None, None
    for attempt in range(2):  # one retry: government sites often drop the first connection
        try:
            r = httpx.get(url, timeout=8, follow_redirects=True, verify=SSL_CONTEXT,
                          headers={"User-Agent": "Mozilla/5.0 (BharatSahayak)"})
            break
        except Exception as e:
            error = e
            if attempt == 0:
                time.sleep(1)
    if r is None:
        return {"id": scheme_id, "ok": False, "reachable": False, "url": url,
                "error": f"{type(error).__name__}: {str(error)[:200]}",
                "issue": f"Official page could not be reached just now; details last checked on {s['last_checked']}."}
    # Keep data the server sends inside JSON script blocks (sites such as myScheme put the page's content
    # there and build the page in the browser); drop code and styles.
    data = " ".join(re.findall(r'(?is)<script[^>]*type="application/(?:ld\+)?json"[^>]*>(.*?)</script>', r.text))
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", r.text) + " " + data
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", text)))
    keywords = s.get("source_keywords", [])
    found = [k for k in keywords if k.lower() in text.lower()]
    ok = r.status_code == 200 and (bool(found) or not keywords)
    return {"id": scheme_id, "ok": ok, "reachable": True, "url": str(r.url), "status_code": r.status_code,
            "keywords_found": found, "issue": None if ok else "Page loaded but did not mention the scheme."}


async def verify_matched_schemes(tool_context: ToolContext) -> dict:
    """Verifies every scheme the person is eligible for, using the saved rules-engine results (no ids needed):
    checks each one's status and end date and opens its official page, all at the same time.
    Returns one line per scheme, usable ones first, each labelled Verified, Verify, Needs info or Not eligible
    with the reasons, the official link and, for a lapsed scheme, a working alternative."""
    matches = tool_context.state.get("matches") or []
    ids = [m["id"] for m in matches if m["status"] == "eligible"]
    for sid in ids:
        check_end_date(sid, tool_context)
    pages = await asyncio.gather(*[asyncio.to_thread(_fetch_and_check, sid) for sid in ids])
    for sid, page in zip(ids, pages):
        tool_context.state[f"verify_url:{sid}"] = page
    apply_ok = await asyncio.gather(*[asyncio.to_thread(_opens, rules.SCHEMES[sid].get("apply_url")) for sid in ids])
    for sid, ok in zip(ids, apply_ok):
        tool_context.state[f"apply_ok:{sid}"] = ok
    tool_context.state["report_pending"] = True
    _finish(tool_context)
    from . import report
    cards = report.build_cards(tool_context.state)
    groups = {"apply_now": "Verified", "check_first": "Verify", "need_details": "Needs info", "not_for_you": "Not eligible"}
    return {key: [{
        "id": c["id"], "name": c["name"], "reasons": c["why"],
        "benefit": c["benefit_summary"], "estimated_benefit_inr": c["estimated_benefit_inr"],
        "official_link": c["source_url"], "official_link_is": c["source_label"],
        "apply_link": c["apply_url"] if c["label"] != "Not eligible" else None,
        "alternative": c["alternative"]["name"] if c["alternative"] else None,
    } for c in cards if c["label"] == label] for key, label in groups.items()}


# ---------- Document Assistant ----------

def checklist_for_matches(tool_context: ToolContext) -> dict:
    """Builds the document checklist for every scheme the person is eligible for or may be eligible for,
    using the saved rules-engine results (no ids needed)."""
    state = tool_context.state
    result = build_checklist(checklist_ids(state.get("matches")), state.get(PROFILE_KEY, {}),
                             state.get("documents_have", []))
    state["report_pending"] = True
    _finish(tool_context)
    return result


def build_checklist(scheme_ids: list[str], profile: dict, documents_have: list[str]) -> dict:
    """The combined document checklist for these schemes, worked out in code: documents that don't apply to
    the person are left out, duplicates are merged, and documents shown by photo are marked Have."""
    have = [d.lower() for d in documents_have or []]
    items: dict[str, list[str]] = {}
    unknown = []
    for ref in scheme_ids:
        sid = rules.resolve_scheme_id(ref)
        if not sid:
            unknown.append(ref)
            continue
        for doc in rules.SCHEMES[sid].get("documents", []):
            if not rules.document_applies(doc, profile):
                continue
            doc = rules.canonical_document(doc)
            if sid not in items.setdefault(doc, []):
                items[doc].append(sid)
    checklist = []
    for doc, ids in items.items():
        status = "Have" if any(h in doc.lower() or doc.lower().startswith(h) for h in have) else "Missing"
        checklist.append({"document": doc, "needed_for": ids, "status": status})
    return {"checklist": checklist, "unknown_scheme_ids": unknown}


def checklist_ids(matches: list[dict]) -> list[str]:
    """Documents are listed only for schemes the person can apply for or should check first (eligible on the
    rules), not for schemes that still need a detail or that they don't qualify for."""
    return [m["id"] for m in matches or [] if m["status"] == "eligible"]


def generate_checklist(scheme_ids: list[str], tool_context: ToolContext) -> dict:
    """Builds one combined document checklist for the given scheme ids and marks the documents
    the user has already shown by photo as Have. Documents that don't apply to the person are left out."""
    state = tool_context.state
    result = build_checklist(scheme_ids, state.get(PROFILE_KEY, {}), state.get("documents_have", []))
    state["report_pending"] = True
    return result


def record_document(document_type: str, tool_context: ToolContext) -> dict:
    """Records that the user showed a photo of this document type (for example "Aadhaar card")."""
    have = list(tool_context.state.get("documents_have", []))
    if document_type not in have:
        have.append(document_type)
    tool_context.state["documents_have"] = have
    return {"documents_have": have}
