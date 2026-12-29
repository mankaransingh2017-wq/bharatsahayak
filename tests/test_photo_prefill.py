"""Optional certificate photo prefill (PHOTO_PREFILL). Uses a fake Gemini client — no real API calls."""
import json
import os
import re
from pathlib import Path

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

import pytest
from fastapi.testclient import TestClient

import server
from bharat_sahayak import agent


def _install_fake_gemini(monkeypatch, payload: dict):
    """Installs a fake Gemini client returning `payload` as JSON and recording the prompt sent."""
    agent.Pace.calls.clear()
    agent.Pace.blocked_until.clear()
    captured = {}

    class Models:
        async def generate_content(self, model, contents, config):
            captured["model"] = model
            captured["contents"] = contents
            captured["prompt"] = contents[-1]
            captured["config"] = config
            return type("Resp", (), {"text": json.dumps(payload)})()

    fake = type("Client", (), {"aio": type("Aio", (), {"models": Models()})()})()
    monkeypatch.setattr(server, "gemini", lambda: fake)
    return captured


def _upload_photo():
    return TestClient(server.app).post(
        "/api/detect-document",
        files={"photo": ("cert.jpg", b"\xff\xd8\xff\xe0", "image/jpeg")},
    )


def test_photo_prefill_off_by_default_returns_no_suggested_facts(monkeypatch):
    monkeypatch.delenv("PHOTO_PREFILL", raising=False)
    _install_fake_gemini(monkeypatch, {
        "document_type": "Income certificate",
        "readable": True,
        "note": "Clear photo",
        "suggested_facts": {"annual_family_income_inr": 240000},
    })
    r = _upload_photo()
    assert r.status_code == 200
    body = r.json()
    assert body == {"document_type": "Income certificate", "readable": True, "note": "Clear photo"}
    assert "suggested_facts" not in body


def test_photo_prefill_explicitly_false_returns_no_suggested_facts(monkeypatch):
    monkeypatch.setenv("PHOTO_PREFILL", "false")
    _install_fake_gemini(monkeypatch, {
        "document_type": "Caste certificate",
        "readable": True,
        "note": "",
        "suggested_facts": {"category": "obc"},
    })
    r = _upload_photo()
    assert r.status_code == 200
    assert "suggested_facts" not in r.json()


def test_photo_prefill_on_returns_income_number_for_income_certificate(monkeypatch):
    monkeypatch.setenv("PHOTO_PREFILL", "true")
    _install_fake_gemini(monkeypatch, {
        "document_type": "Income certificate",
        "readable": True,
        "note": "Readable",
        "suggested_facts": {"annual_family_income_inr": 240000},
    })
    r = _upload_photo()
    assert r.status_code == 200
    body = r.json()
    assert body["document_type"] == "Income certificate"
    assert body["suggested_facts"] == {"annual_family_income_inr": 240000}
    assert type(body["suggested_facts"]["annual_family_income_inr"]) is int


@pytest.mark.parametrize("doc_type,raw_cat,expected", [
    ("Caste certificate", "obc", "obc"),
    ("Community certificate", "SC", "sc"),
    ("Caste/Community certificate", "sebc", "sebc"),
    ("Caste certificate", "General", "general"),
    ("Community certificate", "st", "st"),
])
def test_photo_prefill_on_returns_category_for_caste_or_community_certificate(monkeypatch, doc_type, raw_cat, expected):
    monkeypatch.setenv("PHOTO_PREFILL", "true")
    _install_fake_gemini(monkeypatch, {
        "document_type": doc_type,
        "readable": True,
        "note": "",
        "suggested_facts": {"category": raw_cat},
    })
    r = _upload_photo()
    assert r.status_code == 200
    assert r.json()["suggested_facts"] == {"category": expected}


def test_photo_prefill_drops_pii_and_invalid_values(monkeypatch):
    monkeypatch.setenv("PHOTO_PREFILL", "true")

    # 1. Name, ID number, certificate number, address, DOB are stripped even when income is valid
    _install_fake_gemini(monkeypatch, {
        "document_type": "Income certificate",
        "readable": True,
        "note": "",
        "name": "Lakshmi Devi",
        "id_number": "1234 5678 9012",
        "certificate_number": "INC-2026-998877",
        "address": "12 Main Road, Nirmal",
        "dob": "1990-04-15",
        "suggested_facts": {
            "annual_family_income_inr": 240000,
            "name": "Lakshmi Devi",
            "id_number": "1234 5678 9012",
            "address": "Nirmal",
        },
    })
    r = _upload_photo()
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"document_type", "readable", "note", "suggested_facts"}
    assert body["suggested_facts"] == {"annual_family_income_inr": 240000}
    raw_text = r.text.lower()
    for leaked in ("lakshmi", "1234", "inc-2026", "main road", "nirmal", "1990-04-15"):
        assert leaked not in raw_text

    # 2. Income of 0, negative, above 10000000, boolean, float, or text is filtered out
    bad_incomes = [0, -5000, 10000001, True, 240000.5, "240000", "two lakh forty thousand", None]
    for bad in bad_incomes:
        _install_fake_gemini(monkeypatch, {
            "document_type": "Income certificate",
            "readable": True,
            "note": "",
            "suggested_facts": {"annual_family_income_inr": bad},
        })
        res = _upload_photo().json()
        assert "suggested_facts" not in res, f"Expected {bad!r} to be filtered out"

    # 3. Invalid category, unreadable certificate, or non-certificate document is filtered out
    for payload in (
        {"document_type": "Caste certificate", "readable": True, "note": "",
         "suggested_facts": {"category": "obc-ncl"}},
        {"document_type": "Income certificate", "readable": False, "note": "Blurry",
         "suggested_facts": {"annual_family_income_inr": 240000}},
        {"document_type": "Aadhaar card", "readable": True, "note": "",
         "suggested_facts": {"annual_family_income_inr": 240000, "category": "obc"}},
    ):
        _install_fake_gemini(monkeypatch, payload)
        assert "suggested_facts" not in _upload_photo().json(), payload


def test_photo_prefill_prompt_does_not_ask_for_names_ids_or_addresses(monkeypatch):
    monkeypatch.setenv("PHOTO_PREFILL", "true")
    captured = _install_fake_gemini(monkeypatch, {
        "document_type": "Income certificate",
        "readable": True,
        "note": "",
        "suggested_facts": {"annual_family_income_inr": 180000},
    })
    assert _upload_photo().status_code == 200
    prompt = captured["prompt"].lower()
    for forbidden in ("name", "id number", "aadhaar number", "pan number", "certificate number",
                      "address", "date of birth", "dob"):
        assert not re.search(rf"\b{re.escape(forbidden)}\b", prompt), f"Prompt mentioned {forbidden!r}"
    assert "annual_family_income_inr" in prompt and "category" in prompt


def test_index_html_has_localized_prefill_confirm_box():
    html = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    assert "j.suggested_facts" in html and "showPrefillConfirm" in html
    assert "Your certificate shows a family income of ${amt} a year. Use this?" in html
    assert "Your certificate shows the category ${cat}. Use this?" in html
    assert "My yearly family income is ${facts.annual_family_income_inr} rupees" in html
    assert "My category is ${catLabel}" in html
    assert "మీ సర్టిఫికేట్‌లో" in html and "आपके प्रमाणपत्र में" in html
    assert "min-height:44px" in html
