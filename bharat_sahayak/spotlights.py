"""Deterministic curated scheme spotlights & plain-language card detailing.
Every scheme fact, status, official URL, warning, deadline, and document list is read strictly from
schemes.json, about.json, benefits.py, apply_steps.json, and tools.build_checklist(). Never calls Gemini."""
from . import apply_kit, benefits, render, rules, tools

AGENCY_LABELS = {
    "central": ("Central Govt", "కేంద్ర ప్రభుత్వం", "केंद्र सरकार"),
    "telangana": ("Telangana Govt", "తెలంగాణ ప్రభుత్వం", "तेलंगाना सरकार"),
    "andhra_pradesh": ("Andhra Pradesh Govt", "ఆంధ్రప్రదేశ్ ప్రభుత్వం", "आंध्र प्रदेश सरकार"),
    "maharashtra": ("Maharashtra Govt", "మహారాష్ట్ర ప్రభుత్వం", "महाराष्ट्र सरकार"),
}

STATUS_LABELS = {
    "active": ("Active", "అందుబాటులో ఉంది", "सक्रिय"),
    "verify": ("Check first", "ముందుగా సరిచూడండి", "पहले जाँचें"),
    "paused": ("Paused", "తాత్కాలికంగా నిలిపివేయబడింది", "अस्थायी रूप से बंद"),
}

WATCH_OUT_TEXT = {
    "loan_repay": (
        "Loan to repay: this is credit you must pay back, not a free grant.",
        "తిరిగి చెల్లించాల్సిన రుణం: ఇది ఉచిత గ్రాంట్ కాదు, వాయిదాల్లో తిరిగి కట్టాలి.",
        "चुकाने वाला लोन: यह मुफ़्त अनुदान नहीं है, इसे वापस चुकाना होगा।",
    ),
    "guarantee_repay": (
        "Collateral-free guarantee: the bank still decides on the loan, and the loan must be repaid.",
        "తాకట్టు లేని హామీ: రుణంపై బ్యాంకు నిర్ణయం తీసుకుంటుంది, రుణాన్ని తిరిగి చెల్లించాలి.",
        "बिना गारंटी कवर: लोन पर फ़ैसला बैंक करता है और लोन वापस चुकाना होगा।",
    ),
    "mahalakshmi_honest": (
        "Running now: free TGSRTC bus travel and ₹500 LPG cylinder. Apply through your village or ward secretariat.",
        "ప్రస్తుతం అమలులో ఉన్నాయి: ఉచిత TGSRTC బస్సు ప్రయాణం, ₹500 LPG సిలిండర్. గ్రామ/వార్డు సచివాలయంలో అడగండి.",
        "अभी चालू हैं: मुफ़्त TGSRTC बस यात्रा और ₹500 LPG सिलेंडर। ग्राम/वार्ड सचिवालय में पूछें।",
    ),
    "draft_rules": (
        "Rules are a draft summary — confirm latest guidelines at the official site or office.",
        "నియమాలు సంక్షిప్త సారాంశం — అధికారిక సైట్ లేదా కార్యాలయంలో తాజా వివరాలు నిర్ధారించుకోండి.",
        "नियम संक्षिप्त सारांश हैं — आधिकारिक साइट या कार्यालय में ताज़ा शर्तें पक्की करें।",
    ),
}

DETAIL_UI = {
    "en": {
        "spotlights_heading": "Explore popular spotlights",
        "spotlights_sub": "Verified tracks from official government sources — tap any card to preview schemes or check your eligibility.",
        "check_track": "Check my eligibility for this track",
        "close": "Close",
        "schemes_count": "{n} schemes",
        "official_source": "Official source",
        "what_you_get": "What you get",
        "why_qualify": "Why you qualify",
        "why_not": "Why it needs checking or doesn't fit",
        "watch_out": "Important watch-out",
        "docs_needed": "Documents you'll need",
        "last_checked": "Checked",
        "opened_live": "Verified live",
    },
    "te": {
        "spotlights_heading": "ప్రముఖ పథకాల విభాగాలు",
        "spotlights_sub": "అధికారిక ప్రభుత్వ ఆధారాలతో సరిచూసినవి — వివరాల కోసం ఏదైనా కార్డుపై నొక్కండి.",
        "check_track": "ఈ విభాగంలో నా అర్హత చూడండి",
        "close": "మూసివేయండి",
        "schemes_count": "{n} పథకాలు",
        "official_source": "అధికారిక ఆధారం",
        "what_you_get": "మీకు ఏం లభిస్తుంది",
        "why_qualify": "మీకు అర్హత ఎందుకు ఉంది",
        "why_not": "సరిచూడాల్సినవి లేదా అర్హత లేని కారణం",
        "watch_out": "ముఖ్యమైన గమనిక",
        "docs_needed": "కావలసిన పత్రాలు",
        "last_checked": "సరిచూసింది",
        "opened_live": "ఇప్పుడే సరిచూశాం",
    },
    "hi": {
        "spotlights_heading": "लोकप्रिय योजना श्रेणियाँ देखें",
        "spotlights_sub": "आधिकारिक सरकारी स्रोतों से जाँची गई — योजनाएँ देखने या पात्रता जाँचने के लिए किसी भी कार्ड पर टैप करें।",
        "check_track": "इस श्रेणी में मेरी पात्रता जाँचें",
        "close": "बंद करें",
        "schemes_count": "{n} योजनाएँ",
        "official_source": "आधिकारिक स्रोत",
        "what_you_get": "आपको क्या मिलेगा",
        "why_qualify": "आप पात्र क्यों हैं",
        "why_not": "जाँच या अपात्रता का कारण",
        "watch_out": "ज़रूरी सावधानी",
        "docs_needed": "ज़रूरी दस्तावेज़",
        "last_checked": "जाँच की तारीख",
        "opened_live": "अभी सत्यापित",
    },
}

# Curated tracks backed strictly by verified IDs in bharat_sahayak/schemes.json.
# Telugu & Hindi copy written with AI help and not yet checked by a native speaker.
SPOTLIGHT_TRACKS = [
    {
        "id": "women_telangana",
        "accent": "teal",
        "badge": {
            "en": "Exclusive · Telangana",
            "te": "ప్రత్యేకం · తెలంగాణ",
            "hi": "विशेष · तेलंगाना",
        },
        "title": {
            "en": "Women in Telangana",
            "te": "తెలంగాణ మహిళల పథకాలు",
            "hi": "तेलंगाना में महिलाओं की योजनाएँ",
        },
        "subtitle": {
            "en": "Mahalakshmi bus & ₹500 LPG, interest-free SHG loans, ₹5L housing, Kalyana Lakshmi & MUDRA",
            "te": "మహాలక్ష్మి ఉచిత బస్సు, ₹500 గ్యాస్, వడ్డీ లేని SHG రుణాలు, ఇందిరమ్మ ఇల్లు, కళ్యాణ లక్ష్మి, MUDRA",
            "hi": "महालक्ष्मी मुफ़्त बस और ₹500 गैस, बिना ब्याज SHG लोन, इंदिरम्मा आवास, कल्याण लक्ष्मी व MUDRA",
        },
        "scheme_ids": ["TG_MAHALAKSHMI", "TG_VADDILENI", "TG_INDLU", "TG_KALYANALAKSHMI", "MUDRA"],
        "prompt": {
            "en": "I am a woman living in Telangana. Please help me check which Telangana and Central government schemes for women and families I qualify for.",
            "te": "నేను తెలంగాణలో నివసించే మహిళను. నాకు అర్హత ఉన్న తెలంగాణ మరియు కేంద్ర ప్రభుత్వ మహిళా, కుటుంబ పథకాలను సరిచూడండి.",
            "hi": "मैं तेलंगाना में रहने वाली महिला हूँ। कृपया बताएँ कि महिलाओं और परिवार के लिए किन तेलंगाना व केंद्र योजनाओं में मैं पात्र हूँ।",
        },
    },
    {
        "id": "students_mh",
        "accent": "indigo",
        "badge": {
            "en": "Maharashtra & Central",
            "te": "మహారాష్ట్ర & కేంద్రం",
            "hi": "महाराष्ट्र व केंद्र",
        },
        "title": {
            "en": "Students & Scholarships",
            "te": "విద్యార్థులు & స్కాలర్‌షిప్‌లు",
            "hi": "छात्र और छात्रवृत्तियाँ",
        },
        "subtitle": {
            "en": "MahaDBT 2.0 tuition waivers, EBC freeship, PM Vidyalaxmi loans & CSSS (31 Dec 2026 deadline)",
            "te": "MahaDBT 2.0 ఫీజు రీయింబర్స్‌మెంట్, EBC, PM Vidyalaxmi విద్యా రుణం & CSSS (31 డిసెంబర్ 2026)",
            "hi": "MahaDBT 2.0 फ़ीस माफ़ी, EBC, PM Vidyalaxmi शिक्षा लोन और CSSS (आख़िरी तारीख 31 दिसंबर 2026)",
        },
        "scheme_ids": ["MH_MAHADBT", "MH_RCSM_EBC", "PM_VIDYALAXMI", "CSSS"],
        "prompt": {
            "en": "I'm a first-year engineering (UG) student in Pune, Maharashtra, admitted through CAP. Male, general category, family income 6 lakh a year. My Class 12 percentile was 88 and my college is on the PM Vidyalaxmi list. What scholarships or loans can I get?",
            "te": "నేను మహారాష్ట్రలో డిగ్రీ చదువుతున్న విద్యార్థిని. నాకు అర్హత ఉన్న స్కాలర్‌షిప్‌లు మరియు విద్యా రుణాల గురించి చెప్పండి.",
            "hi": "मैं महाराष्ट्र में कॉलेज का छात्र हूँ। कृपया मुझे मिलने वाली छात्रवृत्तियों और शिक्षा लोन की पात्रता जाँचें।",
        },
    },
    {
        "id": "women_business",
        "accent": "saffron",
        "badge": {
            "en": "Food & Micro Business",
            "te": "ఆహార & చిన్న వ్యాపారం",
            "hi": "खाद्य व लघु उद्योग",
        },
        "title": {
            "en": "Women Entrepreneurs & Food Business",
            "te": "మహిళా పారిశ్రామికవేత్తలు & ఆహార వ్యాపారం",
            "hi": "महिला उद्यमी और खाद्य व्यवसाय",
        },
        "subtitle": {
            "en": "Apply now via MUDRA & CGTMSE collateral-free cover, with honest live status on PMEGP & PMFME",
            "te": "MUDRA, CGTMSE తో ఇప్పుడే దరఖాస్తు — PMEGP తాత్కాలిక నిలిపివేత, PMFME గడువు వివరాలతో",
            "hi": "MUDRA व CGTMSE से अभी आवेदन करें — PMEGP और PMFME की सटीक ताज़ा स्थिति के साथ",
        },
        "scheme_ids": ["MUDRA", "CGTMSE", "PMEGP", "PMFME"],
        "prompt": {
            "en": "I live in a village in Nirmal district, Telangana. I am a woman, general category. I want to start a new pickle-making business. Total project cost 4 lakh, I have 1 lakh rupees.",
            "te": "నేను తెలంగాణలోని నిర్మల్ జిల్లాలో ఒక గ్రామంలో ఉంటాను. నేను మహిళను, జనరల్ కేటగిరీ. పచ్చళ్ళ తయారీ కొత్త వ్యాపారం ప్రారంభించాలనుకుంటున్నాను. మొత్తం ప్రాజెక్ట్ ఖర్చు 4 లక్షలు, నా దగ్గర ఒక లక్ష రూపాయలు ఉన్నాయి.",
            "hi": "मैं एक महिला हूँ और नया अचार/खाद्य व्यवसाय शुरू करना चाहती हूँ। कृपया मेरे लिए लागू व्यवसाय ऋण और सब्सिडी योजनाओं की जाँच करें।",
        },
    },
    {
        "id": "farmers_rural",
        "accent": "emerald",
        "badge": {
            "en": "Agriculture & Rural",
            "te": "వ్యవసాయం & గ్రామీణం",
            "hi": "कृषि व ग्रामीण कल्याण",
        },
        "title": {
            "en": "Farmers & Rural Welfare",
            "te": "రైతులు & గ్రామీణ సంక్షేమం",
            "hi": "किसान और ग्रामीण कल्याण",
        },
        "subtitle": {
            "en": "PM-KISAN ₹6,000/yr, Telangana Rythu Bharosa ₹12,000/acre, Kisan Credit Card & crop insurance",
            "te": "PM-KISAN ఏటా ₹6,000, రైతు భరోసా ఎకరానికి ₹12,000, కిసాన్ క్రెడిట్ కార్డు & పంట బీమా",
            "hi": "PM-KISAN ₹6,000/वर्ष, रायथु भरोसा ₹12,000/एकड़, किसान क्रेडिट कार्ड और फ़सल बीमा",
        },
        "scheme_ids": ["PMKISAN", "TG_RYTHUBHAROSA", "KCC", "PMFBY"],
        "prompt": {
            "en": "I am a farmer owning cultivable land. Please check which farming and rural welfare schemes I qualify for.",
            "te": "నేను సొంత సాగు భూమి ఉన్న రైతును. నాకు అర్హత ఉన్న వ్యవసాయ మరియు గ్రామీణ సంక్షేమ పథకాలను సరిచూడండి.",
            "hi": "मैं महाराष्ट्र के नाशिक ज़िले में किसान हूँ। मेरी उम्र 42 साल है, मैं पुरुष हूँ, OBC वर्ग से। मेरे पास 1.5 हेक्टेयर अपनी खेती की ज़मीन है। मैं आयकर नहीं भरता और घर में कोई सरकारी नौकरी या पेंशन वाला नहीं है। मुझे कौन सी सरकारी योजनाएँ मिल सकती हैं?",
        },
    },
]


def _lang(lang: str | None) -> str:
    return lang if lang in ("en", "te", "hi") else "en"


def _pick(triple: tuple[str, str, str], lang: str) -> str:
    return triple[{"en": 0, "te": 1, "hi": 2}[_lang(lang)]]


def detail_ui(lang: str = "en") -> dict[str, str]:
    return dict(DETAIL_UI[_lang(lang)])


def agency_text(scheme_id: str, lang: str = "en") -> str:
    s = rules.SCHEMES.get(scheme_id) or {}
    states = s.get("states") or ["ALL"]
    if "ALL" in states:
        return _pick(AGENCY_LABELS["central"], lang)
    first = rules.norm(states[0])
    if first in AGENCY_LABELS:
        return _pick(AGENCY_LABELS[first], lang)
    return states[0]


def _watch_outs(scheme_id: str, card_label: str, lang: str) -> list[str]:
    """Deterministic plain-language watch-outs (never hallucinated)."""
    code = _lang(lang)
    s = rules.SCHEMES.get(scheme_id) or {}
    entry = apply_kit.SCHEME_STEPS.get(scheme_id) or {}
    notes: list[str] = []

    if entry.get("applications_paused") and entry.get("warning"):
        notes.append(apply_kit._tr_step(entry["warning"], code))
    elif entry.get("warning"):
        notes.append(apply_kit._tr_step(entry["warning"], code))

    if scheme_id == "TG_MAHALAKSHMI":
        notes.append(_pick(WATCH_OUT_TEXT["mahalakshmi_honest"], code))

    if entry.get("last_date"):
        dt = apply_kit.format_date(entry["last_date"], code)
        notes.append(apply_kit.labels(code)["apply_by"].format(date=dt))

    btype = s.get("benefit_type")
    if btype == "loan":
        notes.append(_pick(WATCH_OUT_TEXT["loan_repay"], code))
    elif btype == "guarantee":
        notes.append(_pick(WATCH_OUT_TEXT["guarantee_repay"], code))

    if card_label != "Not eligible" and not s.get("rules_reviewed", False) and not notes:
        notes.append(_pick(WATCH_OUT_TEXT["draft_rules"], code))

    # Deduplicate while preserving order
    return list(dict.fromkeys(n for n in notes if n))


def build_spotlights(lang: str = "en") -> dict:
    """Returns curated spotlights strictly backed by bharat_sahayak/schemes.json."""
    code = _lang(lang)
    tracks = []
    for t in SPOTLIGHT_TRACKS:
        items = []
        for sid in t["scheme_ids"]:
            s = rules.SCHEMES.get(sid)
            if not s:
                continue
            entry = apply_kit.SCHEME_STEPS.get(sid) or {}
            paused = bool(entry.get("applications_paused"))
            raw_status = s.get("status", "active")
            status_key = "paused" if paused else ("active" if raw_status == "active" else "verify")
            b = benefits.benefit(sid, {}, code) or {}
            benefit_line = b.get("line") or b.get("headline") or render.tr(s.get("benefit_summary", ""), code)
            watch = _watch_outs(sid, "Verify" if status_key != "active" else "Verified", code)
            if status_key == "verify" and s.get("status_note") and not watch:
                watch.append(render.tr(s["status_note"], code))
            last_date_iso = entry.get("last_date")
            deadline_text = (
                apply_kit.labels(code)["apply_by"].format(date=apply_kit.format_date(last_date_iso, code))
                if last_date_iso else None
            )
            items.append({
                "id": sid,
                "name": s["name"],
                "agency": agency_text(sid, code),
                "status": status_key,
                "status_text": _pick(STATUS_LABELS[status_key], code),
                "benefit_type_text": b.get("kind_text") or render.benefit_name(s.get("benefit_type", ""), code),
                "benefit_line": benefit_line,
                "about": benefits.about(sid, code) or render.tr(s.get("benefit_summary", ""), code),
                "watch_out": watch[0] if watch else None,
                "deadline_text": deadline_text,
                "last_date": last_date_iso,
                "source_url": s.get("source_url"),
                "apply_url": s.get("apply_url") if not paused else None,
                "last_checked": s.get("last_checked"),
            })
        tracks.append({
            "id": t["id"],
            "accent": t["accent"],
            "badge": t["badge"][code],
            "title": t["title"][code],
            "subtitle": t["subtitle"][code],
            "prompt": t["prompt"][code],
            "schemes": items,
        })
    return {"language": code, "ui": detail_ui(code), "spotlights": tracks}


def enrich_cards(cards: list[dict], state: dict, lang: str = "en") -> list[dict]:
    """Adds deterministic plain-language detailing fields onto localized report cards."""
    code = _lang(lang)
    profile = state.get("profile") or {}
    docs_have = state.get("documents_have") or []
    ui = detail_ui(code)
    for c in cards:
        sid = c["id"]
        entry = apply_kit.SCHEME_STEPS.get(sid) or {}
        c["agency_text"] = agency_text(sid, code)
        c["watch_out"] = _watch_outs(sid, c.get("label", ""), code)
        last_date_iso = entry.get("last_date")
        c["deadline_text"] = (
            apply_kit.labels(code)["apply_by"].format(date=apply_kit.format_date(last_date_iso, code))
            if last_date_iso else None
        )
        c["detail_ui"] = ui
        if c.get("label") != "Not eligible" and sid in rules.SCHEMES:
            items = tools.build_checklist([sid], profile, docs_have)["checklist"]
            c["card_docs"] = [
                {
                    "document": render.doc_name(i["document"], code),
                    "have": i["status"] == "Have",
                    "status_text": render.t("have" if i["status"] == "Have" else "missing", code),
                }
                for i in items
            ]
        else:
            c["card_docs"] = []
    return cards
