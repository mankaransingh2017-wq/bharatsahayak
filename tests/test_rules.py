"""Run with: pytest -q   (no API key or network needed)"""
import asyncio
from bharat_sahayak import rules

LAKSHMI = {"situation": "business", "state": "Telangana", "district": "Nirmal", "area": "rural",
           "gender": "female", "category": "general", "sector": "food_processing",
           "project_cost_inr": 400000, "own_contribution_inr": 100000, "is_new_unit": True}

LAKSHMI_SAYS = ("నేను తెలంగాణలోని నిర్మల్ జిల్లాలో ఒక గ్రామంలో ఉంటాను. నేను మహిళను, జనరల్ కేటగిరీ. పచ్చళ్ళ తయారీ కొత్త "
                "వ్యాపారం ప్రారంభించాలనుకుంటున్నాను. మొత్తం ప్రాజెక్ట్ ఖర్చు 4 లక్షలు, నా దగ్గర ఒక లక్ష రూపాయలు ఉన్నాయి.")
LAKSHMI_SAYS_EN = ("I live in a village in Nirmal district, Telangana. I am a woman, general category. I want to start a "
                   "new pickle-making business. Total project cost 4 lakh, I have 1 lakh rupees.")
STUDENT_SAYS = ("I'm a first-year engineering (UG) student in Pune, Maharashtra, admitted through CAP. Male, general "
                "category, family income 6 lakh a year. My Class 12 percentile was 88 and my college is on the PM "
                "Vidyalaxmi list. What scholarships or loans can I get?")

STUDENT = {"situation": "student", "state": "Maharashtra", "gender": "male", "category": "general",
           "annual_family_income_inr": 600000, "course_level": "ug", "course_type": "engineering",
           "class12_percentile": 88, "admitted_via_cap": True, "institution_in_vidyalaxmi_list": True}


def by_id(profile):
    return {r["id"]: r for r in rules.match(profile)}


def test_lakshmi():
    r = by_id(LAKSHMI)
    assert r["PMEGP"]["status"] == "eligible" and r["PMEGP"]["estimated_benefit_inr"] == 140000
    assert r["MUDRA"]["status"] == "eligible"
    assert r["PMFME"]["status"] == "eligible"          # rules pass; the Verifier flags its end date
    assert r["TG_TPRIDE"]["status"] == "not_eligible"  # general category
    assert "MH_RCSM_EBC" not in r                      # student schemes are not matched for business


def test_student():
    r = by_id(STUDENT)
    assert r["MH_RCSM_EBC"]["status"] == "eligible"
    assert r["CSSS"]["status"] == "not_eligible"       # income above Rs 4.5 lakh
    assert r["PM_VIDYALAXMI"]["status"] == "eligible"


def test_missing_facts_are_asked():
    p = {"situation": "business", "state": "Telangana"}
    assert "project_cost_inr" in rules.missing_facts(p)
    partial = dict(LAKSHMI); partial.pop("is_new_unit")
    assert by_id(partial)["PMEGP"]["status"] == "needs_info"


def test_dataset_is_well_formed():
    known_ops = {"eq", "ne", "in", "not_in", "lte", "gte", "lt", "gt", "between"}
    ids = [s["id"] for s in rules.KB["schemes"]]
    assert len(ids) == len(set(ids)), "duplicate scheme ids"
    assert len(ids) >= 40
    for s in rules.KB["schemes"]:
        assert set(s["situations"]) <= set(rules.REQUIRED), s["id"]
        for r in s.get("rules", []):
            assert r["op"] in known_ops, (s["id"], r)
            assert r["fail"], s["id"]


def test_every_situation_returns_schemes():
    for situation in rules.REQUIRED:
        assert rules.match({"situation": situation, "state": "Telangana"}), situation


def test_state_names_with_spaces_match():
    p = {"situation": "farmer", "state": "Andhra Pradesh"}
    assert any(r["id"].startswith("AP_") and r["status"] != "not_eligible" for r in rules.match(p))


def test_cards_flag_lapsed_scheme_and_offer_alternative():
    from bharat_sahayak import report, tools

    class TC:
        def __init__(self):
            self.state = {"matches": rules.match(LAKSHMI)}

    tc = TC()
    for sid in ("PMEGP", "MUDRA", "PMFME", "CGTMSE"):
        tools.check_end_date(sid, tc)
        tc.state[f"verify_url:{sid}"] = {"ok": True}  # no network in tests
    cards = {c["id"]: c for c in report.build_cards(tc.state)}
    assert cards["MUDRA"]["label"] == "Verified"
    assert cards["PMEGP"]["label"] == "Verify"
    assert cards["PMEGP"]["alternative"]["id"] == "MUDRA"   # PMEGP paused: working option she qualifies for
    assert cards["PMFME"]["label"] == "Verify"
    assert cards["PMFME"]["alternative"]["id"] == "MUDRA"   # ended scheme gets a working alternative
    assert cards["TG_TPRIDE"]["label"] == "Not eligible"
    assert any(ch["result"] == "fail" for ch in cards["TG_TPRIDE"]["checks"])


def test_unreachable_page_is_not_called_checked_but_can_still_be_the_alternative():
    from bharat_sahayak import report, tools

    class TC:
        state = {"matches": rules.match(LAKSHMI)}

    for sid in ("MUDRA", "CGTMSE", "PMFME"):
        tools.check_end_date(sid, TC)
    TC.state["verify_url:MUDRA"] = {"ok": False, "reachable": False, "issue": "Official page could not be reached just now."}
    TC.state["verify_url:CGTMSE"] = {"ok": True, "reachable": True}
    TC.state["verify_url:PMFME"] = {"ok": True, "reachable": True}
    cards = {c["id"]: c for c in report.build_cards(TC.state)}
    assert cards["MUDRA"]["label"] == "Verify" and cards["MUDRA"]["source_check"] == "unreachable"
    assert cards["CGTMSE"]["label"] == "Verified"
    alt = cards["PMFME"]["alternative"]
    assert alt["id"] == "CGTMSE" and alt["label"] == "Verified"  # a Verified option is preferred
    assert cards["MUDRA"]["alternative"] is None                 # an unreachable page is not a lapsed scheme
    TC.state["verify_url:CGTMSE"] = {"ok": False, "reachable": False}
    cards = {c["id"]: c for c in report.build_cards(TC.state)}
    assert cards["PMFME"]["alternative"]["id"] == "MUDRA"        # both unreachable: best benefit type wins
    assert cards["PMFME"]["alternative"]["source_check"] == "unreachable"


def test_backup_page_is_used_and_linked(monkeypatch):
    from bharat_sahayak import report, tools

    def fake_check(s, url):
        if "kviconline" in url:
            return {"id": s["id"], "ok": False, "reachable": False, "url": url, "error": "ConnectError",
                    "issue": "Official page could not be reached just now."}
        return {"id": s["id"], "ok": True, "reachable": True, "url": url, "status_code": 200}

    monkeypatch.setattr(tools, "_check_page", fake_check)
    r = tools._fetch_and_check("PMEGP")
    assert r["ok"] and "pib.gov.in" in r["url"] and len(r["tried"]) == 2

    class TC:
        state = {"matches": rules.match(LAKSHMI)}
    tools.check_end_date("PMEGP", TC)
    asyncio.run(tools.check_official_url("PMEGP", TC))
    card = {c["id"]: c for c in report.build_cards(TC.state)}["PMEGP"]
    assert card["label"] == "Verify" and card["source_check"] == "live_ok" and "pib.gov.in" in card["source_url"]
    assert card["source_label"] == "PIB release, 28 Oct 2026"

    monkeypatch.setattr(tools, "_check_page", lambda s, url: {"id": s["id"], "ok": False, "reachable": False,
                                                              "url": url, "issue": "could not be reached"})
    r = tools._fetch_and_check("PMEGP")
    assert not r["ok"] and r["reachable"] is False and len(r["tried"]) == 3


def test_scheme_names_and_variants_resolve_to_ids():
    r = rules.resolve_scheme_id
    assert r("PMEGP") == "PMEGP"
    assert r("pmegp") == "PMEGP"
    assert r(rules.SCHEMES["PMEGP"]["name"]) == "PMEGP"
    assert r("Prime Minister's Employment Generation Programme (PMEGP)") == "PMEGP"
    assert r("Prime Minister's Employment Generation Programme") == "PMEGP"
    assert r("Pradhan Mantri MUDRA Yojana") == "MUDRA"
    assert r("PM Formalisation of Micro Food Processing Enterprises") == "PMFME"
    assert r("some scheme that does not exist") is None


def test_tools_save_state_under_the_id_when_given_a_name(monkeypatch):
    from bharat_sahayak import tools
    monkeypatch.setattr(tools, "_check_page", lambda s, url: {"id": s["id"], "ok": True, "reachable": True, "url": url})

    class TC:
        state = {}
    name = rules.SCHEMES["PMEGP"]["name"]
    assert tools.check_end_date(name, TC)["id"] == "PMEGP"
    asyncio.run(tools.check_official_url(name, TC))
    assert "verify_date:PMEGP" in TC.state and "verify_url:PMEGP" in TC.state
    out = tools.generate_checklist([name, "MUDRA", "nonsense"], TC)
    assert any("PMEGP" in i["needed_for"] for i in out["checklist"])
    assert out["unknown_scheme_ids"] == ["nonsense"]


def test_every_short_form_resolves():
    r = rules.resolve_scheme_id
    for sid, s in rules.SCHEMES.items():
        for form in [sid, sid.lower(), s["name"], *s.get("aliases", [])]:
            assert r(form) == sid, (form, r(form))
    assert r("PMMY") == "MUDRA"
    assert r("Pradhan Mantri Mudra Yojana (PMMY)") == "MUDRA"
    assert r("T-PRIDE") == "TG_TPRIDE"
    assert r("Telangana") is None          # shared words identify nothing


def test_documents_that_do_not_apply_are_left_out():
    general = dict(LAKSHMI)
    assert not rules.document_applies("Caste certificate (if SC/ST/OBC)", general)
    assert rules.document_applies("Caste certificate (if SC/ST/OBC)", {**general, "category": "OBC"})
    assert not rules.document_applies("Education certificate (if project above Rs 10 lakh)", general)
    assert rules.document_applies("Aadhaar", general)

    from bharat_sahayak import tools

    class TC:
        state = {"profile": general, "matches": rules.match(general)}
    docs = [i["document"] for i in tools.checklist_for_matches(TC)["checklist"]]
    assert docs and not any("Caste" in d for d in docs)


def test_verify_matched_schemes_groups_every_scheme(monkeypatch):
    from bharat_sahayak import tools
    monkeypatch.setattr(tools, "_check_page", lambda s, url: {"id": s["id"], "ok": True, "reachable": True, "url": url})

    class TC:
        state = {"profile": LAKSHMI, "matches": rules.match(LAKSHMI)}
    out = asyncio.run(tools.verify_matched_schemes(TC))
    ids = {k: [x["id"] for x in v] for k, v in out.items()}
    assert "MUDRA" in ids["apply_now"] and "CGTMSE" in ids["apply_now"]
    assert set(ids["check_first"]) == {"PMEGP", "PMFME"} and all(x["alternative"] for x in out["check_first"])
    assert {"SVANIDHI", "VISHWAKARMA"} <= set(ids["need_details"])
    assert "TG_TPRIDE" in ids["not_for_you"] and out["not_for_you"][0]["apply_link"] is None
    # PMFME's reason states the end of its term once, not twice
    pmfme = next(x for x in out["check_first"] if x["id"] == "PMFME")
    assert len([r for r in pmfme["reasons"] if "2026" in r and "Sep" in r or "09-30" in r]) == 1


def test_checklist_has_no_duplicates():
    from bharat_sahayak import tools

    class TC:
        state = {"profile": LAKSHMI, "matches": rules.match(LAKSHMI)}
    docs = [i["document"] for i in tools.checklist_for_matches(TC)["checklist"]]
    assert len(docs) == len(set(docs))
    assert sum("project report" in d.lower() or "business plan" in d.lower() for d in docs) == 1


def test_no_internal_notes_shown_to_users():
    for s in rules.SCHEMES.values():
        note = s.get("status_note") or ""
        assert "Show as" not in note and "shown as Verify" not in note and "verify before" not in note.lower(), s["id"]


def test_scheme_name_in_server_sent_json_counts_but_not_in_code(monkeypatch):
    from bharat_sahayak import tools

    class R:
        status_code, url = 200, "https://www.myscheme.gov.in/schemes/pmegp"
        def __init__(self, text): self.text = text
    s = rules.SCHEMES["PMEGP"]
    monkeypatch.setattr(tools.httpx, "get", lambda *a, **k: R(
        '<div id="root"></div><script id="__NEXT_DATA__" type="application/json">{"title":"PMEGP"}</script>'))
    assert tools._check_page(s, R.url)["ok"]
    monkeypatch.setattr(tools.httpx, "get", lambda *a, **k: R('<div></div><script>var x="PMEGP"</script>'))
    assert not tools._check_page(s, R.url)["ok"]


def test_caste_certificate_if_applicable_is_left_out_for_general_category():
    assert not rules.document_applies("Caste certificate (if applicable)", {"category": "general"})
    assert rules.document_applies("Caste certificate (if applicable)", {"category": "obc"})
    assert rules.document_applies("Caste certificate (if applicable)", {})  # unknown: keep it


def test_background_review_result_is_saved_with_its_model():
    import asyncio
    from types import SimpleNamespace
    from bharat_sahayak import review
    review.ENABLED = True

    class FakeModels:
        async def generate_content(self, model, contents, config):
            assert "Rules engine" in contents and config.response_mime_type == "application/json"
            return SimpleNamespace(text='{"ok": true, "issues": []}')
    client = SimpleNamespace(aio=SimpleNamespace(models=FakeModels()))

    async def go():
        rid = review.start("report text", {"matches": rules.match(LAKSHMI)}, client)
        await asyncio.gather(*review._tasks)
        return review.results[rid]
    out = asyncio.run(go())
    assert out["status"] == "done" and out["ok"] and out["model"] == review.REVIEW_MODELS[0]


def test_pickle_business_is_food_processing_whatever_sector_the_model_picked():
    for said in (["I want to start a pickle business"], ["నేను పచ్చళ్ళ వ్యాపారం ప్రారంభించాలనుకుంటున్నాను"],
                 ["मैं अचार का व्यवसाय शुरू करना चाहती हूँ"]):
        p = rules.infer_food_processing({**LAKSHMI, "sector": "manufacturing"}, said)
        assert p["sector"] == "food_processing"
        assert by_id(p)["PMFME"]["status"] == "eligible"
    p = rules.infer_food_processing({**LAKSHMI, "sector": "manufacturing", "business_activity": "pickle making"}, [])
    assert p["sector"] == "food_processing"
    # Not food: left alone
    assert rules.infer_food_processing({**LAKSHMI, "sector": "manufacturing"}, ["tailoring unit"])["sector"] == "manufacturing"
    assert rules.infer_food_processing({**LAKSHMI, "sector": "service"}, ["food delivery"])["sector"] == "service"


def test_collect_profile_maps_food_words_from_what_the_user_said():
    from bharat_sahayak import tools

    class TC:
        state = {"user_said": [LAKSHMI_SAYS]}
    out = tools.collect_profile({**LAKSHMI, "sector": "manufacturing"}, TC())
    assert TC.state["profile"]["sector"] == "food_processing"
    assert {r["id"]: r for r in out["results"]}["PMFME"]["status"] == "eligible"


def test_needs_info_reasons_use_plain_words():
    from bharat_sahayak import report
    m = rules.match({**LAKSHMI})
    cards = report.build_cards({"matches": m})
    text = " ".join(w for c in cards if c["label"] == "Needs info" for w in c["why"])
    assert "_" not in text and "selfemployment" not in text


def test_cards_follow_the_reply_language():
    from bharat_sahayak import render, report
    cards = render.localize_cards(report.build_cards({"matches": rules.match(LAKSHMI)}), "te")
    assert all(c["label_text"] in [v[1] for v in render.LABELS.values()] for c in cards)
    assert render.UI["te"]["how"] and "_" not in render.build({"matches": rules.match(LAKSHMI)}, "te")


def test_food_words_match_whole_words_only():
    for text in ("I make pickles at home", "jam making unit", "నేను పచ్చళ్ళు అమ్ముతాను", "ఊరగాయల వ్యాపారం",
                 "मैं अचार बनाती हूँ", "पापड़ का काम"):
        assert rules.mentions_food(text), text
    for text in ("furniture unit in Jammu", "photos attached", "a jammer repair shop", "మీ సహకారం కావాలి",
                 "బట్టల దుకాణం", "सिलाई का काम", "attachment of documents"):
        assert not rules.mentions_food(text), text


def test_numbers_the_user_never_said_are_not_saved():
    keep, dropped = rules.check_against_words({"age": 18, "annual_family_income_inr": 600000}, {}, [STUDENT_SAYS])
    assert dropped == {"age": 18} and keep["annual_family_income_inr"] == 600000
    keep, dropped = rules.check_against_words({"project_cost_inr": 400000, "own_contribution_inr": 100000}, {},
                                              [LAKSHMI_SAYS])
    assert not dropped  # "4 లక్షలు" and "ఒక లక్ష" (one lakh) both count


def test_facts_the_user_stated_are_not_lost():
    keep, _ = rules.check_against_words({"state": "Maharashtra"}, {}, [STUDENT_SAYS])
    assert keep["admitted_via_cap"] is True and keep["institution_in_vidyalaxmi_list"] is True
    assert keep["course_level"] == "ug" and keep["category"] == "general" and keep["gender"] == "male"
    keep, _ = rules.check_against_words({}, {}, [LAKSHMI_SAYS])
    assert keep["gender"] == "female" and keep["area"] == "rural" and keep["state"] == "Telangana"
    # The model's own value wins over a word match
    keep, _ = rules.check_against_words({"gender": "female"}, {}, ["I am the male head of a family"])
    assert keep["gender"] == "female"


def test_documents_list_is_built_in_code_whatever_tool_was_used():
    from bharat_sahayak import render
    state = {"matches": rules.match(LAKSHMI), "profile": LAKSHMI}   # no checklist tool ran at all
    docs = [d["document"] for d in render.checklist(state)]
    assert "Aadhaar card" in docs and "Caste certificate" not in docs
    assert "**Documents**" in render.build(state, "en")


def test_state_spellings_all_find_the_state_schemes():
    for st in ("Telangana", "TS", "Telangana State", "తెలంగాణ", "तेलंगाना"):
        r = by_id({**LAKSHMI, "state": st})
        assert r["TG_RYV"]["status"] == "not_eligible" and r["TG_TPRIDE"]["status"] == "not_eligible", st


def test_documents_only_for_schemes_the_person_qualifies_for():
    from bharat_sahayak import render
    m = rules.match(LAKSHMI)
    docs = [d["document"] for d in render.checklist({"matches": m, "profile": LAKSHMI})]
    assert not any("ending" in d for d in docs)   # no street-vendor certificate (SVANidhi only needs info)


def test_how_i_decided_and_documents_follow_the_language():
    from bharat_sahayak import render, report
    state = {"matches": rules.match(LAKSHMI), "profile": LAKSHMI}
    render.remember("te", ["New unit, not an existing business"], ["కొత్త యూనిట్"])
    cards = {c["id"]: c for c in render.localize_cards(report.build_cards(state), "te")}
    first = cards["PMEGP"]["checks"][0]
    assert first["rule"] == "కొత్త యూనిట్" and first["value"] == "అవును"
    assert cards["PMEGP"]["source_label"] == render.UI["te"]["source"]
    docs = render.documents(state, "te")
    assert docs and all(d["status_text"] in (render.t("have", "te"), render.t("missing", "te")) for d in docs)


def test_hindi_farmer_story():
    farmer = {"situation": "farmer", "state": "Maharashtra", "district": "Nashik",
              "gender": "male", "category": "obc", "is_farmer": True,
              "owns_cultivable_land": True, "land_hectares": 1.5, "age": 42,
              "is_income_tax_payer": False, "is_govt_employee_or_pensioner": False}
    r = by_id(farmer)
    assert r["PMKISAN"]["status"] == "eligible"
    assert r["PMFBY"]["status"] == "eligible"
    assert r["KCC"]["status"] == "eligible"
    assert r["PMKMY"]["status"] == "not_eligible"       # age limit
    assert r["MH_NAMOSHETKARI"]["status"] == "needs_info"


def test_rule_values_read_as_words():
    from bharat_sahayak import render
    assert render.value_text("telangana", "te", "state") == "తెలంగాణ"
    assert render.value_text("telangana", "en", "state") == "Telangana"
    assert render.value_text(25.0, "en", "own_contribution_pct") == "25%"
    assert render.value_text(400000, "hi", "project_cost_inr") == "₹4,00,000"
    assert render.value_text(True, "hi", "is_new_unit") == "हाँ"
