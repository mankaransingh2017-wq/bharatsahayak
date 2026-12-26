"""Builds the report cards from real tool output saved in session state:
the rules engine's matches and the Verifier's checks. Nothing here is hardcoded per scheme."""
from . import rules

LABEL_ORDER = {"Verified": 0, "Verify": 1, "Needs info": 2, "Not eligible": 3}
BENEFIT_RANK = {"grant": 0, "subsidy": 1, "subsidy+loan": 1, "scholarship": 1, "cash": 1, "loan": 2}


def _label(match: dict, date: dict | None, url: dict | None) -> tuple[str, list[str]]:
    if match["status"] == "not_eligible":
        return "Not eligible", match["reasons"]
    if match["status"] == "needs_info":
        return "Needs info", [f"Need to know: {'; '.join(rules.fact_label(f) for f in match['missing_facts'])}."]
    if date is None:  # Verifier did not run for this scheme
        return "Verify", ["Not checked against the official source yet."]
    why = list(date.get("issues", []))
    if url and not url.get("ok"):
        why.append(url.get("issue") or "Official page could not be checked.")
    return ("Verify" if why else "Verified"), why


def _source_check(url: dict | None) -> str:
    """What happened when the Verifier opened the official page."""
    if not url:
        return "not_checked"
    if url.get("ok"):
        return "live_ok"
    if url.get("reachable") is False:
        return "unreachable"
    return "mismatch"


def build_cards(state: dict) -> list[dict]:
    matches = state.get("matches") or []
    cards = []
    for m in matches:
        s = rules.SCHEMES.get(m["id"], {})
        date = state.get(f"verify_date:{m['id']}")
        url = state.get(f"verify_url:{m['id']}")
        label, why = _label(m, date, url)
        cards.append({
            "id": m["id"], "name": m["name"], "label": label, "why": why,
            "benefit_type": m["benefit_type"], "benefit_summary": m["benefit_summary"],
            "estimated_benefit_inr": m["estimated_benefit_inr"],
            "apply_url": m["apply_url"],
            # False when the Verifier could not open the apply page just now; None when not checked.
            "apply_ok": state.get(f"apply_ok:{m['id']}"),
            "apply_help": (s.get("apply_help") or {}).get("en"),
            # Link to the page the Verifier actually opened, when it confirmed the scheme.
            "source_url": url["url"] if url and url.get("ok") and url.get("url") else s.get("source_url"),
            "source_label": (url.get("source_label") if url and url.get("ok") else None)
                            or s.get("source_labels", {}).get(s.get("source_url"), "Official scheme page"),
            "last_checked": s.get("last_checked"), "rules_reviewed": s.get("rules_reviewed", False),
            "checks": m.get("checks", []), "alternative": None,
            "source_check": _source_check(url),
            # Passes the rules and the date/status check; only the live page check may be missing.
            "_term_ok": m["status"] == "eligible" and date is not None and not date.get("issues"),
        })
    # A lapsed or unclear scheme the person passes on rules gets a working alternative they also qualify for.
    # Verified cards come first; a scheme whose page simply couldn't be reached right now can still be
    # suggested, and the alternative says so, but a lapsed or unclear scheme never is.
    for c in cards:
        if c["label"] != "Verify" or c["_term_ok"]:
            continue
        pool = [v for v in cards if v is not c and v["_term_ok"] and v["source_check"] in ("live_ok", "unreachable")]
        if pool:
            best = min(pool, key=lambda v: (v["label"] != "Verified", v["benefit_type"] != c["benefit_type"],
                                            BENEFIT_RANK.get(v["benefit_type"], 3)))
            c["alternative"] = {"id": best["id"], "name": best["name"], "benefit_type": best["benefit_type"],
                                "label": best["label"], "source_check": best["source_check"]}
    for c in cards:
        c.pop("_term_ok")
    cards.sort(key=lambda c: LABEL_ORDER[c["label"]])
    return cards
