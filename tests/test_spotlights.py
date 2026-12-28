"""Offline unit & integration tests for curated spotlights and deeper card detailing.
Zero Gemini or network calls; verifies strict schemes.json grounding."""
import os
import re
from pathlib import Path
from urllib.parse import urlparse

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

from fastapi.testclient import TestClient

import server
from bharat_sahayak import apply_kit, render, report, rules, spotlights, tools
from tests.test_rules import LAKSHMI, STUDENT

client = TestClient(server.app)


def test_spotlights_endpoint_returns_four_grounded_tracks_in_three_languages():
    allowed = tuple(rules.KB["allowed_source_domains"])
    for lang in ("en", "te", "hi"):
        r = client.get(f"/api/spotlights?lang={lang}")
        assert r.status_code == 200
        body = r.json()
        assert body["language"] == lang
        tracks = {t["id"]: t for t in body["spotlights"]}
        assert set(tracks) == {"women_telangana", "students_mh", "women_business", "farmers_rural"}
        for tid, t in tracks.items():
            assert t["title"].strip() and t["subtitle"].strip() and t["prompt"].strip(), (lang, tid)
            if lang == "te":
                assert re.search(r"[\u0C00-\u0C7F]", t["title"]), tid
            if lang == "hi":
                assert re.search(r"[\u0900-\u097F]", t["title"]), tid
            assert t["schemes"], tid
            for s in t["schemes"]:
                assert s["id"] in rules.SCHEMES, s["id"]
                assert s["agency"] and s["status"] in {"active", "verify", "paused"}
                if s["source_url"]:
                    u = urlparse(s["source_url"])
                    assert u.scheme == "https" and any(u.hostname.endswith(d) for d in allowed), s["source_url"]


def test_spotlights_honestly_reflect_active_paused_and_deadline_states():
    tracks = {t["id"]: {s["id"]: s for s in t["schemes"]}
              for t in client.get("/api/spotlights?lang=en").json()["spotlights"]}

    # Exclusive: Women in Telangana
    tg = tracks["women_telangana"]
    assert {"TG_MAHALAKSHMI", "TG_VADDILENI", "TG_INDLU", "TG_KALYANALAKSHMI", "MUDRA"} <= set(tg)
    assert "bus" in (tg["TG_MAHALAKSHMI"]["watch_out"] or "").lower()
    assert "500" in (tg["TG_MAHALAKSHMI"]["watch_out"] or "")
    assert tg["TG_VADDILENI"]["agency"] == "Telangana Govt"

    # Women Entrepreneurs: PMEGP paused, PMFME verify, MUDRA active
    biz = tracks["women_business"]
    assert biz["MUDRA"]["status"] == "active"
    assert biz["PMEGP"]["status"] == "paused" and biz["PMEGP"]["apply_url"] is None
    assert biz["PMFME"]["status"] == "verify"

    # Students: CSSS deadline shown
    stu = tracks["students_mh"]
    assert stu["CSSS"]["last_date"] == "2026-12-31"
    assert "31 December 2026" in (stu["CSSS"]["deadline_text"] or "")


def test_card_detailing_adds_agency_watch_outs_and_photo_aware_docs():
    class TC:
        state = {"profile": dict(LAKSHMI), "matches": rules.match(LAKSHMI), "documents_have": ["Aadhaar card"]}

    for m in TC.state["matches"]:
        if m["status"] == "eligible":
            tools.check_end_date(m["id"], TC)
            TC.state[f"verify_url:{m['id']}"] = {"ok": True, "reachable": True}

    cards = render.localize_cards(report.build_cards(TC.state), "en", LAKSHMI)
    apply_kit.attach(cards, TC.state, "en")
    spotlights.enrich_cards(cards, TC.state, "en")
    by_id = {c["id"]: c for c in cards}

    assert by_id["MUDRA"]["agency_text"] == "Central Govt"
    assert any("repay" in w.lower() for w in by_id["MUDRA"]["watch_out"])
    mudra_docs = {d["document"]: d["have"] for d in by_id["MUDRA"]["card_docs"]}
    assert mudra_docs["Aadhaar card"] is True
    assert mudra_docs["PAN card"] is False

    assert by_id["PMEGP"]["watch_out"]
    assert any("022-26712087" in w for w in by_id["PMEGP"]["watch_out"])

    # Student card agency check
    stu_state = {"profile": dict(STUDENT), "matches": rules.match(STUDENT), "documents_have": []}
    stu_cards = render.localize_cards(report.build_cards(stu_state), "en", STUDENT)
    spotlights.enrich_cards(stu_cards, stu_state, "en")
    stu_by_id = {c["id"]: c for c in stu_cards}
    assert stu_by_id["MH_RCSM_EBC"]["agency_text"] == "Maharashtra Govt"
    assert stu_by_id["PM_VIDYALAXMI"]["agency_text"] == "Central Govt"
    assert stu_by_id["CSSS"]["card_docs"] == []  # Not eligible -> no document chips


def test_spotlights_static_asset_and_hooks():
    assert client.get("/static/spotlights.js").status_code == 200
    html = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    for needle in ('id="spotlights-mount"', '/static/spotlights.js', 'window.BharatSend', 'glance-strip'):
        assert needle in html, needle
