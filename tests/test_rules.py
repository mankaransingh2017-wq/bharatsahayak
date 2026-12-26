"""Run with: pytest -q   (no API key or network needed)"""
import asyncio
from bharat_sahayak import rules

LAKSHMI = {"situation": "business", "state": "Telangana", "district": "Nirmal", "area": "rural",
           "gender": "female", "category": "general", "sector": "food_processing",
           "project_cost_inr": 400000, "own_contribution_inr": 100000, "is_new_unit": True}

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
    for sid in ("PMEGP", "MUDRA", "PMFME"):
        tools.check_end_date(sid, tc)
        tc.state[f"verify_url:{sid}"] = {"ok": True}  # no network in tests
    cards = {c["id"]: c for c in report.build_cards(tc.state)}
    assert cards["PMEGP"]["label"] == "Verified"
    assert cards["PMFME"]["label"] == "Verify"
    assert cards["PMFME"]["alternative"]["id"] == "PMEGP"   # a working subsidy she qualifies for
    assert cards["TG_TPRIDE"]["label"] == "Not eligible"
    assert any(ch["result"] == "fail" for ch in cards["TG_TPRIDE"]["checks"])


def test_unreachable_page_is_not_called_checked_but_can_still_be_the_alternative():
    from bharat_sahayak import report, tools

    class TC:
        state = {"matches": rules.match(LAKSHMI)}

    for sid in ("PMEGP", "MUDRA", "PMFME"):
        tools.check_end_date(sid, TC)
    TC.state["verify_url:PMEGP"] = {"ok": False, "reachable": False, "issue": "Official page could not be reached just now."}
    TC.state["verify_url:MUDRA"] = {"ok": True, "reachable": True}
    TC.state["verify_url:PMFME"] = {"ok": True, "reachable": True}
    cards = {c["id"]: c for c in report.build_cards(TC.state)}
    assert cards["PMEGP"]["label"] == "Verify" and cards["PMEGP"]["source_check"] == "unreachable"
    assert cards["MUDRA"]["label"] == "Verified"
    alt = cards["PMFME"]["alternative"]
    assert alt["id"] == "MUDRA" and alt["label"] == "Verified"   # a Verified option is preferred
    assert cards["PMEGP"]["alternative"] is None                  # an unreachable page is not a lapsed scheme
    TC.state["verify_url:MUDRA"] = {"ok": False, "reachable": False}
    cards = {c["id"]: c for c in report.build_cards(TC.state)}
    assert cards["PMFME"]["alternative"]["id"] == "PMEGP"         # both unreachable: best benefit type wins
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
    assert card["label"] == "Verified" and "pib.gov.in" in card["source_url"]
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
    assert "PMEGP" in ids["apply_now"] and "MUDRA" in ids["apply_now"]
    assert ids["check_first"] == ["PMFME"] and out["check_first"][0]["alternative"]
    assert {"SVANIDHI", "VISHWAKARMA", "CGTMSE"} <= set(ids["need_details"])
    assert "TG_TPRIDE" in ids["not_for_you"] and out["not_for_you"][0]["apply_link"] is None
    # PMFME's reason states the end of its term once, not twice
    assert len([r for r in out["check_first"][0]["reasons"] if "2026" in r and "Sep" in r or "09-30" in r]) == 1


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

    class FakeModels:
        async def generate_content(self, model, contents, config):
            assert "Rules engine" in contents and config.response_mime_type == "application/json"
            return SimpleNamespace(text='{"agrees": true, "issues": []}')
    client = SimpleNamespace(aio=SimpleNamespace(models=FakeModels()))

    async def go():
        rid = review.start("report text", {"matches": rules.match(LAKSHMI)}, client)
        await asyncio.gather(*review._tasks)
        return review.results[rid]
    out = asyncio.run(go())
    assert out["status"] == "done" and out["agrees"] and out["model"] == review.REVIEW_MODELS[0]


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
        state = {"user_said": ["నేను నిర్మల్ జిల్లాలో పచ్చళ్ళ వ్యాపారం ప్రారంభించాలనుకుంటున్నాను"]}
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
