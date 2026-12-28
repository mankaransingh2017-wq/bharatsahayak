"""The page's look: its files are served, and the opening screen has words for every language it offers."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

client = TestClient(server.app)
PAGE = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")


def test_look_files_are_served():
    css = client.get("/static/look.css")
    assert css.status_code == 200
    fonts = re.findall(r"url\([\"']?(?:/static/)?(fonts/[^)\"']+)", css.text)
    assert fonts
    for font in fonts:
        assert client.get(f"/static/{font}").status_code == 200, font


def test_opening_screen_words_in_each_language():
    say = json.loads(re.search(r"^const SAY=(\{.*\});$", PAGE, re.M).group(1))
    topics = set(re.findall(r'data-topic="(\w+)"', PAGE))
    assert len(topics) == 6
    for code in ("en", "hi", "te"):
        assert set(say[code]["topics"]) == topics == set(say[code]["say"])
        assert set(re.findall(r'data-t="(\w+)"', PAGE)) <= set(say[code])


def test_restart_preserves_chosen_language():
    m = re.search(r"document\.getElementById\('restart'\)\.onclick=\(\)=>\{(.*?)\};", PAGE, re.S)
    assert m and "showLang(chosen||'en')" in m.group(1) and "PAGE.en" not in m.group(1)
