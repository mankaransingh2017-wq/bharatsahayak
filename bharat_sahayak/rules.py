"""Deterministic eligibility rules engine. The model never decides eligibility: this file does.
Each scheme in schemes.json lists rules as data, so adding a scheme needs no new code."""
import difflib
import json
import pathlib
import re

KB_PATH = pathlib.Path(__file__).parent / "schemes.json"
KB = json.loads(KB_PATH.read_text(encoding="utf-8"))
SCHEMES = {s["id"]: s for s in KB["schemes"]}


def _key(text: str) -> str:
    """Lower case, letters and digits only: 'PM-SVANidhi (street vendors)' -> 'pmsvanidhistreetvendors'."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _short_forms(s: dict) -> set[str]:
    """Every short form a model might use: the id, the name, listed aliases, text in brackets
    and all-capital words in the name (MUDRA, CGTMSE, PMJJBY)."""
    derived = set(re.findall(r"\(([^)]+)\)", s["name"]))
    derived |= {w for w in re.findall(r"[A-Za-z-]+", s["name"]) if len(w) >= 3 and w.replace("-", "").isupper()}
    return {_key(f) for f in derived if _key(f)}


def resolve_scheme_id(ref: str) -> str | None:
    """Maps what a model passed (an id, a name, an abbreviation or a close variant) to a scheme id.
    Returns None rather than guess between two schemes."""
    if not ref:
        return None
    if ref in SCHEMES:
        return ref
    k = _key(ref)
    exact = {sid for sid, forms in SHORT_FORMS.items() if k in forms}
    if len(exact) == 1:
        return exact.pop()
    # A short form inside brackets or as a word, e.g. "Pradhan Mantri Mudra Yojana (PMMY)"
    pieces = {_key(p) for p in re.findall(r"\(([^)]+)\)", str(ref)) + re.findall(r"[A-Za-z0-9-]+", str(ref))}
    hits = {sid for sid, forms in SHORT_FORMS.items() if pieces & forms}
    if len(hits) == 1:
        return hits.pop()
    names = {_key(s["name"]): sid for sid, s in SCHEMES.items()}
    starts = {sid for nk, sid in names.items()
              if len(k) >= 8 and (nk.startswith(k) or k.startswith(nk)) and min(len(k), len(nk)) >= 0.6 * max(len(k), len(nk))}
    if len(starts) == 1:
        return starts.pop()
    close = difflib.get_close_matches(k, list(names), n=2, cutoff=0.85)
    if len(close) == 1:
        return names[close[0]]
    return None


def norm(text: str) -> str:
    return text.strip().lower().replace(" ", "_")


SPECIAL_CATEGORIES = {"sc", "st", "obc", "minority", "ex_serviceman", "transgender", "disabled"}

# Facts derived in derive(); never asked from the user.
DERIVED = {"is_special_category", "is_woman_or_sc_st", "own_contribution_pct", "loan_needed_inr"}

# Facts each life situation needs before matching. collect_profile reports what is still missing.
REQUIRED = {
    "business": ["state", "district", "area", "gender", "category", "sector",
                 "project_cost_inr", "own_contribution_inr", "is_new_unit"],
    "farmer": ["state", "district", "gender", "category", "is_farmer", "owns_cultivable_land"],
    "student": ["state", "gender", "category", "annual_family_income_inr", "course_level", "course_type"],
    "women_welfare": ["state", "district", "gender", "age", "category", "annual_family_income_inr"],
}


def derive(profile: dict) -> dict:
    """Adds computed facts that rules can use."""
    p = dict(profile)
    if p.get("state"):
        p["state"] = canonical_state(p["state"])
    for k in ("state", "gender", "category", "area", "sector", "situation", "course_level", "course_type"):
        if isinstance(p.get(k), str):
            p[k] = norm(p[k])
    if p.get("gender") or p.get("category"):
        p["is_special_category"] = p.get("gender") == "female" or p.get("category") in SPECIAL_CATEGORIES
        p["is_woman_or_sc_st"] = p.get("gender") == "female" or p.get("category") in {"sc", "st"}
    cost, own = p.get("project_cost_inr"), p.get("own_contribution_inr")
    if cost and own is not None:
        p["own_contribution_pct"] = round(100 * own / cost, 1)
        p["loan_needed_inr"] = cost - own
    # A project this small is a micro enterprise under any MSME limit (micro: investment up to ₹2.5 crore since
    # April 2025, ₹1 crore before), so nobody is asked "micro or small?" for it
    if "enterprise_size" not in p and cost and 0 < cost <= 10000000:
        p["enterprise_size"] = "micro"
    return p


def canonical_document(doc: str) -> str:
    """One name per document, so the checklist doesn't list the same paper three ways."""
    d = doc.lower()
    if "project report" in d or "business plan" in d:
        return "Project report / business plan"
    if d.startswith("aadhaar"):
        return "Aadhaar card"
    if d.startswith("pan"):
        return "PAN card"
    if d.startswith("bank passbook") or d == "bank account details":
        return "Bank passbook"
    if d.startswith("passport"):
        return "Passport-size photo"
    if "admission" in d and "proof" in d or d == "admission letter":
        return "Admission proof"
    if "income certificate" in d and "/" not in d:
        return "Family income certificate"
    if d.startswith("previous") and "marksheet" in d:
        return "Previous year marksheet"
    if d.startswith("education certificate"):
        return "Education certificates"
    if d.startswith("caste certificate"):
        return "Caste certificate"
    return doc


CATEGORY_WORDS = {"sc", "st", "obc", "ebc", "ews", "dnt", "minority"}


# Words that mean the business makes food. English words must match whole (so "Jammu" is not "jam" and "attached"
# is not "atta"); Telugu and Hindi words must start a word (they take endings, e.g. పచ్చళ్ళు, but "సహకారం" is
# not "కారం"). Making food is food processing (PMFME), whatever sector word the model picked.
FOOD_EN = {"pickle", "pickles", "achar", "achaar", "papad", "papads", "food", "foods", "snack", "snacks", "namkeen",
           "sweet", "sweets", "mithai", "spice", "spices", "masala", "masalas", "bakery", "biscuit", "biscuits",
           "bread", "cake", "cakes", "millet", "millets", "chutney", "chutneys", "jam", "jams", "juice", "juices",
           "dairy", "paneer", "ghee", "flour", "atta", "noodle", "noodles", "sauce", "sauces", "honey", "jaggery",
           "chikki", "laddu", "laddus", "murukku", "tiffin", "tiffins", "catering"}
FOOD_EN_PHRASES = ("oil mill", "dal mill", "rice mill", "flour mill")
FOOD_INDIC = ("పచ్చడి", "పచ్చళ్ళ", "పచ్చళ్ల", "ఊరగాయ", "అప్పడాల", "అప్పడం", "స్వీట్", "మిఠాయి", "పిండి", "మసాలా",
              "కారం", "ఆహార", "బేకరీ", "అचार", "अचार", "पापड़", "मिठाई", "नमकीन", "मसाला", "खाद्य", "बेकरी", "आटा",
              "मसाले", "चटनी")


def _words(text: str) -> list[str]:
    return re.findall(r"[\w\u0900-\u0d7f]+", text.lower())  # letters and vowel signs of the Indian scripts


def mentions_food(text: str) -> bool:
    words = _words(text)
    if any(w in FOOD_EN for w in words) or any(p in text.lower() for p in FOOD_EN_PHRASES):
        return True
    return any(w.startswith(f) for w in words for f in FOOD_INDIC)


def infer_food_processing(profile: dict, user_said: list[str]) -> dict:
    """A business that makes food is food_processing. Checks the business activity and the user's own words,
    so a pickle business is never matched as general manufacturing."""
    p = dict(profile)
    if norm(str(p.get("situation", ""))) != "business" or norm(str(p.get("sector", "manufacturing"))) not in (
            "manufacturing", "food_processing", ""):
        return p
    if mentions_food(" ".join([str(p.get("business_activity", ""))] + list(user_said))):
        p["sector"] = "food_processing"
    return p


# ---------- Facts checked against the user's own words ----------

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "half": 0.5, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9,
    "दस": 10, "आधा": 0.5, "ఒక": 1, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "ఆరు": 6, "ఏడు": 7,
    "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10, "అర": 0.5,
    # Tamil, Kannada, Marathi, Bengali (digits in any script are read by numbers_said already)
    "ஒன்று": 1, "ஒரு": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8,
    "ஒன்பது": 9, "பத்து": 10, "அரை": 0.5,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10,
    "ಅರ್ಧ": 0.5,
    "दोन": 2, "पाच": 5, "सहा": 6, "नऊ": 9, "दहा": 10, "अर्धा": 0.5,
    "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10, "আধা": 0.5,
}
NUMERIC_FACTS = ("age", "annual_family_income_inr", "project_cost_inr", "own_contribution_inr", "class12_percentile",
                 "land_hectares", "child_age", "bride_age", "attendance_pct", "mgnrega_days")


def numbers_said(texts: list[str]) -> set[float]:
    text = " ".join(texts)
    found = {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    found |= {float(v) for w, v in NUMBER_WORDS.items() if w in _words(text)}
    return found


def grounded(value, said: set[float]) -> bool:
    """A number the user actually said, directly or in lakh, thousand or crore."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return True
    return any(abs(v - n * k) < 0.01 for n in said for k in (1, 1000, 100000, 10000000))


_FACT_PATTERNS = [  # (fact, value, pattern on the user's words): only used to fill facts the model left out
    ("admitted_via_cap", True, r"\bcap\b"),
    ("institution_in_vidyalaxmi_list", True, r"vidya ?la(?:x|k)?(?:sh)?mi[^.।]*(list|सूची|జాబితా)"),
    ("course_level", "ug", r"\b(ug|undergraduate|b\.?tech|b\.?e)\b"),
    ("course_level", "pg", r"\b(pg|postgraduate|m\.?tech)\b"),
    ("course_type", "engineering", r"engineering|इंजीनियरिंग|ఇంజనీరింగ్"),
    ("gender", "female", r"\b(woman|female|girl|lady)\b|महिला|औरत|लड़की|మహిళ|స్త్రీ|అమ్మాయి"),
    ("gender", "male", r"\b(male|man|boy)\b|पुरुष|लड़का|పురుష|అబ్బాయి"),
    ("category", "general", r"\bgeneral\b|जनरल|सामान्य वर्ग|జనరల్"),
    ("category", "obc", r"\bobc\b"), ("category", "sc", r"\bsc\b"), ("category", "st", r"\bst\b"),
    ("area", "rural", r"\bvillage\b|गांव|गाँव|గ్రామ"),
    ("state", "Telangana", r"telangana|तेलंगाना|తెలంగాణ"),
    ("state", "Maharashtra", r"maharashtra|महाराष्ट्र|మహారాష్ట్ర"),
    ("state", "Andhra Pradesh", r"andhra|आंध्र|ఆంధ్ర"),
]


# Yes/no facts read from the user's words clause by clause. A "no" is saved only when EVERY clause that mentions
# the topic is plainly negated and none of them is a question or says "not sure": a wrong "no" would show
# schemes the person can't get, while a missing fact only makes the app ask.
_NEG = (r"\b(?:no|not|never|nobody|none|don'?t|doesn'?t|didn'?t|isn'?t|aren'?t|haven'?t|hasn'?t)\b|n't\b"
        r"|नहीं|नही|न तो|కాదు|కాను|లేదు|లేరు|లేను|లేవు|చేయను|కట్టను|చెల్లించను")
_UNSURE = r"\b(?:sure|know|maybe|might|whether|if)\b|पता|शायद|मालूम|क्या|తెలియ|ఏమో|ఒకవేళ"
_CLAUSE_SPLIT = (r"(?<!\d)[.](?!\d)|[?!।,;:\n]+|\s(?:but|and|however|while|whereas|also)\s|\s(?:लेकिन|पर|मगर|परंतु|और|तथा)\s"
                 r"|\s(?:కానీ|మరియు)\s")
_TOPICS = {
    "income_tax": r"income[- ]?tax|\bitr\b|आयकर|इनकम टैक्स|ఆదాయపు పన్ను|ఇన్కమ్ ట్యాక్స్|ఆదాయ పన్ను",
    "govt_job": (r"\b(?:government|govt|sarkari|public sector)\s+(?:job|jobs|employee|employees|servant|servants|service|"
                 r"employment)|\bpension(?:er|ers)?\b|सरकारी (?:नौकरी|कर्मचारी|सेवा)|पेंशन|पेन्शन"
                 r"|ప్రభుత్వ (?:ఉద్యోగ\w*|ఉద్యోగి)|పెన్షన్|పింఛను|పింఛన్"),
    "land": (r"\b(?:land|farm|field|fields|hectares?|acres?)\b|ज़मीन|जमीन|खेत|हेक्टेयर|एकड़|भूमि"
             r"|భూమి|పొలం|ఎకరా\w*|హెక్టార్\w*"),
}
_HOUSEHOLD = (r"\b(?:family|families|household|home|house|nobody|no one|none of us|anyone|anybody)\b"
              r"|परिवार|घर|किसी|कोई|కుటుంబ|ఇంట్ల|ఇంటి|ఎవరూ|ఎవరికీ")
_TENANT = r"\b(?:lease|leased|tenant|rent|rented|sharecrop\w*)\b|पट्टे|बटाई|किराए|ठेके|కౌలు"
_HAVE_LAND = (r"\b(?:i|we|my family)\s+(?:own|have|has|hold)\b|\bmy own\b|\bour own\b|(?:मेरे|हमारे|मेरी|हमारी) (?:पास|अपनी|खुद)"
              r"|अपनी[^।]{0,20}(?:ज़मीन|जमीन)|నా(?:కు)? |మా(?:కు)? |సొంత")
_FAMILY = (r"\b(?:father|mother|dad|mom|son|daughter|brother|sister|wife|husband|child|grand\w+)\b"
           r"|पिता|पिताजी|माँ|माता|बेटा|बेटी|भाई|बहन|पत्नी|पति|बच्च|తండ్రి|తల్లి|కొడుకు|కూతురు|అన్న|తమ్ముడు|భార్య|భర్త|పిల్ల")
_FARMER_ME = (r"\b(?:i am|i'm|im|i work as)\s+(?:a|an)\s+(?:\w+\s+){0,2}farmer\b|\bi (?:farm|grow crops|do farming)\b"
              r"|किसान हूँ|किसान हूं|खेती करता हूँ|खेती करती हूँ|खेती करता हूं|खेती करती हूं"
              r"|రైతును|రైతుని|నేను (?:ఒక )?రైతు|వ్యవసాయం చేస్తాను|వ్యవసాయం చేస్తున్నాను")
_HECTARE = r"(\d+(?:\.\d+)?)\s*(?:hectares?|ha\b|हेक्टेयर|హెక్టార్\w*)"
_ACRE = r"(\d+(?:\.\d+)?)\s*(?:acres?\b|एकड़|ఎకరా\w*)"
_AGE = (r"(?:\bage\b|\baged\b|उम्र|आयु|వయస్సు|వయసు)\D{0,15}?(\d{1,3})\b"
        r"|\b(?:i am|i'm|im)\s+(\d{1,3})\b(?!\s*(?:lakh|%|rs|₹|acres?|hectares?))"
        r"|\b(\d{1,3})\s*(?:years? old|yrs? old|-year-old|साल का|साल की|वर्ष का|वर्ष की|ఏళ్ల వాడిని|ఏళ్ల దాన్ని|సంవత్సరాల వయస్సు)")


def _clauses(text: str) -> list[tuple[str, bool]]:
    """(clause, is_question) pairs; a clause is part of a sentence between "and", "but", commas and the like."""
    out = []
    for sentence in re.split(r"(?<=[?!।\n])|(?<=[^\d][.])|(?<=[.])(?=\D)", text):
        question = "?" in sentence
        out += [(c.strip(), question) for c in re.split(_CLAUSE_SPLIT, sentence) if c and c.strip()]
    return out


def _all_negated(clauses, topic: str) -> bool | None:
    """True if every clause about the topic is a plain denial, False if one plainly isn't, None if unclear."""
    hits = [(c, q) for c, q in clauses if re.search(_TOPICS[topic], c)]
    if not hits or any(q or re.search(_UNSURE, c) for c, q in hits):
        return None
    negated = [bool(re.search(_NEG, c)) for c, _ in hits]
    return True if all(negated) else (False if not any(negated) else None)


def _yes_no_facts(text: str) -> dict:
    out, clauses = {}, _clauses(text)
    if _all_negated(clauses, "income_tax") is True:
        out["is_income_tax_payer"] = False
    if _all_negated(clauses, "govt_job") is True:
        out["is_govt_employee_or_pensioner"] = False
        govt = [c for c, _ in clauses if re.search(_TOPICS["govt_job"], c)]
        if any(re.search(_HOUSEHOLD, c) for c in govt):  # "nobody at home", not just "I am not"
            out["is_govt_employee_in_family"] = False
    if re.search(_FARMER_ME, text):
        out["is_farmer"] = True
    land = [(c, q) for c, q in clauses if re.search(_TOPICS["land"], c)]
    if land and not re.search(_TENANT, text) and not any(q or re.search(_UNSURE, c) or re.search(_FAMILY, c)
                                                          for c, q in land):
        owned = [c for c, _ in land if re.search(_HAVE_LAND, c)]
        if owned and not any(re.search(_NEG, c) for c in owned):
            out["owns_cultivable_land"] = True
            hectares = [float(m) for c in owned for m in re.findall(_HECTARE, c)]
            acres = [float(m) for c in owned for m in re.findall(_ACRE, c)]
            if len(hectares) + len(acres) == 1:
                out["land_hectares"] = hectares[0] if hectares else round(acres[0] * 0.4047, 2)
    ages = []
    for c, q in clauses:
        if q or re.search(_FAMILY, c):
            continue
        for m in re.finditer(_AGE, c):
            ages.append(int(next(g for g in m.groups() if g)))
    ages = {a for a in ages if 10 <= a <= 100}
    if len(ages) == 1:
        out["age"] = ages.pop()
    return out


# Only ONE correction is made from the user's own words, and only when it is plain: a person asking about a house,
# a pension, insurance, LPG or similar welfare support, who says nothing about work (making, selling, opening a shop,
# a unit, a machine, a loan, a business), is in the welfare group, not "business". Everything else is left to the
# model, because a background word ("at my house", "I am a widow", "I left school") says nothing about the need.
# A plain request for the thing itself: get/need/want/buy/build + a house, or asking for a pension or insurance.
# "At my house" or "from my house" is not a request.
_WELFARE_REQUEST = (r"\b(?:get|need|want|buy|build|construct|apply for|looking for)\b[^.?!,]{0,20}?"
                    r"\b(?:a|an|my|our|own|pucca|new)?\s*(?:own\s+|pucca\s+|new\s+)?(?:house|home)\b(?!\s+(?:loan for|for my))"
                    r"|\bhousing scheme"
                    r"|\b(?:need|want|get|apply for|looking for|know about|tell me about|eligible for)\b[^.?!,]{0,25}?"
                    r"\b(?:pension|insurance|lpg connection|gas connection)\b"
                    r"|घर बनाने|घर बनवाने|घर चाहिए|मकान चाहिए|मकान बनाने|आवास योजना|पक्का घर"
                    r"|(?:पेंशन|बीमा|गैस कनेक्शन)\s*(?:चाहिए|के बारे में|कैसे मिल|मिल सकती|मिल सकता)"
                    r"|ఇల్లు కావాలి|ఇల్లు కట్ట|ఇంటి నిర్మాణ|గృహ పథక|సొంత ఇల్లు"
                    r"|(?:పెన్షన్|పింఛను|పింఛన్|బీమా|గ్యాస్ కనెక్షన్)\s*(?:కావాలి|గురించి|ఎలా పొంద)")
_WORK_WORDS = (r"\b(?:make|makes|making|made|sell|sells|selling|sold|open|opening|start|starting|set up|setting up|unit|"
               r"machine|machines|machinery|loan|loans|business|shop|shops|enterprise|factory|manufactur\w*|trade|"
               r"trading|parlou?r|dairy|self[- ]employ\w*|customers?|work|job|subsidy|farm\w*|crop\w*|student|"
               r"run|runs|running|stall|stitch\w*|tailor\w*|sew\w*|cook\w*|tiffins?|catering|repair\w*|vendor|"
               r"vending|grow my|orders?|drive|drives|driving|driver|auto|autorickshaw|rickshaw|taxi|cab|truck|tractor|"
               r"vehicle|hotel|restaurant|dhaba|canteen|mess|for it|"
               r"college|scholarship\w*|fees?|course|study\w*)\b"
               r"|बनाकर|बनाती|बनाता|बनाते|बेच|दुकान|धंधा|व्यवसाय|व्यापार|कारोबार|उद्योग|लोन|ऋण|कर्ज|क़र्ज़|मशीन|यूनिट|खोल|शुरू|काम|किसान|खेती"
               r"|छात्र|पढ़ाई|कॉलेज|फ़ीस|फीस|छात्रवृत्ति|होटल|ढाबा|ऑटो|रिक्शा|गाड़ी|ड्राइवर|चलाता|चलाती"
               r"|చేసి|చేస్తా|తయారు|అమ్మ|దుకాణ|షాప్|వ్యాపార|లోన్|రుణ|యంత్ర|మెషిన్|యూనిట్|ప్రారంభ|పెట్టాల|పని|రైతు|వ్యవసాయ"
               r"|విద్యార్థి|చదువు|కళాశాల|ఫీజు|స్కాలర్|హోటల్|ఆటో|డ్రైవర్|నడుపుతా|వాహన")
# "insurance for my shop", "a gas connection for my hotel": the thing is for work, not for the person or family
_FOR_WORK = r"\bfor (?:my|our|the) (?!family|house|home|self|wife|husband|mother|father|parents|children|kids|daughter|son)\w+"


def welfare_not_business(texts: list[str]) -> bool:
    """True only when the person plainly asks about welfare support (a house, pension, insurance, LPG) and says
    nothing about work, a business, farming or studies. Used to correct a "business" situation, nothing else."""
    text = " ".join(texts).lower()
    return (bool(re.search(_WELFARE_REQUEST, text)) and not re.search(_WORK_WORDS, text)
            and not re.search(_FOR_WORK, text))


def facts_from_words(texts: list[str]) -> dict:
    """A few facts read straight from the user's words, so a fact they stated is never lost."""
    text = " ".join(texts).lower()
    out = {}
    for fact, value, pattern in _FACT_PATTERNS:
        if fact not in out and re.search(pattern, text):
            out[fact] = value
    for fact, value in _yes_no_facts(text).items():
        out.setdefault(fact, value)
    return out


_INCOME_WORDS = (r"\bincomes?\b(?![- ]?tax)|\b(?:earn|earns|earning|earnings|salary|salaries|wage|wages|stipend)\b"
                 r"|आय(?![\u0900-\u097f])|आमदनी|कमाई|कमाता|कमाती|कमाते|वेतन|तनख़्वाह|तनख्वाह|इनकम(?! टैक्स)|सैलरी"
                 r"|उत्पन्न|पगार|ఆదాయం|ఆదాయము|సంపాద|జీతం|ఇన్కమ్|ఇన్‌కమ్|వేతన|வருமான|சம்பள|ಆದಾಯ|ಸಂಬಳ|আয়|বেতন|উপার্জন")
_OTHER_MONEY = ("project_cost_inr", "own_contribution_inr", "loan_needed_inr")


def _messages_with(value, texts: list[str]) -> list[int]:
    """Which of the user's messages state this amount (directly or in thousand, lakh or crore)."""
    return [n for n, t in enumerate(texts) if grounded(value, numbers_said([t]))]


def income_mixed_up(new_facts: dict, profile: dict, texts: list[str]) -> bool:
    """True when a family income looks copied from another amount, so it is not saved and the person is asked:
    - it equals the project cost, own share or loan, and the person's words never mention income; and
    - the person stated that amount in only ONE message: said again in another message, it is a real answer; and
    - that message is not their latest answer to a question about income (the latest message holding the amount
      while the matching cost was saved earlier). A direct answer is always kept, so the question can't loop."""
    income = new_facts.get("annual_family_income_inr")
    try:
        equal = [k for k in _OTHER_MONEY
                 if new_facts.get(k, profile.get(k)) is not None
                 and abs(float(new_facts.get(k, profile.get(k))) - float(income)) < 1]
    except (TypeError, ValueError):
        return False
    if not equal or re.search(_INCOME_WORDS, " ".join(texts).lower()):
        return False
    where = _messages_with(income, texts)
    if len(where) > 1:
        return False
    latest = bool(texts) and where == [len(texts) - 1]
    cost_saved_earlier = all(k not in new_facts for k in equal)
    return not (latest and cost_saved_earlier)


def check_against_words(new_facts: dict, profile: dict, texts: list[str]) -> tuple[dict, dict]:
    """Returns (facts to save, facts dropped). A number the user never said is dropped (so an invented age of 18
    can't rule anyone out), and facts the user plainly stated but the model left out are added."""
    if not texts:
        return dict(new_facts), {}
    said = numbers_said(texts)
    keep, dropped = {}, {}
    for k, v in new_facts.items():
        if k in NUMERIC_FACTS and not grounded(v, said):
            dropped[k] = v
        else:
            keep[k] = v
    if "annual_family_income_inr" in keep and income_mixed_up(keep, profile, texts):
        dropped["annual_family_income_inr"] = keep.pop("annual_family_income_inr")
    for k, v in facts_from_words(texts).items():
        if k not in keep and k not in profile:
            keep[k] = v
    return keep, dropped


def document_applies(doc: str, profile: dict) -> bool:
    """Leaves out documents whose "(if ...)" condition clearly does not fit the person,
    e.g. "Caste certificate (if SC/ST)" for a general-category applicant. Unknown conditions keep the document."""
    cond = re.search(r"\(if ([^)]+)\)", doc, re.I)
    if not cond:
        return True
    text = cond.group(1).lower()
    p = derive(profile)
    words = set(re.findall(r"[a-z]+", text))
    if "caste" in doc.lower() and not words & CATEGORY_WORDS and p.get("category"):
        # "Caste certificate (if applicable)": applies to reserved categories only
        return p["category"] != "general"
    if words & CATEGORY_WORDS and p.get("category"):
        return p["category"] in words
    above = re.search(r"above (?:rs\.?|₹)\s*([\d.]+)\s*lakh", text)
    if above and p.get("project_cost_inr") is not None:
        return p["project_cost_inr"] > float(above.group(1)) * 100000
    return True


def _check(value, op: str, target) -> bool:
    if op == "eq":
        return value == target
    if op == "ne":
        return value != target
    if op == "in":
        return value in target
    if op == "not_in":
        return value not in target
    if op == "lte":
        return value <= target
    if op == "gte":
        return value >= target
    if op == "lt":
        return value < target
    if op == "gt":
        return value > target
    if op == "between":
        return target[0] <= value <= target[1]
    raise ValueError(f"Unknown operator {op}")


SYMBOLS = {"eq": "=", "ne": "≠", "in": "is one of", "not_in": "is not one of", "lte": "≤", "gte": "≥",
           "lt": "<", "gt": ">", "between": "is between"}


def describe(rule: dict) -> str:
    """Plain description of a rule for the 'How I decided' panel."""
    if rule.get("label"):
        return rule["label"]
    v = rule["value"]
    if isinstance(v, list):
        v = " and ".join(map(str, v)) if rule["op"] == "between" else ", ".join(map(str, v))
    text = f"{rule['field'].replace('_', ' ')} {SYMBOLS[rule['op']]} {v}"
    if rule.get("when"):
        text += " (when " + "; ".join(f"{c['field'].replace('_', ' ')} {SYMBOLS[c['op']]} {c['value']}"
                                     for c in rule["when"]) + ")"
    return text


def _conds_hold(conds: list, p: dict) -> bool | None:
    """True / False, or None when a fact is missing."""
    for c in conds:
        if c["field"] not in p:
            return None
        if not _check(p[c["field"]], c["op"], c["value"]):
            return False
    return True


def evaluate(scheme: dict, profile: dict) -> dict:
    p = derive(profile)
    reasons, missing, failed, checks = [], [], False, []
    if "ALL" not in scheme["states"]:
        if "state" not in p:
            missing.append("state")
            checks.append({"rule": f"state is {', '.join(scheme['states'])}", "result": "unknown", "value": None})
        else:
            ok = p["state"] in [norm(s) for s in scheme["states"]]
            checks.append({"rule": f"state is {', '.join(scheme['states'])}", "result": "pass" if ok else "fail",
                           "value": p["state"], "field": "state"})
            if not ok:
                failed = True
                reasons.append(f"Only for residents of {', '.join(scheme['states'])}.")
    for rule in scheme.get("rules", []):
        when = _conds_hold(rule.get("when", []), p)
        if when is False:
            continue  # rule does not apply to this profile
        if when is None or rule["field"] not in p:
            missing += [c["field"] for c in rule.get("when", []) if c["field"] not in p]
            if rule["field"] not in p:
                missing.append(rule["field"])
            checks.append({"rule": describe(rule), "result": "unknown", "value": None})
            continue
        ok = _check(p[rule["field"]], rule["op"], rule["value"])
        checks.append({"rule": describe(rule), "result": "pass" if ok else "fail", "value": p[rule["field"]],
                       "field": rule["field"]})
        if not ok:
            failed = True
            reasons.append(rule["fail"])
    if failed:
        missing = []  # already ruled out; no need to ask more
    benefit_inr = None
    if not failed and not missing and scheme.get("subsidy"):
        # same figure, limits and wording ("about" / "up to") as the benefit card, so the two never disagree
        from . import benefits
        got = benefits.figure(scheme["id"], profile)
        if got:
            benefit_inr, lead = got[0], got[1]
            reasons.append(f"Subsidy: {lead} Rs {benefit_inr:,}.")
    if not failed and not missing and scheme["benefit_type"] == "loan" and "loan_needed_inr" in p:
        reasons.append(f"Loan needed: about Rs {p['loan_needed_inr']:,}.")
    status = "not_eligible" if failed else ("needs_info" if missing else "eligible")
    return {"id": scheme["id"], "name": scheme["name"], "status": status,
            "benefit_type": scheme["benefit_type"], "benefit_summary": scheme["benefit_summary"],
            "estimated_benefit_inr": benefit_inr, "reasons": reasons,
            "missing_facts": sorted(set(missing)), "apply_url": scheme["apply_url"],
            "checks": checks, "rules_reviewed": scheme.get("rules_reviewed", False)}


STATE_NAMES = {
    "telangana": "Telangana", "ts": "Telangana", "telangana state": "Telangana", "తెలంగాణ": "Telangana",
    "తెలంగాణా": "Telangana", "तेलंगाना": "Telangana",
    "andhra pradesh": "Andhra Pradesh", "andhra": "Andhra Pradesh", "ap": "Andhra Pradesh",
    "ఆంధ్రప్రదేశ్": "Andhra Pradesh", "ఆంధ్ర ప్రదేశ్": "Andhra Pradesh", "आंध्र प्रदेश": "Andhra Pradesh",
    "maharashtra": "Maharashtra", "mh": "Maharashtra", "మహారాష్ట్ర": "Maharashtra", "महाराष्ट्र": "Maharashtra",
    # Tamil, Kannada and Bengali spellings
    "தெலங்கானா": "Telangana", "தெலுங்கானா": "Telangana", "ஆந்திரப் பிரதேசம்": "Andhra Pradesh",
    "ஆந்திரா": "Andhra Pradesh", "மகாராஷ்டிரா": "Maharashtra", "ತೆಲಂಗಾಣ": "Telangana", "ಆಂಧ್ರ ಪ್ರದೇಶ": "Andhra Pradesh",
    "ಆಂಧ್ರಪ್ರದೇಶ": "Andhra Pradesh", "ಮಹಾರಾಷ್ಟ್ರ": "Maharashtra", "তেলেঙ্গানা": "Telangana",
    "অন্ধ্রপ্রদেশ": "Andhra Pradesh", "অন্ধ্র প্রদেশ": "Andhra Pradesh", "মহারাষ্ট্র": "Maharashtra",
}


def canonical_state(state):
    """"TS", "Telangana State" or "తెలంగాణ" all mean Telangana, so its state schemes are never skipped."""
    if not isinstance(state, str):
        return state
    key = re.sub(r"\s+", " ", state.strip().lower().replace("_", " ")).removesuffix(" state").strip()
    return STATE_NAMES.get(key, state.strip())


def _in_state(scheme: dict, state: str | None) -> bool:
    return state is None or "ALL" in scheme["states"] or state in [norm(s) for s in scheme["states"]]


def match(profile: dict) -> list[dict]:
    """Evaluates every scheme for the user's situation that runs in their state (or all India)."""
    p = derive(profile)
    return [evaluate(s, profile) for s in KB["schemes"]
            if p.get("situation") in s["situations"] and _in_state(s, p.get("state"))]


# Plain words for each fact, used when a scheme needs more details ("Need to know: your age").
FACT_LABELS = {
    "admitted_via_cap": "whether you were admitted through CAP", "age": "your age",
    "annual_family_income_inr": "your yearly family income", "area": "whether you live in a village or a town",
    "attendance_pct": "your attendance percentage", "bride_age": "the bride's age", "category": "your caste category",
    "child_age": "the child's age", "child_gender": "whether the child is a girl or a boy", "class": "which class",
    "class12_percentile": "your Class 12 marks", "course_level": "your course level (UG, PG or diploma)",
    "education_min": "your highest education", "enterprise_size": "the size of the business (micro, small)",
    "gender": "your gender", "had_govt_selfemployment_loan_5y":
        "whether you took a government self-employment loan in the last 5 years",
    "has_bank_account": "whether you have a bank account", "has_ration_card": "whether you have a ration card",
    "household_has_lpg": "whether your home already has an LPG connection", "institution_in_vidyalaxmi_list":
        "whether your college is on the Vidyalaxmi list", "is_farmer": "whether you are a farmer",
    "is_full_time_employed": "whether you have a full-time job",
    "is_govt_employee_in_family": "whether anyone in the family is a government employee",
    "is_govt_employee_or_pensioner": "whether you are a government employee or pensioner",
    "is_income_tax_payer": "whether you pay income tax", "is_new_unit": "whether it is a new business",
    "is_pmkisan_beneficiary": "whether you get PM-KISAN", "is_shg_member": "whether you are in a self-help group",
    "land_hectares": "how much land you have", "mgnrega_days": "your MGNREGA work days",
    "occupation": "your occupation", "owns_cultivable_land": "whether you own farm land",
    "owns_pucca_house": "whether you own a pucca house",
    "pension_category_in_ap_pension_categories": "which pension group you belong to",
    "project_cost_inr": "the total cost of the business", "ration_card_colour": "your ration card colour",
    "sector": "what kind of business it is", "trade_in_vishwakarma_trades": "your trade or craft",
    "own_contribution_inr": "how much money you can put in yourself", "state": "your state",
    "district": "your district", "situation": "what you need help with",
}


def fact_label(field: str) -> str:
    return FACT_LABELS.get(field, field.replace("_inr", "").replace("_", " "))


def all_rule_fields() -> list[str]:
    """Every fact some scheme's rules use, except derived ones. Used to tell the agent which keys exist."""
    fields = {r["field"] for s in KB["schemes"] for r in s.get("rules", [])}
    fields |= {c["field"] for s in KB["schemes"] for r in s.get("rules", []) for c in r.get("when", [])}
    return sorted(fields - DERIVED)


def missing_facts(profile: dict) -> list[str]:
    situation = derive(profile).get("situation")
    if situation not in REQUIRED:
        return ["situation"]
    return [f for f in REQUIRED[situation] if f not in profile]


def _build_short_forms() -> dict[str, set[str]]:
    own = {sid: {_key(f) for f in (sid, s["name"], *s.get("aliases", []))} for sid, s in SCHEMES.items()}
    derived = {sid: _short_forms(s) for sid, s in SCHEMES.items()}
    # A derived form shared by two schemes ("Telangana", "LPG") identifies neither, so it is dropped.
    counts: dict[str, int] = {}
    for sid in SCHEMES:
        for f in own[sid] | derived[sid]:
            counts[f] = counts.get(f, 0) + 1
    return {sid: own[sid] | {f for f in derived[sid] if counts[f] == 1} for sid in SCHEMES}


SHORT_FORMS = _build_short_forms()
