"""Offline unit & integration tests for the deterministic 'Help me apply' kit.
Covers every requirement in docs/HELP_ME_APPLY.md §7 with zero Gemini or network calls."""
import datetime
import json
import os
import re
from pathlib import Path

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

from fastapi.testclient import TestClient

import server
from bharat_sahayak import apply_kit, benefits, render, report, rules, tools
from tests import test_server
from tests.test_rules import LAKSHMI, STUDENT

FARMER = {
    "situation": "farmer", "state": "Maharashtra", "district": "Nashik",
    "gender": "male", "category": "obc", "is_farmer": True,
    "owns_cultivable_land": True, "land_hectares": 1.5, "age": 42,
    "is_income_tax_payer": False, "is_govt_employee_or_pensioner": False,
}

CSSS_STUDENT = {
    **STUDENT,
    "district": "Pune",
    "annual_family_income_inr": 350000,
    "class12_percentile": 90,
}


def _verified_state(profile: dict, documents_have: list[str] | None = None,
                    unreachable: set[str] | None = None,
                    apply_down: set[str] | None = None) -> dict:
    """Builds a verified session state without any network or Gemini call."""
    class TC:
        def __init__(self):
            self.state = {
                "profile": dict(profile),
                "matches": rules.match(profile),
                "documents_have": list(documents_have or []),
            }

    tc = TC()
    unreachable = unreachable or set()
    apply_down = apply_down or set()
    for m in tc.state["matches"]:
        if m["status"] == "eligible":
            sid = m["id"]
            tools.check_end_date(sid, tc)
            if sid in unreachable:
                tc.state[f"verify_url:{sid}"] = {
                    "ok": False, "reachable": False,
                    "issue": "Official page could not be reached just now.",
                }
            else:
                tc.state[f"verify_url:{sid}"] = {"ok": True, "reachable": True}
            if sid in apply_down:
                tc.state[f"apply_ok:{sid}"] = False
            else:
                tc.state[f"apply_ok:{sid}"] = True
    return tc.state


def _cards_with_kit(profile: dict, lang: str = "en", documents_have: list[str] | None = None,
                    unreachable: set[str] | None = None, apply_down: set[str] | None = None,
                    today: datetime.date | None = None) -> dict[str, dict]:
    state = _verified_state(profile, documents_have, unreachable, apply_down)
    cards = render.localize_cards(report.build_cards(state), lang, profile)
    apply_kit.attach(cards, state, lang, today=today)
    return {c["id"]: c for c in cards}


# ---------- 1. Three sample stories give the exact buttons in §2 ----------

def test_three_sample_stories_button_visibility():
    lakshmi = _cards_with_kit(LAKSHMI, lang="te")
    assert "apply_kit" in lakshmi["MUDRA"]
    assert "apply_kit" in lakshmi["CGTMSE"]
    assert "apply_kit" not in lakshmi["PMFME"]
    assert "apply_kit" not in lakshmi["PMEGP"]
    assert "022-26712087" in lakshmi["PMEGP"].get("pause_warning", "")

    farmer = _cards_with_kit(FARMER, lang="hi")
    for sid in ("PMKISAN", "KCC", "SHC"):
        assert "apply_kit" in farmer[sid], sid
    for sid in ("PMFBY", "PMKUSUM"):
        assert "apply_kit" not in farmer[sid], sid

    student = _cards_with_kit({**STUDENT, "district": "Pune"}, lang="en")
    for sid in ("PM_VIDYALAXMI", "MH_MAHADBT", "MH_RCSM_EBC"):
        assert "apply_kit" in student[sid], sid
    for sid, card in student.items():
        if card["label"] in ("Not eligible", "Needs info"):
            assert "apply_kit" not in card, sid


# ---------- 2. Ended & paused never get a kit; unreachable page still gets one ----------

def test_ended_and_paused_never_have_kit_but_unreachable_does():
    cards = _cards_with_kit(LAKSHMI, lang="en", unreachable={"MUDRA"}, apply_down={"CGTMSE"})
    assert "apply_kit" not in cards["PMFME"]
    assert "apply_kit" not in cards["PMEGP"]

    # Unreachable official page (date check clean) still gets kit and leads with office
    assert cards["MUDRA"]["label"] == "Verify"
    assert cards["MUDRA"]["source_check"] == "unreachable"
    assert "apply_kit" in cards["MUDRA"]
    assert cards["MUDRA"]["apply_kit"]["lead_with_office"] is True

    # Apply page down also leads with office and hides broken apply_url inside kit
    assert cards["CGTMSE"]["apply_kit"]["lead_with_office"] is True
    assert cards["CGTMSE"]["apply_kit"]["apply_url"] is None

    # Synthetic check for SURYAGHAR (applications_paused: true)
    fake_card = {"id": "SURYAGHAR", "name": "PM Surya Ghar", "label": "Verified",
                 "source_check": "live_ok", "apply_url": "https://pmsuryaghar.gov.in/"}
    fake_state = {
        "profile": {},
        "matches": [{"id": "SURYAGHAR", "status": "eligible"}],
        "verify_date:SURYAGHAR": {"issues": []},
    }
    assert apply_kit.build_kit(fake_card, fake_state, "en") is None


# ---------- 3. apply_steps.json data integrity ----------

def test_apply_steps_coverage_and_confirmation_tiers():
    active_ids = [s["id"] for s in rules.KB["schemes"] if s.get("status", "active") == "active"]
    for sid in active_ids:
        assert sid in apply_kit.SCHEME_STEPS, f"Active scheme missing from apply_steps.json: {sid}"

    for sid, entry in apply_kit.SCHEME_STEPS.items():
        if entry["steps"]:
            assert entry["sources"], f"Steps without source: {sid}"
        if entry["confirmed"] == "not_confirmed":
            assert entry["steps"] == [], f"not_confirmed scheme should have no steps: {sid}"
            if sid in rules.SCHEMES:
                assert entry["sources"] == [], f"not_confirmed scheme in schemes.json has sources: {sid}"

    # Verify not_confirmed scheme (SHC) gets general_steps and the right confidence note
    farmer = _cards_with_kit(FARMER, lang="en")
    shc_kit = farmer["SHC"]["apply_kit"]
    assert shc_kit["confirmed"] == "not_confirmed"
    assert shc_kit["steps"] == apply_kit.GENERAL_STEPS
    assert shc_kit["confidence_note"] == "We could not confirm the exact steps. Ask at the office."

    # Verify official and partly_confirmed notes
    student = _cards_with_kit(STUDENT, lang="en")
    assert student["PM_VIDYALAXMI"]["apply_kit"]["confidence_note"] == "Steps from official sources, checked 27 December 2026"
    assert student["MH_MAHADBT"]["apply_kit"]["confidence_note"] == "Confirm these steps at the office"
    assert student["MH_MAHADBT"]["apply_kit"]["warning"]


# ---------- 4. Extra IDs in apply_steps.json & missing schemes cause no error ----------

def test_extra_and_missing_scheme_ids_do_not_error():
    extras = set(apply_kit.SCHEME_STEPS) - set(rules.SCHEMES)
    assert len(extras) >= 10  # NATIONAL_SCHEMES.md entries present and ignored cleanly

    unknown_card = {
        "id": "UNKNOWN_FUTURE_SCHEME", "name": "Future Scheme",
        "label": "Verified", "source_check": "live_ok",
        "apply_url": "https://example.gov.in/", "apply_ok": True,
    }
    state = {
        "profile": {"state": "Telangana"},
        "matches": [{"id": "UNKNOWN_FUTURE_SCHEME", "status": "eligible"}],
        "verify_date:UNKNOWN_FUTURE_SCHEME": {"issues": []},
    }
    kit = apply_kit.build_kit(unknown_card, state, "en")
    assert kit is not None
    assert kit["confirmed"] == "not_confirmed"
    assert kit["steps"] == apply_kit.GENERAL_STEPS
    assert kit["letters"] and kit["letters"][0]["subject"].endswith("Future Scheme")


# ---------- 5. Lakshmi's MUDRA letter content & blanks ----------

def test_lakshmi_mudra_letter_facts_office_and_blanks():
    cards = _cards_with_kit(LAKSHMI, lang="te")
    kit = cards["MUDRA"]["apply_kit"]
    assert len(kit["letters"]) == 2
    te_letter, en_letter = kit["letters"]
    assert te_letter["lang"] == "te" and en_letter["lang"] == "en"

    txt = en_letter["plain_text"]
    assert "₹4,00,000" in txt
    assert "₹1,00,000" in txt
    assert "Nirmal" in txt
    assert "To, the bank branch, Nirmal, Telangana" in txt
    assert "nearest" not in en_letter["to_line"].lower()
    assert "in your district" not in en_letter["to_line"].lower()
    assert "lakshmi" not in txt.lower()
    for field in ("Date:", "Name:", "Address:", "Phone:", "ID number", "Bank account", "Signature:"):
        assert f"{field}" in txt
    assert txt.count(apply_kit.BLANK) == 7  # Date, Name, Address, Phone, ID, Bank, Signature


# ---------- 6. Missing project cost is omitted, never guessed ----------

def test_missing_project_cost_omitted_from_letter():
    profile = dict(LAKSHMI)
    profile.pop("project_cost_inr")
    letters = apply_kit.build_letters("MUDRA", "Pradhan Mantri MUDRA Yojana",
                                      "your nearest bank branch", profile, [], "en")
    txt = letters[0]["plain_text"]
    assert "Project cost" not in txt
    assert "₹4,00,000" not in txt
    assert "₹1,00,000" in txt  # stated own money still present


# ---------- 7. Private facts (income, category, age) gated by scheme rules ----------

def test_private_facts_only_included_when_scheme_rules_use_them():
    # Student has income=600000, category=general, age=19
    rich_student = {**STUDENT, "district": "Pune", "age": 19}
    cards = _cards_with_kit(rich_student, lang="en")

    # PM_VIDYALAXMI rules only check institution_in_vidyalaxmi_list -> no income, category, or age
    vl_letter = cards["PM_VIDYALAXMI"]["apply_kit"]["letters"][0]
    vl_txt = vl_letter["plain_text"]
    vl_facts = " ".join(vl_letter["facts"]).lower()
    assert "6,00,000" not in vl_txt and "income" not in vl_facts
    assert "category" not in vl_facts
    assert "age" not in vl_facts and "19" not in vl_facts

    # MH_MAHADBT rules only check course_level -> no income, category, or age
    dbt_letter = cards["MH_MAHADBT"]["apply_kit"]["letters"][0]
    dbt_txt = dbt_letter["plain_text"]
    dbt_facts = " ".join(dbt_letter["facts"]).lower()
    assert "6,00,000" not in dbt_txt and "income" not in dbt_facts
    assert "category" not in dbt_facts
    assert "age" not in dbt_facts and "19" not in dbt_facts

    # MH_RCSM_EBC rules use annual_family_income_inr & category (NOT age) -> includes income & category, not age
    ebc_txt = cards["MH_RCSM_EBC"]["apply_kit"]["letters"][0]["plain_text"]
    assert "₹6,00,000" in ebc_txt
    assert "Category:" in ebc_txt
    assert "Age:" not in ebc_txt

    # Derived rule check: PMEGP uses is_special_category -> expands to gender & category
    pmegp_fields = apply_kit.scheme_rule_fields("PMEGP")
    assert {"gender", "category"} <= pmegp_fields

    # Farmer has age=42, category=obc; PMKISAN does not use age or category
    farmer_cards = _cards_with_kit(FARMER, lang="en")
    pk_txt = farmer_cards["PMKISAN"]["apply_kit"]["letters"][0]["plain_text"]
    assert "Age:" not in pk_txt and "42" not in pk_txt
    assert "Category:" not in pk_txt and "OBC" not in pk_txt


# ---------- 8. Forbidden words, no expected benefit amount, disclaimer present ----------

def test_letter_wording_guardrails_and_no_benefit_amounts():
    forbidden = re.compile(r"\b(approved|eligible|entitled)\b", re.I)
    scenarios = [
        (LAKSHMI, "te"),
        (FARMER, "hi"),
        ({**STUDENT, "district": "Pune"}, "en"),
        (CSSS_STUDENT, "en"),
    ]
    for profile, lang in scenarios:
        cards = _cards_with_kit(profile, lang=lang, today=datetime.date(2026, 12, 28))
        for sid, card in cards.items():
            kit = card.get("apply_kit")
            if not kit:
                continue
            b = benefits.benefit(sid, profile, "en")
            est = card.get("estimated_benefit_inr")
            for lt in kit["letters"]:
                txt = lt["plain_text"]
                assert not forbidden.search(txt), f"Forbidden word in {sid} ({lt['lang']}): {txt}"
                assert lt["bottom"] == apply_kit.LETTER_TEXT[lt["lang"]]["bottom"]
                assert lt["bottom"] in txt
                if est:
                    assert render._rupees(est) not in txt
                if b and b.get("amount") and b["amount"] not in (
                    render._rupees(profile["project_cost_inr"]) if "project_cost_inr" in profile else "",
                    render._rupees(profile["own_contribution_inr"]) if "own_contribution_inr" in profile else "",
                    render._rupees(profile["annual_family_income_inr"]) if "annual_family_income_inr" in profile else "",
                ):
                    assert b["amount"] not in txt, f"Expected benefit {b['amount']} leaked into {sid} letter"


# ---------- 9. Localization in English, Telugu and Hindi ----------

def test_headings_steps_and_letters_in_en_te_hi():
    for code in ("en", "te", "hi"):
        lbl = apply_kit.labels(code)
        assert lbl["help_me_apply"] and lbl["make_letter"] and lbl["what_to_do"]

    # Telugu chat -> 2 letters [te, en], Telugu steps on MUDRA and CGTMSE
    te_cards = _cards_with_kit(LAKSHMI, lang="te")
    mudra_te = te_cards["MUDRA"]["apply_kit"]
    assert len(mudra_te["letters"]) == 2
    assert [lt["lang"] for lt in mudra_te["letters"]] == ["te", "en"]
    assert len(mudra_te["steps"]) == 5
    assert all(re.search(r"[\u0C00-\u0C7F]", s) for s in mudra_te["steps"])
    assert re.search(r"[\u0C00-\u0C7F]", te_cards["CGTMSE"]["apply_kit"]["steps"][0])

    # Hindi chat -> 2 letters [hi, en], Hindi steps on PMKISAN, KCC, SHC
    hi_cards = _cards_with_kit(FARMER, lang="hi")
    for sid in ("PMKISAN", "KCC", "SHC"):
        k = hi_cards[sid]["apply_kit"]
        assert [lt["lang"] for lt in k["letters"]] == ["hi", "en"]
        assert all(re.search(r"[\u0900-\u097F]", s) for s in k["steps"]), sid

    # English chat -> 1 letter [en]
    en_cards = _cards_with_kit(STUDENT, lang="en")
    for sid in ("PM_VIDYALAXMI", "MH_MAHADBT", "MH_RCSM_EBC"):
        k = en_cards[sid]["apply_kit"]
        assert [lt["lang"] for lt in k["letters"]] == ["en"], sid


# ---------- 10. CSSS last_date boundary (IST) ----------

def test_csss_last_date_before_and_after_deadline():
    # On 31 December 2026 (IST): still open
    on_last_day = _cards_with_kit(CSSS_STUDENT, lang="en", today=datetime.date(2026, 12, 31))
    csss_open = on_last_day["CSSS"]["apply_kit"]
    assert csss_open["expired"] is False
    assert csss_open["last_date_text"] == "Apply by 31 December 2026"
    assert len(csss_open["steps"]) == 4
    assert csss_open["can_make_letter"] is True
    assert len(csss_open["letters"]) == 1

    # On 1 January 2027 (IST): passed, steps replaced, letter hidden
    day_after = _cards_with_kit(CSSS_STUDENT, lang="en", today=datetime.date(2027, 1, 1))
    csss_closed = day_after["CSSS"]["apply_kit"]
    assert csss_closed["expired"] is True
    assert csss_closed["last_date_text"] == "The last date has passed. Ask whether applications will open again."
    assert csss_closed["steps"] == []
    assert csss_closed["can_make_letter"] is False
    assert csss_closed["letters"] == []


# ---------- 11. APPLY_KIT=off sends no kit data ----------

def test_apply_kit_off_removes_all_kit_data(monkeypatch):
    monkeypatch.setenv("APPLY_KIT", "off")
    monkeypatch.setattr(server.runner, "run_async", test_server.fake_run_async)
    r = TestClient(server.app).post("/api/chat/stream", json={"text": "hello"})
    done = [json.loads(line) for line in r.text.splitlines() if line.strip()][-1]
    assert done["cards"]
    for c in done["cards"]:
        assert "apply_kit" not in c
        assert "pause_warning" not in c


def test_stream_includes_apply_kit_by_default(monkeypatch):
    monkeypatch.delenv("APPLY_KIT", raising=False)
    monkeypatch.setattr(server.runner, "run_async", test_server.fake_run_async)
    r = TestClient(server.app).post("/api/chat/stream", json={"text": "hello", "lang": "te"})
    done = [json.loads(line) for line in r.text.splitlines() if line.strip()][-1]
    by_id = {c["id"]: c for c in done["cards"]}
    assert "apply_kit" in by_id["MUDRA"]
    assert "apply_kit" in by_id["CGTMSE"]
    assert "apply_kit" not in by_id["PMFME"]
    assert "apply_kit" not in by_id["PMEGP"]


# ---------- 12. Document photo updates kit papers and letter ----------

def test_document_photo_updates_kit_and_letter():
    before = _cards_with_kit(LAKSHMI, lang="en", documents_have=[])["MUDRA"]["apply_kit"]
    assert "Aadhaar card" in before["papers"]["missing"]
    assert "Aadhaar card" not in before["papers"]["have"]
    assert "Aadhaar card" in before["letters"][0]["papers_missing"]
    assert before["letters"][0]["papers_have"] == []

    after = _cards_with_kit(LAKSHMI, lang="en", documents_have=["Aadhaar card"])["MUDRA"]["apply_kit"]
    assert "Aadhaar card" in after["papers"]["have"]
    assert "Aadhaar card" not in after["papers"]["missing"]
    assert "Aadhaar card" in after["letters"][0]["papers_have"]
    assert "Aadhaar card" not in after["letters"][0]["papers_missing"]
    # also_ask_about is kept strictly separate from Have/Missing
    assert after["also_ask_about"]
    for extra in after["also_ask_about"]:
        assert extra not in after["papers"]["have"] and extra not in after["papers"]["missing"]


# ---------- 13. Static assets & index.html hooks ----------

def test_apply_static_files_served_and_hooked():
    client = TestClient(server.app)
    assert client.get("/static/apply.js").status_code == 200
    assert client.get("/static/apply.css").status_code == 200
    html = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    assert '/static/apply.css' in html
    assert '/static/apply.js' in html
    assert 'ApplyKit?.enhanceCard' in html
