"""Facts read from the user's own words when the model leaves them out."""
from bharat_sahayak import rules


FARMER_SAYS_HI = ("मैं महाराष्ट्र के नाशिक ज़िले में किसान हूँ। मेरी उम्र 42 साल है, मैं पुरुष हूँ, OBC वर्ग से। मेरे पास 1.5 "
                  "हेक्टेयर अपनी खेती की ज़मीन है। मैं आयकर नहीं भरता और घर में कोई सरकारी नौकरी या पेंशन वाला नहीं है। "
                  "मुझे कौन सी सरकारी योजनाएँ मिल सकती हैं?")


def test_farmer_facts_kept_when_the_model_drops_them():
    # the model saved only some facts; the rest come back from the user's own words
    keep, dropped = rules.check_against_words({"situation": "farmer", "state": "Maharashtra"}, {}, [FARMER_SAYS_HI])
    assert not dropped
    assert keep["is_govt_employee_or_pensioner"] is False and keep["is_income_tax_payer"] is False
    assert keep["is_farmer"] is True and keep["owns_cultivable_land"] is True
    assert keep["land_hectares"] == 1.5 and keep["age"] == 42
    statuses = {m["id"]: m["status"] for m in rules.match(keep | {"gender": "male", "category": "obc"})}
    assert statuses["PMKISAN"] == "eligible"


def test_yes_no_facts_in_three_languages():
    f = lambda t: rules.facts_from_words([t])
    en = f("I am a farmer, 35 years old. I own 3 acres. I don't pay income tax and nobody in my family has a government job.")
    assert en["is_income_tax_payer"] is False and en["is_govt_employee_or_pensioner"] is False
    assert en["land_hectares"] == 1.21 and en["age"] == 35 and en["is_farmer"] is True
    te = f("నేను రైతును. నాకు 2 ఎకరాల పొలం ఉంది. నేను ఆదాయపు పన్ను కట్టను.")
    assert te["is_income_tax_payer"] is False and te["owns_cultivable_land"] is True and te["is_farmer"] is True


def test_no_guessed_no():
    # a wrong "no" is worse than asking: unclear, mixed, questioned or someone else's facts are left out
    f = lambda t: rules.facts_from_words([t])
    unsure = f("I'm not sure whether my father gets a pension.")
    assert "is_govt_employee_or_pensioner" not in unsure
    assert "is_govt_employee_or_pensioner" not in f("I am not a government employee but my wife gets a pension.")
    assert "is_income_tax_payer" not in f("Do I need to pay income tax?")
    assert "is_income_tax_payer" not in f("My business is 5 years old and I pay income tax.")
    assert "age" not in f("My business is 5 years old.")
    assert "age" not in f("My father is 60 and I am a student.")
    assert "owns_cultivable_land" not in f("I farm 2 acres on lease.")
    assert "owns_cultivable_land" not in f("We have no land.")
    assert "is_farmer" not in f("मैं किसान नहीं हूँ।")
    assert "is_govt_employee_or_pensioner" not in f("मुझे पता नहीं कि घर में किसी को पेंशन मिलती है या नहीं।")


def test_sample_stories_need_no_live_translation():
    from bharat_sahayak import render, tools
    farmer = {"situation": "farmer", "state": "Maharashtra", "district": "Nashik", "gender": "male", "category": "obc",
              "is_farmer": True, "owns_cultivable_land": True, "land_hectares": 1.5, "age": 42,
              "is_income_tax_payer": False, "is_govt_employee_or_pensioner": False}
    state = {"profile": farmer, "matches": rules.match(farmer)}

    class Ctx:
        pass
    Ctx.state = state
    for m in state["matches"]:
        if m["status"] == "eligible":
            tools.check_end_date(m["id"], Ctx)
    assert render.phrases_to_translate(state, "hi") == []
    from bharat_sahayak import report
    cards = {c["id"]: c for c in render.localize_cards(report.build_cards(state), "hi")}
    assert "किसान" in cards["PMKISAN"]["benefit_summary"]


def test_own_job_says_nothing_about_the_family():
    f = lambda t: rules.facts_from_words([t])
    for own in ("I am not a government employee.", "मैं सरकारी कर्मचारी नहीं हूँ।"):
        facts = f(own)
        assert facts["is_govt_employee_or_pensioner"] is False
        assert "is_govt_employee_in_family" not in facts
    for family in ("Nobody in my family has a government job.", "घर में कोई सरकारी नौकरी या पेंशन वाला नहीं है।",
                   "మా కుటుంబంలో ఎవరూ ప్రభుత్వ ఉద్యోగి లేరు."):
        assert f(family)["is_govt_employee_in_family"] is False



WRONGLY_CHANGED_BEFORE = [  # (words, the right situation, already chosen by the model): must stay as they are
    ("I make pickles at my house and sell them. I need a loan to buy a machine.", "business"),
    ("I am a widow. I want to make and sell pickles, I need a loan.", "business"),
    ("I am a farmer. I want to set up a dairy unit and need a subsidy loan.", "business"),
    ("I left school after class 8 and want to open a beauty parlour.", "business"),
    ("मैं घर पर अचार बनाकर बेचती हूँ, गैस और मशीन के लिए लोन चाहिए।", "business"),
    ("నేను ఇంట్లో పచ్చళ్ళు చేసి అమ్ముతాను. పదో తరగతి వరకు చదువుకున్నాను. లోన్ కావాలి.", "business"),
    ("My parents work in a shop. I got 88 percentile in class 12, which fees help can I get?", "student"),
    # more everyday sentences
    ("I want to open a tiffin centre from my house.", "business"),
    ("मेरे पति की पेंशन आती है, मैं सिलाई की दुकान खोलना चाहती हूँ।", "business"),
    ("నాకు పెన్షన్ వస్తుంది, కానీ కిరాణా షాప్ పెట్టాలనుకుంటున్నాను.", "business"),
    ("I grow onions and want crop insurance.", "farmer"),
    ("मैं किसान हूँ, फसल बीमा चाहिए।", "farmer"),
    ("I am a student and need a hostel near my college.", "student"),
    ("I am a widow and need a pension.", "women_welfare"),
    ("I am a widow and I do stitching from my house. Which scheme can help me?", "business"),
    ("I run a tea stall and want insurance for it.", "business"),
    ("I cook food at my house for offices, about 50 tiffins a day.", "business"),
    ("I repair mobiles from my house and want to grow.", "business"),
    ("I drive an auto and need insurance for it.", "business"),
    ("I want to buy a gas connection for my hotel.", "business"),
    ("मैं ऑटो चलाता हूँ, उसके लिए बीमा चाहिए।", "business"),
    ("నేను ఆటో నడుపుతాను, దానికి బీమా కావాలి.", "business"),
    ("I need insurance for my shop.", "business"),
    ("I am a man and I need help to get a house.", "women_welfare"),
]


def _save(words, situation):
    from bharat_sahayak import tools

    class Ctx:
        state = {"user_said": [words]}
        actions = type("A", (), {"skip_summarization": False})()
    return tools.collect_profile({"situation": situation}, Ctx)["profile"]["situation"]


def test_a_correct_situation_is_never_changed():
    for words, right in WRONGLY_CHANGED_BEFORE:
        assert _save(words, right) == right, words


def test_only_plain_welfare_requests_are_moved_out_of_business():
    for words in ("I am a man and I need help to get a house.", "I want to know about pension and insurance schemes.",
                  "I need insurance for my family.", "I want a gas connection for my house.",
                  "मुझे घर बनाने के लिए मदद चाहिए", "నాకు ఇల్లు కావాలి", "నాకు పెన్షన్ కావాలి", "मुझे पेंशन चाहिए"):
        assert _save(words, "business") == "women_welfare", words
    for words in ("I need help with farming.", "I want a loan to build my house for my shop",
                  "I am a widow and I do stitching from my house. Which scheme can help me?",
                  "I run a tea stall and want insurance for it.", "I cook food at my house for offices.",
                  "I repair mobiles from my house and want to grow.", "I am a widow.", "I live in my own house.",
                  "I drive an auto and need insurance for it.", "I want to buy a gas connection for my hotel.",
                  "I make pickles at my house and sell them.", "I want to start a business."):
        assert _save(words, "business") == "business", words


TAILOR = {
    "en": "I want to start a tailoring shop. The shop will cost 3 lakh and I can put in 30 thousand.",
    "hi": "मैं सिलाई की दुकान शुरू करना चाहती हूँ। दुकान का खर्च 3 लाख होगा और मैं 30 हज़ार लगा सकती हूँ।",
    "te": "నేను టైలరింగ్ షాప్ పెట్టాలనుకుంటున్నాను. షాప్ ఖర్చు 3 లక్షలు, నేను 30 వేలు పెట్టగలను.",
}


def test_project_cost_is_not_saved_as_family_income():
    for lang, words in TAILOR.items():
        model_saved = {"project_cost_inr": 300000, "own_contribution_inr": 30000, "annual_family_income_inr": 300000}
        keep, dropped = rules.check_against_words(model_saved, {}, [words])
        assert "annual_family_income_inr" not in keep and dropped["annual_family_income_inr"] == 300000, lang
        # the same mix-up across two turns: cost saved earlier, income now
        keep, dropped = rules.check_against_words({"annual_family_income_inr": 300000}, {"project_cost_inr": 300000},
                                                  [words, "OBC"])
        assert "annual_family_income_inr" in dropped, lang


def test_a_real_income_is_kept():
    said = {"en": "Our family income is 3 lakh a year and the shop will cost 3 lakh.",
            "hi": "हमारी सालाना आमदनी 3 लाख है और दुकान का खर्च 3 लाख है।",
            "te": "మా కుటుంబ ఆదాయం సంవత్సరానికి 3 లక్షలు, షాప్ ఖర్చు 3 లక్షలు."}
    for lang, words in said.items():
        keep, _ = rules.check_against_words({"project_cost_inr": 300000, "annual_family_income_inr": 300000}, {},
                                            [words])
        assert keep["annual_family_income_inr"] == 300000, lang
    # answers to the app's income question that happen to equal the cost are kept: no loop
    cost_turn = TAILOR["en"]
    for answer in ("3 lakh", "300000", "We make about 3 lakh a year", "3 lakh per year for the whole family",
                   "घर में साल के 3 लाख आते हैं", "సంవత్సరానికి 3 లక్షలు వస్తాయి"):
        profile = {"project_cost_inr": 300000, "own_contribution_inr": 30000}
        keep, dropped = rules.check_against_words({"annual_family_income_inr": 300000}, profile, [cost_turn, answer])
        assert keep.get("annual_family_income_inr") == 300000 and not dropped, answer
        # even when the message with the cost is no longer in the remembered words
        keep, dropped = rules.check_against_words({"annual_family_income_inr": 300000}, profile, ["OBC", answer])
        assert keep.get("annual_family_income_inr") == 300000, answer
    # a short answer to the app's income question (a different amount) is kept
    keep, _ = rules.check_against_words({"annual_family_income_inr": 200000}, {"project_cost_inr": 300000}, ["2 lakh"])
    assert keep["annual_family_income_inr"] == 200000
    # "income tax" is not an income
    keep, dropped = rules.check_against_words({"annual_family_income_inr": 300000}, {"project_cost_inr": 300000},
                                              ["I don't pay income tax. The shop costs 3 lakh.", "मैं आयकर नहीं भरता"])
    assert "annual_family_income_inr" in dropped
