"""The languages people can choose. Telugu, Hindi and English have hand-written screen text in render.py; any other
language here gets its fixed text from a language pack (bharat_sahayak/lang/<code>.json, made with
checks/make_language_pack.py), and anything missing from the pack is translated live and remembered.

A language is OFFERED (shown in the picker) only after it has passed checks/language_test.py through the whole flow.
Set LANGUAGES in .env (e.g. "en,hi,te,ta") to change the list without code changes."""
import os
import re

# code: (English name, own name, first and last letter of its script)
ALL = {
    "en": ("English", "English", None),
    "hi": ("Hindi", "हिंदी", ("\u0900", "\u097f")),
    "te": ("Telugu", "తెలుగు", ("\u0c00", "\u0c7f")),
    "ta": ("Tamil", "தமிழ்", ("\u0b80", "\u0bff")),
    "kn": ("Kannada", "ಕನ್ನಡ", ("\u0c80", "\u0cff")),
    "mr": ("Marathi", "मराठी", ("\u0900", "\u097f")),
    "bn": ("Bengali", "বাংলা", ("\u0980", "\u09ff")),
    "gu": ("Gujarati", "ગુજરાતી", ("\u0a80", "\u0aff")),
    "ml": ("Malayalam", "മലയാളം", ("\u0d00", "\u0d7f")),
    "pa": ("Punjabi", "ਪੰਜਾਬੀ", ("\u0a00", "\u0a7f")),
    "or": ("Odia", "ଓଡ଼ିଆ", ("\u0b00", "\u0b7f")),
}
BUILT_IN = ("en", "te", "hi")  # hand-written screen text in render.py
OFFERED = [c for c in re.split(r"[,; ]+", os.getenv("LANGUAGES", "en,hi,te").lower()) if c in ALL] or ["en"]
# Same script as Hindi: a message in Devanagari is taken as Hindi unless Marathi was chosen.
_DETECT_ORDER = [c for c in ALL if c not in ("en", "mr")]


def name(code: str) -> str:
    return ALL.get(code, ALL["en"])[0]


def offered() -> list[dict]:
    return [{"code": c, "name": ALL[c][0], "native": ALL[c][1]} for c in OFFERED]


def chosen(code: str | None) -> str | None:
    """A language code the page sent, if it is one people can choose."""
    code = (code or "").strip().lower()
    return code if code in OFFERED else None


def in_script(text: str, code: str) -> bool:
    """True if the text is mostly written in that language's script (English: no Indian script)."""
    letters = [c for c in text or "" if c.isalpha()]
    if not letters:
        return code == "en"
    rng = ALL.get(code, ALL["en"])[2]
    if rng is None:
        return detect(text) == "en"
    return sum(rng[0] <= c <= rng[1] for c in letters) / len(letters) > 0.3


def detect(text: str) -> str:
    """The language a message is written in, from its script; Devanagari is taken as Hindi."""
    letters = [c for c in text or "" if c.isalpha()]
    for code in _DETECT_ORDER:
        lo, hi = ALL[code][2]
        if letters and sum(lo <= c <= hi for c in letters) / len(letters) > 0.3:
            return code
    return "en"


def for_message(picked: str | None, text: str) -> str | None:
    """The language for this turn: the one picked on the page, so typing in English letters keeps it, unless the
    message is written in the script of another language people can choose (then that one, and the page follows)."""
    code = chosen(picked)
    if not code:
        return None
    seen = detect(text)
    if seen != "en" and seen in OFFERED and ALL[seen][2] != ALL[code][2]:
        return seen
    return code
