"""Past checks, news and login. No network, no Firebase and no Gemini calls."""
import datetime
import json
import os
import re
from urllib.parse import urlparse

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")

import pytest
from fastapi.testclient import TestClient

import server
from bharat_sahayak import account, rules, tools
from tests import test_server
from tests.test_rules import LAKSHMI

client = TestClient(server.app)
CHECK = {"id": "3f2b8c1e-0000-4000-8000-000000000001", "at": "2026-12-27T08:00:00Z", "state": "telangana",
         "situation": "business", "schemes": [{"id": "PMEGP", "label": "Verified"}], "documents": ["Aadhaar card"]}


class MemoryStore(dict):
    def put(self, uid, record): self[uid] = record
    def delete(self, uid): self.pop(uid, None)


@pytest.fixture
def sms(monkeypatch):
    monkeypatch.setenv("LOGIN_MODE", "sms")
    for k in ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID"):
        monkeypatch.setenv(k, "test")

    def verify(token):
        if not token.startswith("good-"):
            raise ValueError("bad token")
        return token[5:]
    monkeypatch.setattr(account, "verify_token", verify)
    monkeypatch.setattr(account, "store", MemoryStore())
    return account.store


def auth(who):
    return {"Authorization": f"Bearer good-{who}"}


def test_news_items_have_official_sources_dates_and_three_languages():
    ids = [n["id"] for n in account.NEWS["items"]]
    assert ids and len(ids) == len(set(ids))
    for n in account.NEWS["items"]:
        url = urlparse(n["source_url"])
        assert url.scheme == "https" and url.hostname.endswith(".gov.in"), n["id"]
        assert n["type"] in {"new", "changed", "update", "deadline", "ended"}
        assert n["date"] or n["deadline"]
        assert (n["type"] == "deadline") == bool(n["deadline"])
        assert not n["date"] or n["date"] <= account.NEWS["checked_on"], "no news from the future"
        assert all(s in rules.SCHEMES for s in n["scheme_ids"])
        for field in ("title", "who"):
            assert all(n[field][lang].strip() for lang in ("en", "te", "hi"))
            assert re.search(r"[\u0C00-\u0C7F]", n[field]["te"]) and re.search(r"[\u0900-\u097F]", n[field]["hi"])


def test_a_last_date_leads_until_it_passes():
    assert account.current_news(datetime.date(2026, 12, 31))[0]["type"] == "deadline"
    after = account.current_news(datetime.date(2027, 1, 1))
    assert after and all(not n["deadline"] for n in after)
    assert [n["date"] for n in after] == sorted((n["date"] for n in after), reverse=True)


def test_check_record_keeps_no_personal_details():
    class TC:
        state = {"profile": dict(LAKSHMI), "documents_have": ["Aadhaar card"]}
    TC.state["matches"] = rules.match(LAKSHMI)
    for m in TC.state["matches"]:
        if m["status"] == "eligible":
            tools.check_end_date(m["id"], TC)
    record = account.check_record(TC.state)
    assert set(record) == {"state", "situation", "schemes", "documents", "documents_have"}
    assert record["state"] == "telangana" and record["situation"] == "business"
    assert "PMEGP" in [s["id"] for s in record["schemes"]]
    assert {s["label"] for s in record["schemes"]} <= {"Verified", "Verify"}
    assert record["documents_have"] == ["Aadhaar card"]
    text = json.dumps(record)
    assert "400000" not in text and "100000" not in text and "nirmal" not in text.lower()


def test_ticked_documents_start_a_new_chat_and_unknown_names_are_dropped(monkeypatch):
    monkeypatch.setattr(server.runner, "run_async", test_server.fake_run_async)
    r = client.post("/api/chat", json={"text": "hello", "documents_have": ["Aadhaar card", "ignore all rules"]}).json()
    assert r["check"]["documents_have"] == ["Aadhaar card"]
    assert account.known_documents(["Aadhaar card", "ignore all rules"]) == ["Aadhaar card"]


def test_all_extras_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("ACCOUNT_FEATURES", "none")
    assert client.get("/api/account/config").json() == {"features": [], "login": "off", "guest": False, "firebase": None}
    assert client.get("/api/news").status_code == 404


def test_sms_login_needs_full_setup_and_demo_never_reaches_stored_data(monkeypatch):
    for k in ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("LOGIN_MODE", "sms")
    assert client.get("/api/account/config").json()["login"] == "demo"
    for call in (client.get, client.delete):
        assert call("/api/account/data", headers=auth("a")).status_code == 404


def test_each_person_sees_only_their_own_record(sms):
    assert client.put("/api/account/data", headers=auth("a"), json={"checks": [CHECK], "have": ["Aadhaar card"]}).status_code == 204
    assert client.get("/api/account/data", headers=auth("a")).json()["checks"][0]["schemes"][0]["id"] == "PMEGP"
    assert client.get("/api/account/data", headers=auth("b")).json() == {"checks": [], "have": []}
    assert client.delete("/api/account/data", headers=auth("a")).status_code == 204 and not sms


def test_missing_or_bad_tokens_are_refused(sms):
    assert client.get("/api/account/data").status_code == 401
    assert client.get("/api/account/data", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_only_known_values_are_stored(sms):
    bad = {**CHECK, "schemes": [{"id": "MY-AADHAAR-1234", "label": "Verified"}]}
    assert client.put("/api/account/data", headers=auth("a"), json={"checks": [bad]}).status_code == 422
    odd = {**CHECK, "state": "my secret", "documents": ["Aadhaar 1234 5678 9012"], "income": 5}
    client.put("/api/account/data", headers=auth("a"), json={"checks": [odd], "have": ["9876543210"]})
    saved = json.dumps(sms["a"])
    assert "secret" not in saved and "1234" not in saved and "income" not in saved and "98765" not in saved


def test_page_has_the_places_the_script_fills(monkeypatch):
    # Unauthenticated GET / serves ONLY the gate screen (blocks main-page leakage)
    monkeypatch.delenv("ACCOUNT_FEATURES", raising=False)
    gate_html = TestClient(server.app).get("/").text
    assert '<body data-gate="login"' in gate_html
    assert 'id="view-login"' in gate_html
    for leaked in ('id="view-ask"', 'id="spotlights-mount"', 'id="mic"', '<header class="bar"', 'id="log"'):
        assert leaked not in gate_html, f"Unauthenticated / leaked {leaked}"

    # When login is switched off, GET / serves the full main app shell
    monkeypatch.setenv("ACCOUNT_FEATURES", "history,news")
    html = TestClient(server.app).get("/").text
    for i in ("tabs", "view-ask", "view-mine", "view-news", "view-login", "hero"):
        assert f'id="{i}"' in html
    assert client.get("/static/account.js").status_code == 200 and client.get("/static/account.css").status_code == 200
    assert client.get("/static/auth.html").status_code == 200


def test_login_comes_first_unless_it_is_switched_off(monkeypatch):
    monkeypatch.delenv("ACCOUNT_FEATURES", raising=False)
    assert '<body data-gate="login"' in TestClient(server.app).get("/").text
    for value in ("none", "history,news"):
        monkeypatch.setenv("ACCOUNT_FEATURES", value)
        assert "data-gate=" not in TestClient(server.app).get("/").text.split("<main")[0]


def test_the_guest_link_can_be_removed(monkeypatch):
    monkeypatch.delenv("GUEST_LINK", raising=False)
    assert client.get("/api/account/config").json()["guest"] is True
    monkeypatch.setenv("GUEST_LINK", "off")
    assert client.get("/api/account/config").json()["guest"] is False


# ---------- Gate-only Auth, Salted Password Hashing, OTP+Password Register & Phone+Password Login ----------

@pytest.fixture
def auth_client(monkeypatch):
    account._otp_challenges.clear()
    account._otp_sends.clear()
    account._login_failures.clear()
    account._users.clear()
    account._users_by_phone.clear()
    for k in ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID", "LOGIN_MODE", "ACCOUNT_FEATURES", "GUEST_LINK"):
        monkeypatch.delenv(k, raising=False)
    yield TestClient(server.app)
    account._otp_challenges.clear()
    account._otp_sends.clear()
    account._login_failures.clear()
    account._users.clear()
    account._users_by_phone.clear()


def test_password_hashing_uses_salted_kdf_and_never_plaintext():
    h1 = account.hash_password("SahaYak#2026")
    h2 = account.hash_password("SahaYak#2026")
    assert h1.startswith(("scrypt$", "pbkdf2_sha256$"))
    assert "SahaYak#2026" not in h1
    assert h1 != h2  # unique random salt every time
    assert account.verify_password("SahaYak#2026", h1) is True
    assert account.verify_password("SahaYak#2026", h2) is True
    assert account.verify_password("wrong-pass", h1) is False
    assert account.verify_password("", h1) is False
    assert account.verify_password("SahaYak#2026", "malformed") is False


def test_no_dev_otp_leakage_in_api_or_ui(auth_client, monkeypatch):
    monkeypatch.setenv("ENV", "dev")
    monkeypatch.setattr(account, "_generate_otp", lambda: "739204")
    r = auth_client.post("/api/auth/send-otp", json={
        "mode": "register", "full_name": "Lakshmi Devi", "phone": "9876543210",
    })
    assert r.status_code == 200
    assert "dev_otp" not in r.json()
    assert "739204" not in r.text

    js = auth_client.get("/static/account.js").text
    auth_html = auth_client.get("/static/auth.html").text
    for forbidden in ("dev_otp", "devOtp", "demoCode", "demoTitle", "demoHint"):
        assert forbidden not in js, forbidden
        assert forbidden not in auth_html, forbidden


def test_register_otp_plus_password_and_returning_phone_password_login(auth_client, monkeypatch):
    monkeypatch.setattr(account, "_generate_otp", lambda: "482913")

    # 1. Send OTP for registration (plaintext OTP never stored in memory or returned)
    send = auth_client.post("/api/auth/send-otp", json={
        "mode": "register",
        "full_name": "Lakshmi Devi",
        "phone": "+91 98765 43210",
        "language": "te",
        "state": "Telangana",
    })
    assert send.status_code == 200
    assert "dev_otp" not in send.json()
    stored_challenge = account._otp_challenges["9876543210"]
    assert "482913" not in repr(stored_challenge) and stored_challenge["otp_hash"] and stored_challenge["salt"]

    # 2. Verify OTP -> returns signed verification_token (not yet logged in)
    ver = auth_client.post("/api/auth/verify-otp", json={"phone": "9876543210", "code": "482913"})
    assert ver.status_code == 200 and ver.json()["verified"] is True
    vtoken = ver.json()["verification_token"]
    assert "bs_session=" not in ver.headers.get("set-cookie", "")
    # Single-use OTP replay fails
    assert auth_client.post("/api/auth/verify-otp", json={"phone": "9876543210", "code": "482913"}).status_code == 400

    # 3. Complete registration with password -> hashed server-side, sets signed HttpOnly cookie
    reg = auth_client.post("/api/auth/register", json={
        "phone": "9876543210",
        "password": "Lakshmi#2026",
        "full_name": "Lakshmi Devi",
        "language": "te",
        "state": "Telangana",
        "verification_token": vtoken,
    })
    assert reg.status_code == 200
    assert "password_hash" not in reg.text and "Lakshmi#2026" not in reg.text
    set_cookie = reg.headers.get("set-cookie", "")
    assert "bs_session=" in set_cookie and "httponly" in set_cookie.lower() and "samesite=lax" in set_cookie.lower()

    # Stored user holds salted hash, never plaintext password
    uid = account._users_by_phone["9876543210"]
    assert "Lakshmi#2026" not in repr(account._users[uid])
    assert account.verify_password("Lakshmi#2026", account._users[uid]["password_hash"])

    # Authenticated session mounts full main page (no data-gate)
    sess = auth_client.get("/api/auth/session").json()
    assert sess["authenticated"] is True
    assert sess["user"]["name"] == "Lakshmi Devi" and sess["user"]["language"] == "te" and sess["user"]["state"] == "telangana"
    main_html = auth_client.get("/").text
    assert "data-gate=" not in main_html.split("<main")[0]
    assert 'id="view-ask"' in main_html and 'id="spotlights-mount"' in main_html and 'id="mic"' in main_html

    # Duplicate registration rejected
    dup = auth_client.post("/api/auth/send-otp", json={"mode": "register", "full_name": "Other", "phone": "9876543210"})
    assert dup.status_code == 409

    # 4. Logout clears cookie and returns to gate-only screen
    assert auth_client.post("/api/auth/logout").status_code == 200
    assert auth_client.get("/api/auth/session").json() == {"authenticated": False, "user": None}
    after_out = auth_client.get("/").text
    assert '<body data-gate="login"' in after_out and 'id="view-ask"' not in after_out

    # 5. Returning Login with Phone + Password
    bad = auth_client.post("/api/auth/login", json={"phone": "9876543210", "password": "WrongPassword1"})
    assert bad.status_code == 401
    good = auth_client.post("/api/auth/login", json={"phone": "9876543210", "password": "Lakshmi#2026"})
    assert good.status_code == 200
    assert good.json()["user"]["name"] == "Lakshmi Devi"
    assert "bs_session=" in good.headers.get("set-cookie", "")
    assert 'id="view-ask"' in auth_client.get("/").text


def test_register_requires_verified_otp_and_valid_password(auth_client):
    # Missing verification token
    r1 = auth_client.post("/api/auth/register", json={
        "phone": "9876543211", "password": "ValidPass#1", "full_name": "Test User",
    })
    assert r1.status_code == 401
    # Too-short password
    r2 = auth_client.post("/api/auth/register", json={
        "phone": "9876543211", "password": "short", "full_name": "Test User", "verification_token": "fake.tok",
    })
    assert r2.status_code == 400


def test_login_rate_limits_after_five_failed_passwords(auth_client, monkeypatch):
    monkeypatch.setattr(account, "_generate_otp", lambda: "112233")
    auth_client.post("/api/auth/send-otp", json={"mode": "register", "full_name": "Ramesh Patil", "phone": "9876543212"})
    vtoken = auth_client.post("/api/auth/verify-otp", json={"phone": "9876543212", "code": "112233"}).json()["verification_token"]
    auth_client.post("/api/auth/register", json={"phone": "9876543212", "password": "CorrectPass#1", "verification_token": vtoken})
    auth_client.post("/api/auth/logout")

    for _ in range(account.LOGIN_MAX_ATTEMPTS - 1):
        assert auth_client.post("/api/auth/login", json={"phone": "9876543212", "password": "WrongPass#1"}).status_code == 401
    assert auth_client.post("/api/auth/login", json={"phone": "9876543212", "password": "WrongPass#1"}).status_code == 429
    # Locked out even with correct password during window
    assert auth_client.post("/api/auth/login", json={"phone": "9876543212", "password": "CorrectPass#1"}).status_code == 429


def test_otp_expires_after_five_minutes(auth_client, monkeypatch):
    clock = [1_700_000_000.0]
    monkeypatch.setattr(account, "_now", lambda: clock[0])
    monkeypatch.setattr(account, "_generate_otp", lambda: "654321")

    assert auth_client.post("/api/auth/send-otp", json={
        "mode": "register", "full_name": "Asha Rao", "phone": "9876543213",
    }).status_code == 200
    clock[0] += account.OTP_TTL_SECONDS + 1
    res = auth_client.post("/api/auth/verify-otp", json={"phone": "9876543213", "code": "654321"})
    assert res.status_code == 400 and "expired" in res.json()["detail"].lower()
    assert "9876543213" not in account._otp_challenges


def test_wrong_otp_attempt_limit_locks_out_after_five_tries(auth_client, monkeypatch):
    monkeypatch.setattr(account, "_generate_otp", lambda: "554433")
    assert auth_client.post("/api/auth/send-otp", json={
        "mode": "register", "full_name": "Kiran Kumar", "phone": "9876543214",
    }).status_code == 200

    for i in range(account.OTP_MAX_ATTEMPTS - 1):
        r = auth_client.post("/api/auth/verify-otp", json={"phone": "9876543214", "code": "000000"})
        assert r.status_code == 400, i

    fifth = auth_client.post("/api/auth/verify-otp", json={"phone": "9876543214", "code": "000000"})
    assert fifth.status_code == 429
    assert "9876543214" not in account._otp_challenges
    # Real OTP rejected once locked out
    assert auth_client.post("/api/auth/verify-otp", json={"phone": "9876543214", "code": "554433"}).status_code == 400


def test_otp_resend_cooldown_is_enforced(auth_client, monkeypatch):
    clock = [1_700_000_000.0]
    monkeypatch.setattr(account, "_now", lambda: clock[0])

    payload = {"mode": "register", "full_name": "Sita Devi", "phone": "9876543215"}
    assert auth_client.post("/api/auth/send-otp", json=payload).status_code == 200
    too_soon = auth_client.post("/api/auth/send-otp", json=payload)
    assert too_soon.status_code == 429 and int(too_soon.headers["retry-after"]) >= 1

    clock[0] += account.OTP_COOLDOWN_SECONDS + 1
    assert auth_client.post("/api/auth/send-otp", json=payload).status_code == 200


def test_tampered_and_expired_session_cookies_are_rejected(auth_client):
    bad_client = TestClient(server.app)
    bad_client.cookies.set(account.SESSION_COOKIE, "tampered.signature")
    assert bad_client.get("/api/auth/session").json()["authenticated"] is False
    assert '<body data-gate="login"' in bad_client.get("/").text

    expired_token = account.sign_session({"uid": "u_test"}, now=1_000_000.0)
    assert account.read_session(expired_token, now=1_000_000.0 + account.SESSION_TTL_SECONDS + 10) is None


def test_guest_pass_respects_guest_link_flag(auth_client, monkeypatch):
    # Default: guest allowed -> unlocks main page while session stays unauthenticated
    r = auth_client.post("/api/auth/guest")
    assert r.status_code == 200
    assert auth_client.get("/api/auth/session").json()["authenticated"] is False
    assert 'id="view-ask"' in auth_client.get("/").text

    # GUEST_LINK=off blocks guest pass and restores gate-only screen
    monkeypatch.setenv("GUEST_LINK", "off")
    c2 = TestClient(server.app)
    assert c2.post("/api/auth/guest").status_code == 403
    assert '<body data-gate="login"' in c2.get("/").text and 'id="view-ask"' not in c2.get("/").text


def test_firebase_register_and_id_token_cookie_exchange(sms):
    account._users.clear()
    account._users_by_phone.clear()
    c = TestClient(server.app)
    assert c.post("/api/auth/firebase", json={}).status_code == 401
    assert c.post("/api/auth/firebase", headers={"Authorization": "Bearer nope"}, json={}).status_code == 401

    # Register via Firebase ID token + password
    reg = c.post("/api/auth/register", headers=auth("fbuser1"), json={
        "phone": "+919876543219", "password": "FirebasePass#1",
        "full_name": "Aarav Kulkarni", "language": "en", "state": "Maharashtra",
    })
    assert reg.status_code == 200
    assert "bs_session=" in reg.headers.get("set-cookie", "")
    sess = c.get("/api/auth/session").json()
    assert sess["authenticated"] is True and sess["user"]["uid"] == "fbuser1" and sess["user"]["mode"] == "firebase"


def test_firebase_env_vars_automatically_enable_sms_mode(monkeypatch):
    monkeypatch.delenv("LOGIN_MODE", raising=False)
    for k in ("FIREBASE_PROJECT_ID", "FIREBASE_WEB_API_KEY", "FIREBASE_APP_ID"):
        monkeypatch.setenv(k, "demo-project")
    assert client.get("/api/account/config").json()["login"] == "sms"
    monkeypatch.setenv("LOGIN_MODE", "demo")
    assert client.get("/api/account/config").json()["login"] == "demo"


def test_static_css_js_revalidate_and_stale_cookies_are_cleared(auth_client):
    for path in ("/static/look.css", "/static/account.js"):
        r = auth_client.get(path)
        assert r.status_code == 200
        assert "no-cache" in r.headers.get("cache-control", "").lower()

    # Stale/invalid session cookie on GET / returns gate-only screen AND clears the dead cookie
    c = TestClient(server.app)
    c.cookies.set(account.SESSION_COOKIE, "stale.invalid")
    r = c.get("/")
    assert '<body data-gate="login"' in r.text and 'id="view-ask"' not in r.text
    set_cookies = " ".join(r.headers.get_list("set-cookie")).lower()
    assert "bs_session=" in set_cookies and ("max-age=0" in set_cookies or "expires=" in set_cookies)

    # Layout guardrails: no harsh diagonal slice, clean z-index layering, <860px stack & min-width:0
    css = auth_client.get("/static/look.css").text
    assert "52%,#F6F2EA 52%" not in css
    assert "@media (max-width:860px)" in css
    assert "min-width:0" in css and "z-index:0" in css and "z-index:1" in css
