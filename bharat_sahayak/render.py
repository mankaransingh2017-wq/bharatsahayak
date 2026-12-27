"""Builds the final scheme report in code, in Telugu, Hindi or English, from the tool results in session state.
Gemini writes the short explanation and next steps around it; the list itself is never left to the model,
so no scheme, label, link or document can be dropped, mixed up or mistranslated."""
import logging
import re

from . import report, rules

log = logging.getLogger(__name__)

T = {
    "apply_now": {"en": "You can apply now", "te": "మీరు ఇప్పుడే దరఖాస్తు చేయవచ్చు", "hi": "आप अभी आवेदन कर सकते हैं"},
    "check_first": {"en": "Check first", "te": "ముందుగా సరిచూడండి", "hi": "पहले जाँच लें"},
    "need_details": {"en": "Need a few more details", "te": "మరికొన్ని వివరాలు కావాలి", "hi": "कुछ और जानकारी चाहिए"},
    "not_for_you": {"en": "Not for you", "te": "మీకు వర్తించవు", "hi": "आपके लिए नहीं"},
    "documents": {"en": "Documents", "te": "పత్రాలు", "hi": "दस्तावेज़"},
    "have": {"en": "Have", "te": "ఉంది", "hi": "है"},
    "missing": {"en": "Missing", "te": "లేదు", "hi": "नहीं है"},
    "apply": {"en": "Apply", "te": "దరఖాస్తు", "hi": "आवेदन"},
    "source": {"en": "Source", "te": "ఆధారం", "hi": "स्रोत"},
    "opened": {"en": "opened just now", "te": "ఇప్పుడే తెరిచి చూశాం", "hi": "अभी खोलकर देखा"},
    "about": {"en": "about", "te": "సుమారు", "hi": "लगभग"},
    "instead": {"en": "Instead, you can apply for", "te": "దీనికి బదులుగా మీరు దరఖాస్తు చేయవచ్చు:",
                "hi": "इसके बजाय आप आवेदन कर सकते हैं:"},
    "apply_down": {"en": "The online application page is not opening right now. Try again later, or ask for help at",
                   "te": "ఆన్‌లైన్ దరఖాస్తు పేజీ ఇప్పుడు తెరుచుకోవడం లేదు. కొంతసేపటి తర్వాత ప్రయత్నించండి, లేదా ఇక్కడ సహాయం అడగండి",
                   "hi": "ऑनलाइन आवेदन पेज अभी नहीं खुल रहा है। बाद में कोशिश करें, या यहाँ मदद लें"},
    "office": {"en": "your nearest bank branch or the district office for this scheme",
               "te": "మీ దగ్గరి బ్యాంక్ శాఖ లేదా ఈ పథకానికి సంబంధించిన జిల్లా కార్యాలయం",
               "hi": "आपकी नज़दीकी बैंक शाखा या इस योजना का ज़िला कार्यालय"},
    "intro_found": {"en": "Here is what I found for you.", "te": "మీ కోసం నేను కనుగొన్నవి ఇవి.",
                    "hi": "आपके लिए मुझे यह मिला।"},
    "disclaimer": {"en": "This is guidance, not an approval. Please confirm at the official website or office.",
                   "te": "ఇది మార్గదర్శనం మాత్రమే, ఆమోదం కాదు. దయచేసి అధికారిక వెబ్‌సైట్ లేదా కార్యాలయంలో నిర్ధారించుకోండి.",
                   "hi": "यह सिर्फ़ मार्गदर्शन है, मंज़ूरी नहीं। कृपया आधिकारिक वेबसाइट या कार्यालय में पुष्टि करें।"},
}

BENEFIT = {
    "subsidy": ("Subsidy", "సబ్సిడీ", "सब्सिडी"), "loan": ("Loan", "రుణం", "ऋण"), "grant": ("Grant", "గ్రాంట్", "अनुदान"),
    "scholarship": ("Scholarship", "స్కాలర్‌షిప్", "छात्रवृत्ति"), "cash": ("Cash support", "నగదు సహాయం", "नकद सहायता"),
    "pension": ("Pension", "పింఛను", "पेंशन"), "insurance": ("Insurance", "బీమా", "बीमा"),
    "stipend": ("Stipend", "స్టైపెండ్", "वज़ीफ़ा"), "subsidy+loan": ("Subsidy + loan", "సబ్సిడీ + రుణం", "सब्सिडी + ऋण"),
    "loan+grant": ("Loan + grant", "రుణం + గ్రాంట్", "ऋण + अनुदान"), "guarantee": ("Loan guarantee", "రుణ హామీ", "ऋण गारंटी"),
    "in_kind": ("Support in kind", "వస్తు రూపంలో సహాయం", "वस्तु के रूप में सहायता"), "service": ("Service", "సేవ", "सेवा"),
    "savings": ("Savings scheme", "పొదుపు పథకం", "बचत योजना"), "support": ("Support", "సహాయం", "सहायता"),
    "fee_waiver": ("Fee waiver", "ఫీజు మినహాయింపు", "फ़ीस माफ़ी"),
    "interest_subsidy": ("Interest subsidy", "వడ్డీ రాయితీ", "ब्याज सब्सिडी"),
}

DOCS = {
    "Aadhaar card": ("ఆధార్ కార్డు", "आधार कार्ड"), "PAN card": ("పాన్ కార్డు", "पैन कार्ड"),
    "Bank passbook": ("బ్యాంక్ పాస్‌బుక్", "बैंक पासबुक"),
    "Project report / business plan": ("ప్రాజెక్ట్ రిపోర్ట్ / వ్యాపార ప్రణాళిక", "प्रोजेक्ट रिपोर्ट / व्यवसाय योजना"),
    "Machinery quotation": ("యంత్రాల కొటేషన్", "मशीनरी कोटेशन"),
    "Udyam registration": ("ఉద్యమ్ రిజిస్ట్రేషన్", "उद्यम पंजीकरण"),
    "FSSAI registration or application": ("FSSAI రిజిస్ట్రేషన్ లేదా దరఖాస్తు", "FSSAI पंजीकरण या आवेदन"),
    "Passport-size photo": ("పాస్‌పోర్ట్ సైజు ఫోటో", "पासपोर्ट साइज़ फ़ोटो"),
    "Caste certificate": ("కుల ధృవీకరణ పత్రం", "जाति प्रमाण पत्र"),
    "Family income certificate": ("కుటుంబ ఆదాయ ధృవీకరణ పత్రం", "पारिवारिक आय प्रमाण पत्र"),
    "Ration card": ("రేషన్ కార్డు", "राशन कार्ड"),
    "Bank statement (6 months)": ("బ్యాంక్ స్టేట్‌మెంట్ (6 నెలలు)", "बैंक स्टेटमेंट (6 महीने)"),
    "Business address proof": ("వ్యాపార చిరునామా రుజువు", "व्यवसाय के पते का प्रमाण"),
    "Education certificates": ("విద్యార్హత సర్టిఫికెట్లు", "शैक्षिक प्रमाण पत्र"),
    "Admission proof": ("ప్రవేశ రుజువు", "प्रवेश प्रमाण"),
    "Previous year marksheet": ("గత సంవత్సరం మార్కుల జాబితా", "पिछले साल की मार्कशीट"),
    "Class 12 marksheet": ("12వ తరగతి మార్కుల జాబితా", "कक्षा 12 की मार्कशीट"),
    "Maharashtra domicile certificate": ("మహారాష్ట్ర నివాస ధృవీకరణ పత్రం", "महाराष्ट्र अधिवास प्रमाण पत्र"),
    "CAP allotment letter": ("CAP కేటాయింపు లేఖ", "CAP आवंटन पत्र"),
    "Fee structure from the institution": ("సంస్థ ఫీజు వివరాలు", "संस्थान की फ़ीस संरचना"),
    "Vending certificate / Letter of Recommendation": ("వెండింగ్ సర్టిఫికెట్ / సిఫార్సు లేఖ", "वेंडिंग प्रमाण पत्र / सिफ़ारिश पत्र"),
}
_LANG_INDEX = {"en": 0, "te": 1, "hi": 2}
_cache: dict[tuple[str, str], str] = {}


def _load_fixed_translations() -> None:
    """Fixed Telugu and Hindi text for scheme phrases (translations.json, not yet checked by a native speaker), so the sample stories
    need no live translation call. Anything not listed there is still translated live."""
    import json
    import pathlib
    path = pathlib.Path(__file__).with_name("translations.json")
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        for lang in ("te", "hi"):
            _cache.update({(lang, en): text for en, text in data.get(lang, {}).items()})


_load_fixed_translations()


LABELS = {"Verified": ("Verified", "ధృవీకరించబడింది", "सत्यापित"), "Verify": ("Check first", "ముందు సరిచూడండి", "पहले जाँचें"),
          "Needs info": ("Needs info", "వివరాలు కావాలి", "जानकारी चाहिए"),
          "Not eligible": ("Not eligible", "అర్హత లేదు", "पात्र नहीं")}
# Words the web page's cards use, so cards match the reply's language.
UI = {
    "en": {"how": "How I decided", "you": "you", "apply": "Apply", "opened": "opened just now",
           "last_checked": "Last checked", "draft": "Rules are a draft summary. Confirm on the official site.",
           "alt": "This one needs checking. A working option you also qualify for:",
           "alt_unreachable": "(its official page could not be reached just now, so please confirm it too)",
           "apply_down": "Apply page not opening right now. Try later or ask at", "about": "about",
           "source": "Official scheme page", "listen": "🔊 Listen", "full": "Show the full answer as text",
           "documents": "Documents you need", "print": "🖨 Print / save PDF", "share": "Share on WhatsApp"},
    "te": {"how": "నేను ఎలా నిర్ణయించాను", "you": "మీరు", "apply": "దరఖాస్తు", "opened": "ఇప్పుడే తెరిచి చూశాం",
           "last_checked": "చివరిగా సరిచూసింది", "draft": "నియమాలు సంక్షిప్త సారాంశం. అధికారిక సైట్‌లో నిర్ధారించుకోండి.",
           "alt": "దీన్ని సరిచూడాలి. మీకు అర్హత ఉన్న మరో పథకం:",
           "alt_unreachable": "(దీని అధికారిక పేజీ ఇప్పుడు తెరుచుకోలేదు, దీన్నీ నిర్ధారించుకోండి)",
           "apply_down": "దరఖాస్తు పేజీ ఇప్పుడు తెరుచుకోవడం లేదు. తర్వాత ప్రయత్నించండి లేదా ఇక్కడ అడగండి:",
           "about": "సుమారు", "source": "అధికారిక పథకం పేజీ",
           "listen": "🔊 వినండి", "full": "పూర్తి జవాబును టెక్స్ట్‌గా చూడండి",
           "documents": "మీకు కావలసిన పత్రాలు", "print": "🖨 ప్రింట్ / PDF", "share": "WhatsApp లో పంపండి"},
    "hi": {"how": "मैंने कैसे तय किया", "you": "आप", "apply": "आवेदन", "opened": "अभी खोलकर देखा",
           "last_checked": "आख़िरी जाँच", "draft": "नियम संक्षिप्त सारांश हैं। आधिकारिक साइट पर पुष्टि करें।",
           "alt": "इसकी जाँच ज़रूरी है। एक और योजना जिसके आप पात्र हैं:",
           "alt_unreachable": "(इसका आधिकारिक पेज अभी नहीं खुला, कृपया इसकी भी पुष्टि करें)",
           "apply_down": "आवेदन पेज अभी नहीं खुल रहा। बाद में कोशिश करें या यहाँ पूछें:", "about": "लगभग",
           "source": "आधिकारिक योजना पेज", "listen": "🔊 सुनें", "full": "पूरा जवाब टेक्स्ट में देखें",
           "documents": "ज़रूरी दस्तावेज़", "print": "🖨 प्रिंट / PDF", "share": "WhatsApp पर भेजें"},
}


def localize_cards(cards: list[dict], lang: str) -> list[dict]:
    """Copies of the cards with their status, benefit type, summary and reasons in the user's language."""
    i = _LANG_INDEX.get(lang, 0)
    out = []
    for c in cards:
        c = dict(c)
        c["label_text"] = LABELS[c["label"]][i]
        c["benefit_type_text"] = benefit_name(c["benefit_type"], lang)
        c["benefit_summary"] = tr(c["benefit_summary"], lang)
        c["why"] = [tr(w, lang) for w in c["why"]]
        c["apply_help"] = (rules.SCHEMES.get(c["id"], {}).get("apply_help") or {}).get(lang) or c.get("apply_help")
        c["checks"] = [{**k, "rule": tr(k["rule"], lang), "value": value_text(k.get("value"), lang, k.get("field"))}
                       for k in c.get("checks", [])]
        c["source_label"] = (UI.get(lang, UI["en"])["source"] if c.get("source_label") in (None, "Official scheme page")
                             else tr(c["source_label"], lang))
        out.append(c)
    return out


VALUES = {True: ("yes", "అవును", "हाँ"), False: ("no", "కాదు", "नहीं"),
          "female": ("woman", "మహిళ", "महिला"), "male": ("man", "పురుషుడు", "पुरुष"),
          "rural": ("village", "గ్రామం", "गाँव"), "urban": ("town or city", "పట్టణం", "शहर"),
          "general": ("general", "జనరల్", "सामान्य"), "food_processing": ("food processing", "ఆహార తయారీ", "खाद्य प्रसंस्करण"),
          "manufacturing": ("manufacturing", "తయారీ", "विनिर्माण"), "ug": ("UG", "UG", "UG"), "pg": ("PG", "PG", "PG")}


STATE_TEXT = {"telangana": ("Telangana", "తెలంగాణ", "तेलंगाना"), "andhra_pradesh": ("Andhra Pradesh", "ఆంధ్రప్రదేశ్", "आंध्र प्रदेश"),
              "maharashtra": ("Maharashtra", "మహారాష్ట్ర", "महाराष्ट्र")}


def value_text(v, lang: str, field: str | None = None):
    """A rule's value in plain words: true → yes, "female" → woman, "telangana" → తెలంగాణ, 25 (a share) → 25%,
    400000 → ₹4,00,000."""
    i = _LANG_INDEX.get(lang, 0)
    if isinstance(v, bool) or (isinstance(v, str) and v in VALUES):
        return VALUES[v][i]
    if field == "state" and isinstance(v, str):
        return STATE_TEXT.get(rules.norm(v), (v.replace("_", " ").title(),) * 3)[i]
    if isinstance(v, (int, float)) and field and (field.endswith("_pct") or "percent" in field):
        return f"{v:g}%"
    if isinstance(v, (int, float)) and field and field.endswith("_inr"):
        return _rupees(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 1000 and field is None:
        return _rupees(v)
    if isinstance(v, str):
        return v.replace("_", " ")
    return v


def documents(state: dict, lang: str) -> list[dict]:
    """The documents list for the page, in the user's language."""
    return [{"document": doc_name(d["document"], lang), "have": d["status"] == "Have",
             "status_text": t("have" if d["status"] == "Have" else "missing", lang)} for d in checklist(state)]


def t(key: str, lang: str) -> str:
    return T[key].get(lang, T[key]["en"])


def benefit_name(kind: str, lang: str) -> str:
    names = BENEFIT.get(kind)
    return names[_LANG_INDEX.get(lang, 0)] if names else kind


def doc_name(doc: str, lang: str) -> str:
    if lang == "en" or doc not in DOCS:
        return _cache.get((lang, doc), doc)
    return DOCS[doc][_LANG_INDEX[lang] - 1]


def checklist(state: dict) -> list[dict]:
    """The report's documents list, always worked out in code from the person's matches, facts and photos,
    whichever checklist tool the model called (or none)."""
    from . import tools
    return tools.build_checklist(tools.checklist_ids(state.get("matches")), state.get("profile") or {},
                                 state.get("documents_have") or [])["checklist"]


def verified(state: dict) -> bool:
    """True once the Verifier has checked every scheme the person is eligible for. Before that, the cards
    would only show unchecked guesses, so no report or cards are shown."""
    ids = [m["id"] for m in state.get("matches") or [] if m["status"] == "eligible"]
    return bool(state.get("matches")) and all(f"verify_date:{i}" in state for i in ids)


def phrases_to_translate(state: dict, lang: str) -> list[str]:
    """Free-text pieces from the data (reasons, summaries, unlisted documents) not yet translated to lang."""
    if lang == "en":
        return []
    out = []
    for c in report.build_cards(state):
        out += [c["benefit_summary"], *c["why"], *[k["rule"] for k in c.get("checks", [])]]
        if c.get("source_label") and c["source_label"] != "Official scheme page":
            out.append(c["source_label"])
    for item in checklist(state):
        if item["document"] not in DOCS:
            out.append(item["document"])
    return [p for p in dict.fromkeys(out) if p and (lang, p) not in _cache]


def remember(lang: str, sources: list[str], translations: list[str]) -> None:
    """Keeps translations of data phrases, so the same demo never pays for them twice."""
    if len(sources) == len(translations):
        _cache.update({(lang, a): b for a, b in zip(sources, translations) if isinstance(b, str) and b.strip()})


def summary_for(agent_name: str, state: dict) -> dict:
    """What the main agent needs to know from a helper's saved results, to write its short text."""
    if agent_name.startswith("intake"):
        missing = rules.missing_facts(state.get("profile") or {})
        if missing:
            return {"still_missing": missing}
        m = state.get("matches") or []
        return {"matched": {k: [x["name"] for x in m if x["status"] == k]
                            for k in ("eligible", "needs_info", "not_eligible")}}
    if agent_name.startswith("scheme_verifier"):
        cards = report.build_cards(state)
        pick = lambda label: [c for c in cards if c["label"] == label]
        return {
            "apply_now": [c["name"] for c in pick("Verified")],
            "check_first": [{"name": c["name"], "reason": c["why"],
                             "alternative": c["alternative"]["name"] if c["alternative"] else None}
                            for c in pick("Verify")],
            "need_details": [{"name": c["name"], "needs": c["why"]} for c in pick("Needs info")],
            "not_for_you": [c["name"] for c in pick("Not eligible")],
            "note": "The app shows this full list to the user. Do not repeat it.",
        }
    items = checklist(state)
    return {"missing_documents": [i["document"] for i in items if i["status"] != "Have"],
            "have": [i["document"] for i in items if i["status"] == "Have"]}


def tr(text: str, lang: str) -> str:
    return text if lang == "en" else _cache.get((lang, text), text)


def _rupees(n) -> str:
    s = str(int(n))
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(([head] if head else []) + groups + [tail]) if head or groups else "₹" + tail


_LIST_START = ("apply_now", "check_first", "need_details", "not_for_you", "documents", "disclaimer")


def without_copied_list(text: str) -> str:
    """Gemini sometimes copies an earlier scheme list from the chat into its reply. The list is always added in
    code, so Gemini's text is cut at the first list heading (in any of the three languages)."""
    names = "|".join(re.escape(T[k][lang]) for k in _LIST_START for lang in ("en", "te", "hi"))
    m = re.search(rf"^[ \t>#*_-]*(?:{names})", text, re.M)  # a heading at the start of a line, not a word mid-sentence
    return text if not m else re.sub(r"[\s*#_:-]+$", "", text[:m.start()]).rstrip()


def build(state: dict, lang: str = "en") -> str:
    cards = report.build_cards(state)
    groups = {"apply_now": "Verified", "check_first": "Verify", "need_details": "Needs info", "not_for_you": "Not eligible"}
    lines = []
    for key, label in groups.items():
        items = [c for c in cards if c["label"] == label]
        if not items:
            continue
        lines.append(f"**{t(key, lang)}**")
        for c in items:
            head = f"- **{c['name']}** · {benefit_name(c['benefit_type'], lang)}"
            if c["estimated_benefit_inr"] and label == "Verified":
                head += f" · {t('about', lang)} {_rupees(c['estimated_benefit_inr'])}"
            lines.append(head)
            if label in ("Verified", "Verify"):
                lines.append(f"  {tr(c['benefit_summary'], lang)}")
            for why in c["why"] if label != "Verified" else []:
                lines.append(f"  {tr(why, lang)}")
            if label == "Verify" and c["alternative"]:
                lines.append(f"  {t('instead', lang)} **{c['alternative']['name']}**")
            if label == "Verified":
                if c["apply_ok"] is False:
                    office = (rules.SCHEMES[c["id"]].get("apply_help") or {}).get(lang) or t("office", lang)
                    lines.append(f"  {t('apply_down', lang)}: {office}")
                elif c["apply_url"]:
                    lines.append(f"  {t('apply', lang)}: {c['apply_url']}")
            if label in ("Verified", "Verify") and c["source_url"]:
                opened = f" ({t('opened', lang)})" if c["source_check"] == "live_ok" else ""
                lines.append(f"  {t('source', lang)}: [{c['source_label']}]({c['source_url']}){opened}")
        lines.append("")
    docs = checklist(state)
    if docs:
        lines.append(f"**{t('documents', lang)}**")
        for item in docs:
            status = t("have", lang) if item["status"] == "Have" else t("missing", lang)
            lines.append(f"- {doc_name(item['document'], lang)}: {status}")
        lines.append("")
    lines.append(t("disclaimer", lang))
    return "\n".join(lines)
