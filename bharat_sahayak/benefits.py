"""What each scheme gives, worked out in code from the scheme data and the person's own facts, never by the model.

Every figure here is the amount stated by the scheme's official source (see schemes.json: source_url and
status_sources). Amounts are "about" when worked out for this person and "up to" when they are a ceiling; where the
source gives no figure, a short headline is shown instead of an amount. Loans, guarantees and insurance covers are
never presented as money saved, and are never added to a total.

Text comes ready in English, Telugu and Hindi; other languages get the English text translated (render.tr)."""
from . import rules

ACRES_PER_HECTARE = 2.471

# Words, in (English, Telugu, Hindi)
WORDS = {
    # kind labels
    "k_grant": ("Grant, not repaid", "గ్రాంట్, తిరిగి కట్టనక్కర్లేదు", "अनुदान, लौटाना नहीं"),
    "k_subsidy": ("Subsidy, not repaid", "సబ్సిడీ, తిరిగి కట్టనక్కర్లేదు", "सब्सिडी, लौटानी नहीं"),
    "k_yearly": ("Paid to you every year", "ప్రతి సంవత్సరం మీకు చెల్లిస్తారు", "हर साल आपको मिलेगा"),
    "k_scholarship": ("Scholarship every year", "ప్రతి సంవత్సరం స్కాలర్‌షిప్", "हर साल छात्रवृत्ति"),
    "k_monthly": ("Paid to you every month", "ప్రతి నెలా మీకు చెల్లిస్తారు", "हर महीने आपको मिलेगा"),
    "k_stipend": ("Monthly stipend", "నెలవారీ స్టైపెండ్", "मासिक वज़ीफ़ा"),
    "k_fees": ("Fees covered", "ఫీజు చెల్లిస్తారు", "फ़ीस भरी जाएगी"),
    "k_loan": ("Loan, to be repaid", "రుణం, తిరిగి కట్టాలి", "लोन, चुकाना होगा"),
    "k_interest": ("Help with loan interest", "రుణ వడ్డీలో సహాయం", "लोन के ब्याज में मदद"),
    "k_guarantee": ("Loan without collateral", "హామీ లేకుండా రుణం", "बिना गारंटी का लोन"),
    "k_cover": ("Insurance cover", "బీమా రక్షణ", "बीमा सुरक्षा"),
    "k_pension": ("Pension every month", "ప్రతి నెలా పింఛను", "हर महीने पेंशन"),
    "k_savings": ("Savings scheme", "పొదుపు పథకం", "बचत योजना"),
    "k_in_kind": ("Free item or service", "ఉచిత వస్తువు లేదా సేవ", "मुफ़्त सामान या सेवा"),
    "k_service": ("Free service", "ఉచిత సేవ", "मुफ़्त सेवा"),
    # leads and periods
    "about": ("about", "సుమారు", "लगभग"), "up to": ("up to", "గరిష్ఠంగా", "अधिकतम"),
    "a year": ("a year", "సంవత్సరానికి", "सालाना"), "a month": ("a month", "నెలకు", "हर महीने"),
    # headlines (shown when there is no figure)
    "h_per_acre": ("₹12,000 an acre every year", "ఎకరానికి ఏటా ₹12,000", "हर साल ₹12,000 प्रति एकड़"),
    "h_crop_cover": ("Crop insurance", "పంట బీమా", "फ़सल बीमा"),
    "h_crop_loan": ("Low-interest crop loan", "తక్కువ వడ్డీ పంట రుణం", "कम ब्याज वाला फ़सल लोन"),
    "h_solar": ("Solar pump subsidy", "సోలార్ పంపు సబ్సిడీ", "सोलर पंप सब्सिडी"),
    "h_soil": ("Free soil test", "ఉచిత మట్టి పరీక్ష", "मुफ़्त मिट्टी जाँच"),
    "h_scholarship": ("Scholarship", "స్కాలర్‌షిప్", "छात्रवृत्ति"),
    "h_edu_loan": ("Education loan without collateral", "హామీ లేని విద్యా రుణం", "बिना गारंटी का शिक्षा लोन"),
    "h_fees_allowance": ("Fees and allowance paid", "ఫీజు, భత్యం చెల్లిస్తారు", "फ़ीस और भत्ता मिलेगा"),
    "h_fees": ("Tuition and exam fees paid", "ట్యూషన్, పరీక్ష ఫీజు చెల్లిస్తారు", "ट्यूशन और परीक्षा फ़ीस भरी जाएगी"),
    "h_girl_savings": ("Tax-free savings for a girl", "అమ్మాయి కోసం పన్ను లేని పొదుపు", "बेटी के लिए टैक्स-फ़्री बचत"),
    "h_lpg": ("Free LPG connection", "ఉచిత LPG కనెక్షన్", "मुफ़्त LPG कनेक्शन"),
    "h_house_urban": ("Help to buy or build a house", "ఇల్లు కొనడానికి లేదా కట్టడానికి సహాయం", "घर ख़रीदने या बनाने में मदद"),
    "h_house_rural": ("Help to build a pucca house", "పక్కా ఇల్లు కట్టడానికి సహాయం", "पक्का घर बनाने में मदद"),
    "h_shg": ("Skills, credit and market support", "నైపుణ్యం, రుణం, మార్కెట్ సహాయం", "कौशल, लोन और बाज़ार में मदद"),
    "h_no_collateral": ("Loan without collateral", "హామీ లేకుండా రుణం", "बिना गारंटी का लोन"),
    "h_big_loan": ("Bank loan of ₹10 lakh to ₹1 crore", "₹10 లక్షల నుండి ₹1 కోటి వరకు బ్యాంకు రుణం", "₹10 लाख से ₹1 करोड़ तक का बैंक लोन"),
    "h_invest_subsidy": ("Investment subsidy", "పెట్టుబడి సబ్సిడీ", "निवेश सब्सिडी"),
    "h_state_incentives": ("State incentives", "రాష్ట్ర ప్రోత్సాహకాలు", "राज्य प्रोत्साहन"),
    "h_margin_subsidy": ("Margin-money subsidy", "మార్జిన్ మనీ సబ్సిడీ", "मार्जिन मनी सब्सिडी"),
    "h_free_bus": ("Free bus travel", "ఉచిత బస్సు ప్రయాణం", "मुफ़्त बस यात्रा"),
    "h_free_bus_lpg": ("Free bus travel; LPG at ₹500", "ఉచిత బస్సు ప్రయాణం; ₹500కే LPG", "मुफ़्त बस यात्रा; ₹500 में LPG"),
    "h_lpg_refills": ("3 free LPG refills a year", "సంవత్సరానికి 3 ఉచిత LPG సిలిండర్లు", "साल में 3 मुफ़्त LPG सिलेंडर"),
    "h_group_loan": ("Interest-free group loan", "వడ్డీ లేని సంఘ రుణం", "बिना ब्याज का समूह लोन"),
    "h_interest_back": ("Loan interest paid back", "రుణ వడ్డీ తిరిగి చెల్లిస్తారు", "लोन का ब्याज वापस मिलेगा"),
    # bases
    "b_pct_project": ("{pct}% of your {cost} project, land not counted", "మీ {cost} ప్రాజెక్టులో {pct}%, భూమి లెక్కలోకి రాదు",
                      "आपके {cost} प्रोजेक्ट का {pct}%, ज़मीन नहीं गिनी जाती"),
    "b_pmfme": ("35% of machinery and building work, at most ₹10 lakh", "యంత్రాలు, నిర్మాణ పనిలో 35%, గరిష్ఠంగా ₹10 లక్షలు",
                "मशीनरी और निर्माण कार्य का 35%, अधिकतम ₹10 लाख"),
    "h_guarantee": ("The government guarantees your loan", "మీ రుణానికి ప్రభుత్వం హామీ ఇస్తుంది", "आपके लोन की गारंटी सरकार देती है"),
    "h_cmykpy": ("₹6,000 to ₹10,000 a month, by your education", "మీ చదువును బట్టి నెలకు ₹6,000 నుండి ₹10,000",
                 "आपकी पढ़ाई के हिसाब से हर महीने ₹6,000 से ₹10,000"),
    "h_yasasvi": ("Scholarship for OBC, EBC and DNT students", "OBC, EBC, DNT విద్యార్థులకు స్కాలర్‌షిప్", "OBC, EBC और DNT छात्रों के लिए छात्रवृत्ति"),
    "b_pct_project_cap": ("{pct}% of your {cost} project, at most {cap}", "మీ {cost} ప్రాజెక్టులో {pct}%, గరిష్ఠంగా {cap}",
                          "आपके {cost} प्रोजेक्ट का {pct}%, अधिकतम {cap}"),
    "b_loan_needed": ("your {cost} project minus your own {own}", "మీ {cost} ప్రాజెక్టు నుండి మీ సొంత {own} తీసివేసి",
                      "आपके {cost} प्रोजेक्ट में से आपके अपने {own} घटाकर"),
    "b_svanidhi": ("first loan; then ₹25,000 and ₹50,000", "మొదటి రుణం; తర్వాత ₹25,000, ₹50,000", "पहला लोन; फिर ₹25,000 और ₹50,000"),
    "b_vishwakarma": ("toolkit grant; loans of ₹1 lakh then ₹2 lakh at 5%", "పనిముట్ల గ్రాంట్; 5% వడ్డీకి ₹1 లక్ష, తర్వాత ₹2 లక్షల రుణం",
                      "टूलकिट अनुदान; 5% ब्याज पर ₹1 लाख फिर ₹2 लाख का लोन"),
    "b_same_all": ("in three instalments", "మూడు విడతల్లో", "तीन किस्तों में"),
    "b_premium": ("you pay only 2% (kharif) or 1.5% (rabi) premium", "మీరు 2% (ఖరీఫ్) లేదా 1.5% (రబీ) ప్రీమియం మాత్రమే కడతారు",
                  "आप सिर्फ़ 2% (ख़रीफ़) या 1.5% (रबी) प्रीमियम देते हैं"),
    "b_kcc": ("lower interest if you repay on time", "సకాలంలో తీరిస్తే వడ్డీ ఇంకా తక్కువ", "समय पर चुकाने पर ब्याज और कम"),
    "b_pmkmy": ("from age 60; you pay a small monthly share till then", "60 ఏళ్ల నుండి; అప్పటి వరకు మీరు చిన్న నెలవారీ వాటా కడతారు",
                "60 साल की उम्र से; तब तक आप हर महीने छोटा हिस्सा देते हैं"),
    "b_csss": ("for the first 3 years of a degree; ₹20,000 after that", "డిగ్రీ మొదటి 3 సంవత్సరాలు; తర్వాత ₹20,000",
               "डिग्री के पहले 3 साल; उसके बाद ₹20,000"),
    "b_vidyalaxmi": ("3% of the interest paid for you, on loans up to ₹10 lakh, while you study",
                     "చదువుకునే కాలంలో ₹10 లక్షల వరకు రుణంపై 3% వడ్డీ ప్రభుత్వం కడుతుంది",
                     "पढ़ाई के दौरान ₹10 लाख तक के लोन पर 3% ब्याज सरकार देती है"),
    "b_nmms": ("₹1,000 a month, Class 9 to 12", "నెలకు ₹1,000, 9 నుండి 12వ తరగతి వరకు", "₹1,000 महीना, कक्षा 9 से 12 तक"),
    "b_pmis": ("for 12 months, plus ₹6,000 once", "12 నెలల పాటు, దానితో పాటు ఒకసారి ₹6,000", "12 महीने तक, साथ में एक बार ₹6,000"),
    "b_pmmvy": ("first child; ₹6,000 for a second child if a girl", "మొదటి బిడ్డకు; రెండో బిడ్డ అమ్మాయి అయితే ₹6,000",
                "पहले बच्चे के लिए; दूसरी संतान बेटी हो तो ₹6,000"),
    "b_jansuraksha": ("₹2 lakh life cover for ₹436 a year, and ₹2 lakh accident cover for ₹20 a year",
                      "సంవత్సరానికి ₹436కి ₹2 లక్షల జీవిత బీమా, ₹20కి ₹2 లక్షల ప్రమాద బీమా",
                      "₹436 सालाना में ₹2 लाख जीवन बीमा, और ₹20 सालाना में ₹2 लाख दुर्घटना बीमा"),
    "b_apy": ("from age 60: ₹1,000 to ₹5,000, by what you pay in", "60 ఏళ్ల నుండి: మీరు కట్టేదాన్ని బట్టి ₹1,000 నుండి ₹5,000",
              "60 साल की उम्र से: आपके अंशदान के हिसाब से ₹1,000 से ₹5,000"),
    "b_per_acre": ("₹12,000 an acre for your {acres} acres", "మీ {acres} ఎకరాలకు ఎకరానికి ₹12,000",
                   "आपकी {acres} एकड़ ज़मीन पर ₹12,000 प्रति एकड़"),
    "b_per_acre_unknown": ("₹12,000 for each acre you farm", "మీరు సాగు చేసే ప్రతి ఎకరానికి ₹12,000", "खेती की हर एकड़ पर ₹12,000"),
    "b_ryv": ("on a self-employment unit of up to ₹3 lakh", "₹3 లక్షల వరకు స్వయం ఉపాధి యూనిట్‌పై",
              "₹3 लाख तक की स्वरोज़गार इकाई पर"),
    "h_ryv": ("Subsidy on a self-employment unit; the share depends on the unit cost",
              "స్వయం ఉపాధి యూనిట్‌పై సబ్సిడీ; వాటా యూనిట్ ఖర్చును బట్టి ఉంటుంది",
              "स्वरोज़गार इकाई पर सब्सिडी; हिस्सा इकाई की लागत पर निर्भर"),
    "h_ntr": ("₹4,000 to ₹15,000 a month, by your situation", "మీ పరిస్థితిని బట్టి నెలకు ₹4,000 నుండి ₹15,000",
              "आपकी स्थिति के हिसाब से हर महीने ₹4,000 से ₹15,000"),
    "b_kalyana": ("once, paid to the bride's family", "ఒకసారి, వధువు కుటుంబానికి చెల్లిస్తారు", "एक बार, दुल्हन के परिवार को"),
    "h_atmiya": ("Yearly help for landless farm-labour families; rules not final yet",
                 "భూమిలేని వ్యవసాయ కూలీ కుటుంబాలకు ఏటా సాయం; నియమాలు ఇంకా ఖరారు కాలేదు",
                 "भूमिहीन खेतिहर मज़दूर परिवारों को सालाना मदद; नियम अभी तय नहीं"),
    "h_thalliki": ("₹15,000 per child a year; part may go to the school", "ప్రతి బిడ్డకు ఏటా ₹15,000; కొంత పాఠశాలకు వెళ్లవచ్చు",
                   "हर बच्चे के लिए सालाना ₹15,000; कुछ हिस्सा स्कूल को जा सकता है"),
    "b_indlu": ("to build a house on your own plot", "మీ సొంత స్థలంలో ఇల్లు కట్టడానికి", "अपने प्लॉट पर घर बनाने के लिए"),
    "b_annadata": ("includes the ₹6,000 from PM-KISAN", "PM-KISAN ₹6,000 కలిపి", "PM-KISAN के ₹6,000 मिलाकर"),
    "b_thalliki": ("for each school-going child, paid to the mother; ₹2,000 more goes to the school",
                   "బడికి వెళ్ళే ప్రతి బిడ్డకు, తల్లికి చెల్లిస్తారు; మరో ₹2,000 బడికి వెళ్తుంది",
                   "स्कूल जाने वाले हर बच्चे के लिए, माँ को; ₹2,000 और स्कूल को जाते हैं"),
    "b_namo": ("on top of PM-KISAN", "PM-KISAN కి అదనంగా", "PM-KISAN के अलावा"),
    "b_cmykpy": ("while you train on the job", "ఉద్యోగ శిక్షణ కాలంలో", "नौकरी पर प्रशिक्षण के दौरान"),
    "b_cmykpy_any": ("₹6,000 (12th), ₹8,000 (ITI/diploma) or ₹10,000 (graduate)", "₹6,000 (12వ), ₹8,000 (ITI/డిప్లొమా) లేదా ₹10,000 (డిగ్రీ)",
                     "₹6,000 (12वीं), ₹8,000 (ITI/डिप्लोमा) या ₹10,000 (स्नातक)"),
    "b_lekladki": ("in stages from birth to age 18", "పుట్టినప్పటి నుండి 18 ఏళ్ల వరకు విడతల్లో", "जन्म से 18 साल तक किस्तों में"),
    "b_monthly_dbt": ("paid into your bank account", "మీ బ్యాంకు ఖాతాలో జమ", "आपके बैंक खाते में"),
    # totals
    "t_once": ("Money you don't repay, once: {amount}", "ఒకసారి, తిరిగి కట్టనక్కర్లేని డబ్బు: {amount}",
               "एक बार, न लौटाने वाली रकम: {amount}"),
    "t_year": ("Every year: {amount}", "ప్రతి సంవత్సరం: {amount}", "हर साल: {amount}"),
    "t_note": ("Only schemes you can apply for now. Loans, insurance and free services are not counted.",
               "ఇప్పుడే దరఖాస్తు చేయగల పథకాలు మాత్రమే. రుణాలు, బీమా, ఉచిత సేవలు లెక్కలో లేవు.",
               "सिर्फ़ वे योजनाएँ जिनके लिए आप अभी आवेदन कर सकते हैं। लोन, बीमा और मुफ़्त सेवाएँ नहीं जोड़ी गईं।"),
    "t_note_one": ("Some of these can't be taken together; only the larger one is counted.",
                   "వీటిలో కొన్ని కలిపి రావు; పెద్దది మాత్రమే లెక్కించాం.",
                   "इनमें से कुछ साथ नहीं मिलतीं; सिर्फ़ बड़ी वाली गिनी गई है।"),
    "main": ("The biggest help: {name}, {line}.", "ముఖ్యమైన లాభం: {name}, {line}.", "सबसे बड़ा फ़ायदा: {name}, {line}।"),
}
_I = {"en": 0, "te": 1, "hi": 2}

# kind code for the page, kind label key, how the amount is worked out, period, basis, headline, exclusive group
# amount: an int (fixed), or a function of the person's derived facts returning (amount, basis key, basis params)
# group: schemes in one group can't be taken together (a total counts only the largest)


# Project-cost ceilings: above them the scheme doesn't apply as stated, so no amount is shown
COST_LIMITS = {"PMEGP": {"manufacturing": 5000000, "food_processing": 5000000, "service": 2000000,
                         "trading": 2000000, None: 2000000}}


def _subsidy(scheme_id):
    def f(p):
        sub = rules.SCHEMES[scheme_id].get("subsidy")
        if not sub or not p.get(sub["base"]) or p[sub["base"]] <= 0:
            return None
        limits = COST_LIMITS.get(scheme_id)
        if limits and p[sub["base"]] > limits.get(p.get("sector"), limits[None]):
            return None
        # every fact the rate depends on must be known: a man with no category given could be 25% or 35%
        needed = {c["field"] for rate in sub["rates"] for c in rate.get("when", [])}
        if "is_special_category" in needed and p.get("gender") != "female" and not p.get("category"):
            return None
        if any(f_ not in p for f_ in needed - {"is_special_category"}):
            return None
        for rate in sub["rates"]:
            if rules._conds_hold(rate.get("when", []), p):
                amount = int(p[sub["base"]] * rate["pct"] / 100)
                params = {"pct": rate["pct"], "cost": p[sub["base"]]}
                if sub.get("cap_inr") and amount > sub["cap_inr"]:
                    return sub["cap_inr"], "b_pct_project_cap", {**params, "cap": sub["cap_inr"]}
                return amount, "b_pct_project", params
        return None
    return f


def _pmfme(p):
    """35% of machinery and building work, at most ₹10 lakh: land, rent and sheds don't count, so it is "up to"."""
    cost = p.get("project_cost_inr")
    if not cost or cost <= 0 or p.get("sector") not in (None, "food_processing"):
        return None
    return min(int(cost * 0.35), 1000000), "b_pmfme", {"lead": "up to"}


def _loan_needed(cap):
    def f(p):
        need = p.get("loan_needed_inr")
        if need is None or need <= 0 or need > cap or not p.get("project_cost_inr") \
                or p.get("own_contribution_inr") is None:
            return None
        return need, "b_loan_needed", {"cost": p["project_cost_inr"], "own": p["own_contribution_inr"]}
    return f


def _per_acre(p):
    if p.get("land_hectares") is None:
        return None
    acres = round(float(p["land_hectares"]) * ACRES_PER_HECTARE, 1)
    return int(round(acres * 12000, -2)), "b_per_acre", {"acres": f"{acres:g}"}


def _cmykpy(p):
    edu = str(p.get("education_min") or "").lower()
    pay = 10000 if edu in ("graduate", "ug", "pg", "degree") else 8000 if edu in ("iti", "diploma") else \
        6000 if edu in ("12th", "12") else None
    return (pay, "b_cmykpy", {}) if pay else None


TABLE = {
    "PMEGP": ("grant", "k_subsidy", _subsidy("PMEGP"), "", None, "h_margin_subsidy", ("new_unit", "govt_loan_5y")),
    "PMFME": ("grant", "k_subsidy", _pmfme, "", "b_pmfme", "h_invest_subsidy", ("new_unit",)),
    "MH_CMEGP": ("grant", "k_subsidy", None, "", None, "h_margin_subsidy", ("new_unit",)),
    "TG_RYV": ("grant", "k_subsidy", None, "", "b_ryv", "h_ryv", ("new_unit",)),
    "TG_TPRIDE": ("grant", "k_subsidy", None, "", None, "h_invest_subsidy", ("new_unit",)),
    "AP_MSME": ("grant", "k_subsidy", None, "", None, "h_state_incentives", ("new_unit",)),
    "MUDRA": ("loan", "k_loan", _loan_needed(1000000), "", None, "h_no_collateral", None),
    "STANDUP": ("loan", "k_loan", None, "", None, "h_big_loan", None),
    "SVANIDHI": ("loan", "k_loan", 15000, "", "b_svanidhi", None, None),
    "VISHWAKARMA": ("grant", "k_grant", ("up to", 15000), "", "b_vishwakarma", None, ("govt_loan_5y",)),
    "CGTMSE": ("loan", "k_guarantee", None, "", None, "h_guarantee", None),
    "PMKISAN": ("yearly", "k_yearly", 6000, "a year", "b_same_all", None, ("farm_income",)),
    "AP_ANNADATA": ("yearly", "k_yearly", 20000, "a year", "b_annadata", None, ("farm_income",)),
    "MH_NAMOSHETKARI": ("yearly", "k_yearly", 6000, "a year", "b_namo", None, None),
    "TG_RYTHUBHAROSA": ("yearly", "k_yearly", _per_acre, "a year", "b_per_acre_unknown", "h_per_acre", None),
    "TG_ATMIYA": ("yearly", "k_yearly", None, "", None, "h_atmiya", None),
    "PMFBY": ("cover", "k_cover", None, "", "b_premium", "h_crop_cover", None),
    "KCC": ("loan", "k_loan", None, "", "b_kcc", "h_crop_loan", None),
    "PMKUSUM": ("grant", "k_subsidy", None, "", None, "h_solar", None),
    "PMKMY": ("pension", "k_pension", 3000, "a month", "b_pmkmy", None, None),
    "SHC": ("service", "k_service", None, "", None, "h_soil", None),
    "CSSS": ("yearly", "k_scholarship", 12000, "a year", "b_csss", None, None),
    "YASASVI": ("yearly", "k_scholarship", None, "", None, "h_yasasvi", None),
    "PM_VIDYALAXMI": ("loan", "k_interest", None, "", "b_vidyalaxmi", "h_edu_loan", None),
    "PMS_SC": ("fees", "k_fees", None, "", None, "h_fees_allowance", None),
    "NMMS": ("yearly", "k_scholarship", 12000, "a year", "b_nmms", None, None),
    "PMIS": ("monthly", "k_stipend", 9000, "a month", "b_pmis", None, None),
    "PMMVY": ("grant", "k_grant", 5000, "", "b_pmmvy", None, None),
    "SSY": ("savings", "k_savings", None, "", None, "h_girl_savings", None),
    "PMUY": ("in_kind", "k_in_kind", None, "", None, "h_lpg", None),
    "PMAYU": ("grant", "k_grant", None, "", None, "h_house_urban", ("house",)),
    "PMAYG": ("grant", "k_grant", None, "", None, "h_house_rural", ("house",)),
    "TG_INDLU": ("grant", "k_grant", 500000, "", "b_indlu", None, ("house",)),
    "JANSURAKSHA": ("cover", "k_cover", 200000, "", "b_jansuraksha", None, None),
    "APY": ("pension", "k_pension", ("up to", 5000), "a month", "b_apy", None, None),
    "LAKHPATI": ("service", "k_service", None, "", None, "h_shg", None),
    "TG_EPASS": ("fees", "k_fees", None, "", None, "h_fees_allowance", None),
    "TG_KALYANALAKSHMI": ("grant", "k_grant", 100116, "", "b_kalyana", None, None),
    "TG_MAHALAKSHMI": ("in_kind", "k_in_kind", None, "", None, "h_free_bus_lpg", None),
    "TG_VADDILENI": ("loan", "k_loan", None, "", None, "h_group_loan", None),
    "AP_THALLIKI": ("yearly", "k_yearly", None, "", None, "h_thalliki", None),
    "AP_JNANABHUMI": ("fees", "k_fees", None, "", None, "h_fees_allowance", None),
    "AP_STREESHAKTI": ("in_kind", "k_in_kind", None, "", None, "h_free_bus", None),
    "AP_DEEPAM": ("in_kind", "k_in_kind", None, "", None, "h_lpg_refills", None),
    "AP_NTRBHAROSA": ("monthly", "k_pension", None, "", None, "h_ntr", None),
    "MH_LADKIBAHIN": ("monthly", "k_monthly", 1500, "a month", "b_monthly_dbt", None, None),
    "MH_MAHADBT": ("fees", "k_fees", None, "", None, "h_fees_allowance", None),
    "MH_GIRLSFEE": ("fees", "k_fees", None, "", None, "h_fees", None),
    "MH_CMYKPY": ("monthly", "k_stipend", _cmykpy, "a month", None, "h_cmykpy", None),
    "MH_ANNASAHEB": ("loan", "k_interest", None, "", None, "h_interest_back", None),
    "MH_LEKLADKI": ("grant", "k_grant", 101000, "", "b_lekladki", None, None),
    "MH_RCSM_EBC": ("fees", "k_fees", None, "", None, "h_fees", None),
}
# Money shown on the card but never added to a total: paid only while training (stipends), or spread over many
# years (Lek Ladki, till the girl is 18)
NOT_IN_TOTAL = {"PMIS", "MH_CMYKPY", "MH_LEKLADKI", "NMMS",
                # figures with no 2026 official page: shown with a "check the current amount" note, never added up
                "MH_NAMOSHETKARI", "MH_LADKIBAHIN", "TG_INDLU", "TG_KALYANALAKSHMI"}
_CHECK = ("Check the current amount at the office; we found no official 2026 figure.",
          "ప్రస్తుత మొత్తాన్ని కార్యాలయంలో తెలుసుకోండి; 2026 అధికారిక సంఖ్య మాకు దొరకలేదు.",
          "मौजूदा राशि दफ़्तर में पूछ लें; 2026 का आधिकारिक आंकड़ा हमें नहीं मिला।")
# Shown on the card: schemes that can't be combined with others
NOTES = {
    "VISHWAKARMA": ("Not with a PMEGP, PM SVANidhi or Mudra loan taken in the last 5 years.",
                    "గత 5 ఏళ్లలో PMEGP, PM SVANidhi లేదా Mudra రుణం తీసుకుంటే వర్తించదు.",
                    "पिछले 5 साल में PMEGP, PM SVANidhi या Mudra लोन लिया हो तो नहीं मिलेगा।"),
    "MUDRA": ("Taking a Mudra loan rules out PM Vishwakarma for 5 years.",
              "Mudra రుణం తీసుకుంటే 5 ఏళ్ల వరకు PM Vishwakarma రాదు.",
              "Mudra लोन लेने पर 5 साल तक PM Vishwakarma नहीं मिलेगा।"),
    "PMEGP": ("Taking PMEGP rules out PM Vishwakarma for 5 years.",
              "PMEGP తీసుకుంటే 5 ఏళ్ల వరకు PM Vishwakarma రాదు.",
              "PMEGP लेने पर 5 साल तक PM Vishwakarma नहीं मिलेगा।"),
    "MH_NAMOSHETKARI": _CHECK, "MH_LADKIBAHIN": _CHECK, "TG_INDLU": _CHECK, "TG_KALYANALAKSHMI": _CHECK,
    "MH_CMYKPY": ("For up to 11 months only, cut for days absent.", "గరిష్ఠంగా 11 నెలలు మాత్రమే; గైర్హాజరు రోజులకు తగ్గిస్తారు.",
                  "सिर्फ़ 11 महीने तक; ग़ैरहाज़िरी के दिनों का पैसा कटता है।"),
    "MH_LEKLADKI": ("Paid in five parts until the girl turns 18.", "అమ్మాయికి 18 ఏళ్లు వచ్చే వరకు ఐదు విడతల్లో.",
                    "लड़की के 18 साल की होने तक पाँच किस्तों में।"),
    "SVANIDHI": ("Taking a PM SVANidhi loan rules out PM Vishwakarma for 5 years.",
                 "PM SVANidhi రుణం తీసుకుంటే 5 ఏళ్ల వరకు PM Vishwakarma రాదు.",
                 "PM SVANidhi लोन लेने पर 5 साल तक PM Vishwakarma नहीं मिलेगा।"),
}


def _before_noun(amount: str, lang: str) -> str:
    """Telugu takes another form before a noun: "₹4 లక్షల ప్రాజెక్టు", not "₹4 లక్షలు ప్రాజెక్టు"."""
    return amount.replace("లక్షలు", "లక్షల") if lang == "te" else amount


def word(key: str, lang: str, **params) -> str:
    from . import render
    options = WORDS[key]
    text = options[_I[lang]] if lang in _I else render.tr(options[0], lang)
    return text.format(**params) if params else text


LAKH = {"en": "lakh", "te": "లక్షలు", "hi": "लाख"}


def rupees(n, short=False, lang="en") -> str:
    n = int(round(n))
    if short and n >= 100000 and n % 100000 == 0:
        word_ = "లక్ష" if lang == "te" and n == 100000 else LAKH.get(lang, "lakh")
        return f"₹{n // 100000} {word_}"
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        s = ",".join([head] + parts if head else parts) + "," + tail
    return "₹" + s


def figure(scheme_id: str, profile: dict):
    """(amount, lead, basis key, basis params) for this person, or None when the source gives no figure."""
    entry = TABLE.get(scheme_id)
    if not entry:
        return None
    spec, basis = entry[2], entry[4]
    p = rules.derive(profile or {})
    if spec is None:
        return None
    if isinstance(spec, int):
        return spec, "", basis, {}
    if isinstance(spec, tuple):
        return spec[1], spec[0], basis, {}
    worked = spec(p)
    if not worked:
        return None
    amount, key, params = worked
    if not amount or amount <= 0:
        return None
    lead = params.pop("lead", "about")
    return amount, lead, key, params


def _line(lead: str, amount: str, per: str, lang: str) -> str:
    """The whole phrase, with the words in the right order for the language."""
    lead_w = word(lead, lang) if lead else ""
    per_w = word(per, lang) if per else ""
    if lang == "te":   # సంవత్సరానికి సుమారు ₹6,000
        return " ".join(x for x in (per_w, lead_w, amount) if x)
    if lang == "hi":   # लगभग ₹6,000 सालाना
        return " ".join(x for x in (lead_w, amount, per_w) if x)
    return " ".join(x for x in (lead_w, amount, per_w) if x)


def benefit(scheme_id: str, profile: dict, lang: str = "en") -> dict | None:
    """The card's benefit block, ready in the language."""
    entry = TABLE.get(scheme_id)
    if not entry:
        return None
    kind, kind_key, _, per, basis_key, headline_key, _ = entry
    got = figure(scheme_id, profile)
    if got:
        amount, lead, basis_key, params = got
        params = {k: _before_noun(rupees(v, short=True, lang=lang), lang) if k in ("cost", "own", "cap") else v
                  for k, v in params.items()}
        amount_text = rupees(amount)
        basis = word(basis_key, lang, **params) if basis_key else ""
        return {"kind": kind, "kind_text": word(kind_key, lang), "lead": word(lead, lang) if lead else "",
                "amount": amount_text, "amount_inr": amount, "per": word(per, lang) if per else "",
                "headline": "", "basis": basis, "line": _line(lead, amount_text, per, lang), "note": _note(scheme_id, lang, profile)}
    headline = word(headline_key, lang) if headline_key else word(kind_key, lang)
    basis = word(basis_key, lang) if basis_key and "{" not in WORDS[basis_key][0] else ""
    if scheme_id == "PM_VIDYALAXMI":  # the 3% interest help is only for family income up to ₹8 lakh
        income = (profile or {}).get("annual_family_income_inr")
        if income is None or income > 800000:
            basis = ""
    if headline == word(kind_key, lang):  # never the same words twice (label and large line)
        headline = ""
    return {"kind": kind, "kind_text": word(kind_key, lang), "lead": "", "amount": None, "amount_inr": None,
            "per": "", "headline": headline, "basis": basis, "line": headline, "note": _note(scheme_id, lang, profile)}


# The 5-year rule matters only to someone in one of PM Vishwakarma's 18 trades
_ONLY_FOR_TRADES = {"PMEGP", "MUDRA", "SVANIDHI"}
_TARUN_PLUS = ("Above ₹10 lakh only if you repaid a Tarun loan.", "₹10 లక్షల పైన తరుణ్ రుణం తీర్చిన వారికే.",
               "₹10 लाख से ऊपर सिर्फ़ तरुण लोन चुका देने वालों को।")


def _notes_for(scheme_id: str, profile: dict) -> list[tuple]:
    p = rules.derive(profile or {})
    out = []
    if scheme_id == "MUDRA" and (p.get("loan_needed_inr") or 0) > 1000000:
        out.append(_TARUN_PLUS)
    n = NOTES.get(scheme_id)
    if n and (scheme_id not in _ONLY_FOR_TRADES or p.get("trade_in_vishwakarma_trades") is True):
        out.append(n)
    return out


def _note(scheme_id: str, lang: str, profile: dict | None = None) -> str:
    from . import render
    return " ".join(n[_I[lang]] if lang in _I else render.tr(n[0], lang) for n in _notes_for(scheme_id, profile))


def _keepable(cards: list[dict], profile: dict):
    """(amount per period, period, card) for Verified money the person keeps and that can honestly be added up."""
    out = []
    for c in cards:
        if c.get("label") != "Verified" or c["id"] not in TABLE or c["id"] in NOT_IN_TOTAL:
            continue
        kind = TABLE[c["id"]][0]
        got = figure(c["id"], profile)
        if kind not in ("grant", "yearly", "monthly") or not got or got[1] == "up to":
            continue
        out.append((got[0] * (12 if kind == "monthly" else 1), "once" if kind == "grant" else "year", c))
    return out


def total(cards: list[dict], profile: dict, lang: str = "en") -> dict | None:
    """Money the person keeps, from schemes they can apply for now, only where it is honest to add it up:
    one-time grants and subsidies, and yearly money (monthly payments × 12). When schemes can't be taken together
    (same new unit, or the 5-year rule between PMEGP and Vishwakarma), only the larger counts. Loans, insurance
    covers, pensions paid later, stipends and money spread over many years are left out."""
    once, year, used, merged = 0, 0, set(), False
    for amount, period, c in sorted(_keepable(cards, profile), key=lambda x: -x[0]):
        groups = {(g, period) for g in (TABLE[c["id"]][6] or ())}
        if groups & used:
            merged = True
            continue
        used |= groups
        once, year = (once + amount, year) if period == "once" else (once, year + amount)
    if not once and not year:
        return None
    parts = []
    if once:
        parts.append(word("t_once", lang, amount=word("about", lang) + " " + rupees(once)))
    if year:
        parts.append(word("t_year", lang, amount=word("about", lang) + " " + rupees(year)))
    # `line` holds the main figure (one-time money if any), `text` the other one, so each shows once
    note = word("t_note", lang) + (" " + word("t_note_one", lang) if merged else "")
    return {"line": parts[0], "text": parts[1] if len(parts) > 1 else "", "amount": rupees(once or year),
            "amount_inr": once or year, "once_inr": once, "yearly_inr": year, "note": note}


def main_sentence(cards: list[dict], profile: dict, lang: str) -> str:
    """One sentence on the biggest money the person keeps, for the written and spoken answer."""
    found = _keepable(cards, profile)
    if not found:
        return ""
    best = max(found, key=lambda x: x[0])[2]
    b = benefit(best["id"], profile, lang)
    return word("main", lang, name=best["name"], line=b["line"] + (f" ({b['basis']})" if b["basis"] else ""))


_ABOUT = None


def about(scheme_id: str, lang: str) -> str:
    """One or two plain sentences on what the scheme is (about.json), in the language."""
    global _ABOUT
    if _ABOUT is None:
        import json
        import pathlib
        _ABOUT = json.loads((pathlib.Path(__file__).with_name("about.json")).read_text(encoding="utf-8"))
    from . import render
    entry = _ABOUT.get(scheme_id) or {}
    if lang in entry:
        return entry[lang]
    return render.tr(entry.get("en", ""), lang) if entry.get("en") else ""


def english_phrases(cards: list[dict], profile: dict) -> list[str]:
    """The English text of the about lines and benefit blocks, for live translation into other languages."""
    out = [about(c["id"], "en") for c in cards]
    for c in cards:
        b = benefit(c["id"], profile, "en")
        if b:
            out += [b["kind_text"], b["headline"], b["basis"]] + [n[0] for n in _notes_for(c["id"], profile)]
    out += [w[0] for k, w in WORDS.items() if k in ("about", "up to", "a year", "a month", "t_note", "t_note_one")]
    return [p for p in out if p]
