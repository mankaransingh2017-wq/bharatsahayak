"""Makes a language pack: the app's fixed words and the scheme text in one more language, translated once with
Gemini Flash-Lite and saved to bharat_sahayak/lang/<code>.json, so people using that language need no live
translation call for them. The packs are machine translations; have a native speaker read them before relying on them.

Run from the project folder (uses about 1 request per 40 phrases, paced under the free per-minute limit):
    python checks/make_language_pack.py ta kn mr bn
Re-running only adds phrases that are not in the pack yet."""
import asyncio
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from bharat_sahayak import agent, languages, render, rules, tools  # noqa: E402

BATCH = 40


def sample_states() -> list[dict]:
    """Profiles that reach every scheme in the data, so their summaries, rules and reasons are all collected."""
    out = []
    for situation in ("business", "farmer", "student", "women_welfare"):
        for state in ("Telangana", "Andhra Pradesh", "Maharashtra", "Karnataka"):
            for gender, category in (("female", "sc"), ("male", "general"), ("female", "obc")):
                profile = {"situation": situation, "state": state, "gender": gender, "category": category}
                st = {"profile": profile, "matches": rules.match(profile)}

                class Ctx:
                    state = st
                for m in st["matches"]:
                    tools.check_end_date(m["id"], Ctx)
                out.append(st)
    return out


async def make(code: str):
    path = ROOT / "bharat_sahayak" / "lang" / f"{code}.json"
    pack = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    have = pack.get("phrases", {})
    wanted = list(render.fixed_phrases())
    for st in sample_states():
        wanted += render.phrases_to_translate(st, "en-all")  # every data phrase, in English
    wanted = [p for p in dict.fromkeys(wanted) if p not in have]
    print(f"{languages.name(code)}: {len(wanted)} phrases to translate")
    for i in range(0, len(wanted), BATCH):
        part = wanted[i:i + BATCH]
        out = await agent._translate_all(part, languages.name(code))
        if not out:
            print(f"  batch {i // BATCH + 1} failed; run again later to fill it in")
            continue
        bad = [a for a, b in zip(part, out) if not languages.in_script(b, code) and any(c.isalpha() for c in a)]
        have.update({a: b for a, b in zip(part, out) if a not in bad})
        print(f"  batch {i // BATCH + 1}: {len(part) - len(bad)} kept" + (f", {len(bad)} not in the script" if bad else ""))
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"_note": f"{languages.name(code)} text for BharatSahayak, machine-translated with "
                                    "Gemini Flash-Lite by checks/make_language_pack.py. Not yet checked by a native "
                                    "speaker.", "phrases": have}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  saved {len(have)} phrases to {path.relative_to(ROOT)}")


async def main(codes):
    for code in codes:
        if code not in languages.ALL or code == "en":
            print(f"Unknown language code {code}; choose from {', '.join(c for c in languages.ALL if c != 'en')}")
            continue
        await make(code)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["ta", "kn", "mr", "bn"]))
