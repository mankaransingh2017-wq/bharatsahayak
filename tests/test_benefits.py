"""What each scheme gives, worked out in code: amounts, kinds and honest totals for the three sample stories."""
import os

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

from bharat_sahayak import benefits, render, report, rules, tools
from tests.test_rules import LAKSHMI, STUDENT

FARMER = {"situation": "farmer", "state": "Maharashtra", "district": "Nashik", "gender": "male", "category": "obc",
          "is_farmer": True, "owns_cultivable_land": True, "land_hectares": 1.5, "age": 42,
          "is_income_tax_payer": False, "is_govt_employee_or_pensioner": False}


def checked(profile):
    state = {"profile": profile, "matches": rules.match(profile)}

    class Ctx:
        pass
    Ctx.state = state
    for m in state["matches"]:
        if m["status"] == "eligible":
            tools.check_end_date(m["id"], Ctx)
    return state, report.build_cards(state)


def test_every_scheme_has_a_benefit_and_an_about_in_three_languages():
    for sid in rules.SCHEMES:
        for lang in ("en", "te", "hi"):
            b = benefits.benefit(sid, {}, lang)
            assert b and b["kind"] in {"grant", "yearly", "monthly", "fees", "loan", "cover", "pension", "savings",
                                       "in_kind", "service"}, sid
            assert b["line"] and (b["amount"] is None or b["amount"] in b["line"]), (sid, lang)
            assert benefits.about(sid, lang), (sid, lang)


def test_lakshmi_sums():
    state, cards = checked(LAKSHMI)
    pmegp = benefits.benefit("PMEGP", LAKSHMI, "en")
    assert pmegp["amount_inr"] == 140000 and pmegp["kind"] == "grant"        # 35%: woman, rural
    assert pmegp["basis"] == "35% of your ₹4 lakh project, land not counted"
    mudra = benefits.benefit("MUDRA", LAKSHMI, "en")
    assert mudra["kind"] == "loan" and mudra["amount_inr"] == 300000 and "repaid" in mudra["kind_text"]
    # PMEGP is paused (Verify), so Lakshmi has no Verified non-repayable grant to total right now
    assert benefits.total(cards, LAKSHMI, "te") is None
    assert benefits.main_sentence(cards, LAKSHMI, "te") == ""
    # When PMEGP is Verified, its ₹1,40,000 grant is totalled and the MUDRA loan is left out
    open_cards = [{"id": "PMEGP", "name": rules.SCHEMES["PMEGP"]["name"], "label": "Verified"},
                  {"id": "MUDRA", "name": rules.SCHEMES["MUDRA"]["name"], "label": "Verified"}]
    total = benefits.total(open_cards, LAKSHMI, "te")
    assert total["once_inr"] == 140000 and total["yearly_inr"] == 0          # the loan is not counted
    assert total["amount"] in total["line"] and "రుణాలు" in total["note"]
    assert "₹1,40,000" in benefits.main_sentence(open_cards, LAKSHMI, "te")
    assert benefits.benefit("PMEGP", LAKSHMI, "te")["basis"] == "మీ ₹4 లక్షల ప్రాజెక్టులో 35%, భూమి లెక్కలోకి రాదు"


def test_farmer_sums():
    state, cards = checked(FARMER)
    total = benefits.total(cards, FARMER, "hi")
    assert total["yearly_inr"] == 6000 and total["once_inr"] == 0            # PM-KISAN; Namo Shetkari needs info
    assert benefits.benefit("PMKISAN", FARMER, "hi")["line"] == "₹6,000 सालाना"
    assert benefits.benefit("KCC", FARMER, "hi")["amount"] is None            # no figure the source gives
    assert benefits.benefit("PMFBY", FARMER, "en")["kind"] == "cover"


def test_student_has_no_made_up_total():
    state, cards = checked(STUDENT)
    assert benefits.total(cards, STUDENT, "en") is None                       # loans and fee help only
    assert benefits.benefit("PM_VIDYALAXMI", STUDENT, "en")["kind"] == "loan"


def test_totals_never_double_count():
    # PM-KISAN and Annadata Sukhibhava are both farm income support in AP: only the larger counts
    cards = [{"id": "PMKISAN", "label": "Verified"}, {"id": "AP_ANNADATA", "label": "Verified"}]
    t = benefits.total(cards, {"state": "Andhra Pradesh"}, "en")
    assert t["yearly_inr"] == 20000 and "larger one" in t["note"]
    # PMFME is "up to" (land and sheds don't count), so it never joins a total next to PMEGP
    cards = [{"id": "PMEGP", "label": "Verified"}, {"id": "PMFME", "label": "Verified"}]
    assert benefits.total(cards, LAKSHMI, "en")["once_inr"] == 140000
    # AP Annadata already includes PM-KISAN's ₹6,000
    t = benefits.total([{"id": "PMKISAN", "label": "Verified"}, {"id": "AP_ANNADATA", "label": "Verified"}], {}, "en")
    assert t["yearly_inr"] == 20000
    # monthly money counts as a year; "up to" ceilings and ended schemes don't count
    t = benefits.total([{"id": "MH_LADKIBAHIN", "label": "Verified"}, {"id": "APY", "label": "Verified"},
                        {"id": "TG_RYV", "label": "Verified"}, {"id": "PMKISAN", "label": "Verify"}], {}, "en")
    assert t is None              # Ladki Bahin's figure has no 2026 official page: shown with a note, never added
    t = benefits.total([{"id": "AP_ANNADATA", "label": "Verified"}, {"id": "APY", "label": "Verified"},
                        {"id": "TG_RYV", "label": "Verified"}, {"id": "PMKISAN", "label": "Verify"}], {}, "en")
    assert t["yearly_inr"] == 20000 and t["once_inr"] == 0


def test_per_acre_and_caps():
    assert benefits.benefit("TG_RYTHUBHAROSA", {"land_hectares": 1.5}, "en")["amount_inr"] == 44400   # 3.7 acres
    assert benefits.benefit("TG_RYTHUBHAROSA", {}, "en")["amount"] is None
    capped = benefits.benefit("PMFME", {"project_cost_inr": 5000000}, "en")
    assert capped["amount_inr"] == 1000000 and "at most ₹10 lakh" in capped["basis"]


def test_cards_and_text_carry_the_benefit():
    state, cards = checked(LAKSHMI)
    local = {c["id"]: c for c in render.localize_cards(cards, "te", LAKSHMI)}
    assert local["PMEGP"]["benefit"]["amount"] == "₹1,40,000" and local["PMEGP"]["about"]
    text = render.build(state, "en")
    assert "about ₹1,40,000" in text and "about ₹3,00,000" in text
    farmer_state, _ = checked(FARMER)
    assert "Every year: about ₹6,000" in render.build(farmer_state, "en")


# ---- people outside the stories: no amount is better than a wrong one ----
V = lambda *ids: [{"id": i, "label": "Verified", "name": i} for i in ids]


def test_pmegp_needs_category_and_area_for_a_man():
    man = {"gender": "male", "area": "rural", "project_cost_inr": 500000, "sector": "manufacturing"}
    assert benefits.benefit("PMEGP", man, "en")["amount"] is None              # 25% or 35%: unknown
    assert benefits.benefit("PMEGP", dict(man, category="SC"), "en")["amount_inr"] == 175000
    assert benefits.benefit("PMEGP", dict(man, category="General"), "en")["amount_inr"] == 125000
    woman = {"gender": "female", "project_cost_inr": 500000, "sector": "manufacturing"}
    assert benefits.benefit("PMEGP", woman, "en")["amount"] is None            # rural or urban: unknown


def test_pmegp_cost_limits_and_zero():
    w = {"gender": "female", "area": "rural", "sector": "service"}
    assert benefits.benefit("PMEGP", dict(w, project_cost_inr=0), "en")["amount"] is None
    assert benefits.benefit("PMEGP", dict(w, project_cost_inr=2500000), "en")["amount"] is None
    assert benefits.benefit("PMEGP", dict(w, sector="manufacturing", project_cost_inr=2500000), "en")["amount_inr"] == 875000
    assert benefits.benefit("PMEGP", dict(w, sector=None, project_cost_inr=2500000), "en")["amount"] is None
    assert benefits.benefit("PMEGP", dict(w, sector="manufacturing", project_cost_inr=6000000), "en")["amount"] is None


def test_stipends_and_lek_ladki_never_in_totals():
    youth = {"state": "Maharashtra", "education": "graduate", "age": 22}
    assert benefits.total(V("MH_CMYKPY", "PMIS"), youth, "en") is None
    assert benefits.main_sentence(V("MH_CMYKPY", "PMIS"), youth, "en") == ""
    assert benefits.total(V("MH_LEKLADKI"), {"state": "Maharashtra"}, "en") is None
    assert benefits.main_sentence(V("MH_LEKLADKI"), {"state": "Maharashtra"}, "en") == ""
    assert "month" in benefits.benefit("PMIS", youth, "en")["line"]


def test_vishwakarma_and_loans_are_marked_as_conflicting():
    for sid in ("VISHWAKARMA", "MUDRA", "PMEGP", "SVANIDHI"):
        for lang in ("en", "te", "hi"):
            assert any(w in benefits.benefit(sid, {"trade_in_vishwakarma_trades": True}, lang)["note"]
                       for w in ("Vishwakarma", "PMEGP")), (sid, lang)
    assert benefits.benefit("VISHWAKARMA", {}, "en")["lead"] == "up to"


def test_words_where_the_amount_depends_on_unknowns():
    assert benefits.benefit("AP_NTRBHAROSA", {"age": 70}, "en")["amount"] is None
    assert "15,000" in benefits.benefit("AP_NTRBHAROSA", {}, "en")["line"]
    ryv = benefits.benefit("TG_RYV", {"project_cost_inr": 200000}, "en")
    assert ryv["amount"] is None and "%" not in ryv["line"]
    assert benefits.total(V("TG_RYV", "AP_NTRBHAROSA"), {}, "en") is None


def test_mudra_and_pmfme_caps_and_zero():
    assert benefits.benefit("MUDRA", {"loan_needed_inr": 0}, "en")["amount"] is None
    assert benefits.benefit("MUDRA", {"loan_needed_inr": -5}, "en")["amount"] is None
    big = benefits.benefit("MUDRA", {"loan_needed_inr": 1800000}, "en")
    assert big["amount"] is None or big["amount_inr"] <= 1000000              # Tarun Plus is for repeat borrowers
    f = benefits.benefit("PMFME", {"project_cost_inr": 4000000}, "en")
    assert f["amount_inr"] == 1000000 and f["lead"] == "up to"
    assert benefits.benefit("PMFME", {"project_cost_inr": 0}, "en")["amount"] is None
    assert benefits.benefit("PMKISAN_ACRE" if "PMKISAN_ACRE" in benefits.TABLE else "TG_RYTHUBHAROSA",
                            {"land_hectares": 0}, "en")["amount"] is None


def test_label_and_large_line_never_repeat():
    for sid in benefits.TABLE:
        for lang in ("en", "te", "hi"):
            b = benefits.benefit(sid, {}, lang)
            assert b["headline"] != b["kind_text"], (sid, lang)
            if b["amount"] is None:
                assert b["line"] != b["kind_text"], (sid, lang)


def test_vidyalaxmi_interest_help_only_up_to_8_lakh():
    assert benefits.benefit("PM_VIDYALAXMI", {"annual_family_income_inr": 900000}, "en")["basis"] == ""


def test_unconfirmed_figures_have_a_check_note_and_stay_out_of_totals():
    for sid in ("MH_NAMOSHETKARI", "MH_LADKIBAHIN", "TG_INDLU", "TG_KALYANALAKSHMI"):
        for lang in ("en", "te", "hi"):
            b = benefits.benefit(sid, {}, lang)
            assert b["amount"] and b["note"], (sid, lang)
        assert benefits.total(V(sid), {}, "en") is None and benefits.main_sentence(V(sid), {}, "en") == ""
    for sid in ("TG_ATMIYA", "AP_THALLIKI"):
        assert benefits.benefit(sid, {}, "en")["amount"] is None
    assert "11 months" in benefits.benefit("MH_CMYKPY", {}, "en")["note"]


def test_notes_only_where_they_apply():
    # the 5-year Vishwakarma rule is shown only to someone in one of its trades
    for sid in ("PMEGP", "MUDRA", "SVANIDHI"):
        assert benefits.benefit(sid, LAKSHMI, "en")["note"] == ""
        assert "Vishwakarma" in benefits.benefit(sid, dict(LAKSHMI, trade_in_vishwakarma_trades=True), "en")["note"]
    # Tarun Plus only above ₹10 lakh
    assert "Tarun" not in benefits.benefit("MUDRA", {"project_cost_inr": 500000, "own_contribution_inr": 50000}, "en")["note"]
    assert "Tarun" in benefits.benefit("MUDRA", {"project_cost_inr": 1500000, "own_contribution_inr": 100000}, "en")["note"]
    # PMIS says "12 months" once
    b = benefits.benefit("PMIS", {}, "en")
    assert (b["line"] + b["basis"] + b["note"]).count("12 months") == 1


def test_small_project_is_micro_without_asking():
    p = rules.derive({"project_cost_inr": 400000})
    assert p["enterprise_size"] == "micro"
    assert "enterprise_size" not in rules.derive({"project_cost_inr": 50000000})
    assert rules.derive({"project_cost_inr": 400000, "enterprise_size": "small"})["enterprise_size"] == "small"
