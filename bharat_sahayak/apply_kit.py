"""Deterministic 'Help me apply' kit and printable one-page office letter.
Reads strictly from apply_steps.json and saved session facts. Gemini is never called,
and no letter text or PII is ever stored."""
import datetime
import json
import os
import pathlib
import re
from zoneinfo import ZoneInfo

from . import render, rules, tools

STEPS_PATH = pathlib.Path(__file__).parent / "apply_steps.json"
STEPS_DATA = json.loads(STEPS_PATH.read_text(encoding="utf-8"))
CHECKED_ON = STEPS_DATA.get("checked_on", "2026-12-27")
GENERAL_STEPS: list[str] = list(STEPS_DATA.get("general_steps", []))
SCHEME_STEPS: dict[str, dict] = dict(STEPS_DATA.get("schemes", {}))

IST = ZoneInfo("Asia/Kolkata")
BLANK = "____________"

# Private facts: included in a letter ONLY when that scheme's own rules use them.
PRIVATE_FIELDS = {"category", "annual_family_income_inr", "age"}

# Derived rule fields expanded to the underlying user facts that drive them.
DERIVED_SOURCES = {
    "is_special_category": {"gender", "category"},
    "is_woman_or_sc_st": {"gender", "category"},
    "own_contribution_pct": {"project_cost_inr", "own_contribution_inr"},
    "loan_needed_inr": {"project_cost_inr", "own_contribution_inr"},
    "enterprise_size": {"project_cost_inr"},
}

MONTHS = {
    "en": ("", "January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"),
    "te": ("", "జనవరి", "ఫిబ్రవరి", "మార్చి", "ఏప్రిల్", "మే", "జూన్",
           "జులై", "ఆగస్టు", "సెప్టెంబర్", "అక్టోబర్", "నవంబర్", "డిసెంబర్"),
    "hi": ("", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून",
           "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
}

# Page headings and kit labels from docs/HELP_ME_APPLY.md §5.
# Telugu and Hindi were written with AI help and are not yet checked by a native speaker.
UI_LABELS = {
    "en": {
        "help_me_apply": "Help me apply",
        "what_to_do": "What to do",
        "where_to_go": "Where to go",
        "your_papers": "Your papers",
        "also_ask_about": "The office may also ask for",
        "what_happens_next": "What happens next",
        "make_letter": "Make my letter",
        "apply_by": "Apply by {date}",
        "confirmed_official": "Steps from official sources, checked {date}",
        "confirmed_partly": "Confirm these steps at the office",
        "confirmed_none": "We could not confirm the exact steps. Ask at the office.",
        "last_date_passed": "The last date has passed. Ask whether applications will open again.",
        "print_letter": "Print / save PDF",
        "share_whatsapp": "Share on WhatsApp",
        "have": "Have",
        "missing": "Missing",
        "apply_online": "Apply",
        "letter_english_copy": "English copy for the office",
    },
    "te": {
        "help_me_apply": "దరఖాస్తుకు సహాయం",
        "what_to_do": "ఏం చేయాలి",
        "where_to_go": "ఎక్కడికి వెళ్ళాలి",
        "your_papers": "మీ పత్రాలు",
        "also_ask_about": "కార్యాలయం ఇవి కూడా అడగవచ్చు",
        "what_happens_next": "తర్వాత ఏం జరుగుతుంది",
        "make_letter": "నా లేఖ తయారు చేయండి",
        "apply_by": "{date} లోపు దరఖాస్తు చేయండి",
        "confirmed_official": "అధికారిక ఆధారాల నుండి, {date} న సరిచూశాం",
        "confirmed_partly": "ఈ వివరాలను కార్యాలయంలో నిర్ధారించుకోండి",
        "confirmed_none": "ఖచ్చితమైన వివరాలు నిర్ధారించలేకపోయాం. కార్యాలయంలో అడగండి.",
        "last_date_passed": "చివరి తేదీ ముగిసింది. మళ్ళీ దరఖాస్తులు తీసుకుంటారా అని అడగండి.",
        "print_letter": "ప్రింట్ / PDF",
        "share_whatsapp": "WhatsApp లో పంపండి",
        "have": "ఉంది",
        "missing": "లేదు",
        "apply_online": "దరఖాస్తు",
        "letter_english_copy": "కార్యాలయం కోసం ఇంగ్లీష్ కాపీ",
    },
    "hi": {
        "help_me_apply": "आवेदन में मदद",
        "what_to_do": "क्या करना है",
        "where_to_go": "कहाँ जाना है",
        "your_papers": "आपके दस्तावेज़",
        "also_ask_about": "कार्यालय ये भी माँग सकता है",
        "what_happens_next": "आगे क्या होगा",
        "make_letter": "मेरा पत्र बनाएँ",
        "apply_by": "{date} तक आवेदन करें",
        "confirmed_official": "आधिकारिक स्रोतों से, {date} को जाँचा गया",
        "confirmed_partly": "ये कदम कार्यालय में पक्का कर लें",
        "confirmed_none": "सही कदम पक्के नहीं हो सके। कार्यालय में पूछें।",
        "last_date_passed": "आख़िरी तारीख निकल गई है। पूछें कि आवेदन फिर खुलेंगे या नहीं।",
        "print_letter": "प्रिंट / PDF",
        "share_whatsapp": "WhatsApp पर भेजें",
        "have": "है",
        "missing": "नहीं है",
        "apply_online": "आवेदन",
        "letter_english_copy": "कार्यालय के लिए अंग्रेज़ी प्रति",
    },
}

# Fixed letter phrases from docs/HELP_ME_APPLY.md §4.
# Telugu and Hindi were written with AI help and are not yet checked by a native speaker.
LETTER_TEXT = {
    "en": {
        "to": "To,",
        "subject": "Subject: Request for help to apply for {scheme}",
        "opening": "I wish to apply for this scheme. My details are below.",
        "papers_have": "Papers I have",
        "papers_missing": "Papers I still need to get",
        "request": "Please check whether I qualify and tell me the next step.",
        "name": "Name",
        "address": "Address",
        "phone": "Phone",
        "id": "ID number, if the office asks",
        "bank": "Bank account, if the office asks",
        "date": "Date",
        "signature": "Signature",
        "bottom": "This is a letter prepared with BharatSahayak from what the applicant said. It is not an official form.",
    },
    "te": {
        "to": "గౌరవనీయులైన అధికారి గారికి,",
        "subject": "విషయం: {scheme} కోసం దరఖాస్తు చేయడానికి సహాయం కోరుతూ",
        "opening": "నేను ఈ పథకానికి దరఖాస్తు చేయాలనుకుంటున్నాను. నా వివరాలు కింద ఉన్నాయి.",
        "papers_have": "నా దగ్గర ఉన్న పత్రాలు",
        "papers_missing": "నేను ఇంకా తీసుకోవాల్సిన పత్రాలు",
        "request": "నాకు అర్హత ఉందో లేదో పరిశీలించి, తర్వాత ఏం చేయాలో తెలియజేయగలరు.",
        "name": "పేరు",
        "address": "చిరునామా",
        "phone": "ఫోన్",
        "id": "గుర్తింపు సంఖ్య, కార్యాలయం అడిగితే",
        "bank": "బ్యాంకు ఖాతా, కార్యాలయం అడిగితే",
        "date": "తేదీ",
        "signature": "సంతకం",
        "bottom": "ఈ లేఖ దరఖాస్తుదారు చెప్పిన వివరాలతో BharatSahayak ద్వారా తయారైంది. ఇది అధికారిక ఫారం కాదు.",
    },
    "hi": {
        "to": "सेवा में,",
        "subject": "विषय: {scheme} के लिए आवेदन में सहायता का अनुरोध",
        "opening": "मैं इस योजना के लिए आवेदन करना चाहता/चाहती हूँ। मेरा विवरण नीचे है।",
        "papers_have": "मेरे पास ये दस्तावेज़ हैं",
        "papers_missing": "ये दस्तावेज़ अभी बनवाने हैं",
        "request": "कृपया जाँचें कि मैं पात्र हूँ या नहीं, और अगला कदम बताएँ।",
        "name": "नाम",
        "address": "पता",
        "phone": "फ़ोन",
        "id": "पहचान संख्या, यदि कार्यालय माँगे",
        "bank": "बैंक खाता, यदि कार्यालय माँगे",
        "date": "तारीख",
        "signature": "हस्ताक्षर",
        "bottom": "यह पत्र आवेदक की बताई बातों से BharatSahayak की मदद से बना है। यह सरकारी फ़ॉर्म नहीं है।",
    },
}

FACT_TEXT = {
    "en": {
        "state": "State", "district": "District", "area": "Area",
        "business": "Business", "new_unit": "new unit", "existing_unit": "existing unit",
        "project_cost": "Project cost", "own_money": "My own money",
        "course": "Course", "cap": "Admitted through CAP",
        "class12_percentile": "Class 12 percentile",
        "vidyalaxmi_list": "College on PM Vidyalaxmi list",
        "farming": "Farming", "farmer_yes": "farmer",
        "owns_land": "owns cultivable land", "hectares": "hectares",
        "income_tax_payer": "Income tax payer",
        "govt_employee": "Government employee or pensioner",
        "govt_employee_family": "Government employee in family",
        "gender": "Gender", "category": "Category",
        "annual_income": "Yearly family income", "age": "Age",
    },
    "te": {
        "state": "రాష్ట్రం", "district": "జిల్లా", "area": "ప్రాంతం",
        "business": "వ్యాపారం", "new_unit": "కొత్త యూనిట్", "existing_unit": "ఇప్పటికే ఉన్న యూనిట్",
        "project_cost": "ప్రాజెక్ట్ ఖర్చు", "own_money": "నా సొంత డబ్బు",
        "course": "కోర్సు", "cap": "CAP ద్వారా ప్రవేశం",
        "class12_percentile": "12వ తరగతి పర్సంటైల్",
        "vidyalaxmi_list": "PM Vidyalaxmi జాబితాలో కళాశాల",
        "farming": "వ్యవసాయం", "farmer_yes": "రైతు",
        "owns_land": "సొంత సాగు భూమి ఉంది", "hectares": "హెక్టార్లు",
        "income_tax_payer": "ఆదాయపు పన్ను చెల్లింపుదారు",
        "govt_employee": "ప్రభుత్వ ఉద్యోగి లేదా పింఛనుదారు",
        "govt_employee_family": "కుటుంబంలో ప్రభుత్వ ఉద్యోగి",
        "gender": "లింగం", "category": "వర్గం",
        "annual_income": "కుటుంబ వార్షిక ఆదాయం", "age": "వయస్సు",
    },
    "hi": {
        "state": "राज्य", "district": "ज़िला", "area": "क्षेत्र",
        "business": "व्यवसाय", "new_unit": "नई इकाई", "existing_unit": "मौजूदा इकाई",
        "project_cost": "प्रोजेक्ट लागत", "own_money": "मेरा अपना पैसा",
        "course": "कोर्स", "cap": "CAP के ज़रिए दाख़िला",
        "class12_percentile": "कक्षा 12 पर्सेंटाइल",
        "vidyalaxmi_list": "PM Vidyalaxmi सूची में कॉलेज",
        "farming": "खेती", "farmer_yes": "किसान",
        "owns_land": "अपनी खेती की ज़मीन है", "hectares": "हेक्टेयर",
        "income_tax_payer": "आयकर दाता",
        "govt_employee": "सरकारी कर्मचारी या पेंशनभोगी",
        "govt_employee_family": "परिवार में सरकारी कर्मचारी",
        "gender": "लिंग", "category": "वर्ग",
        "annual_income": "वार्षिक पारिवारिक आय", "age": "उम्र",
    },
}

# Fixed Telugu and Hindi translations for general_steps and the sample-story schemes + PMEGP + CSSS.
# Written with AI help and not yet checked by a native speaker.
# Any phrase not listed here falls back to its English text from apply_steps.json (never omitted).
STEP_TRANSLATIONS: dict[str, dict[str, str]] = {
    "te": {
        # General steps
        "Go to the office named here and say which scheme you are asking about.":
            "ఇక్కడ చెప్పిన కార్యాలయానికి వెళ్ళి మీరు ఏ పథకం గురించి అడుగుతున్నారో చెప్పండి.",
        "Ask for the application form, the documents they need and the last date.":
            "దరఖాస్తు ఫారం, కావలసిన పత్రాలు మరియు చివరి తేదీ గురించి అడగండి.",
        "Hand in copies of your documents, not the originals, and keep a receipt.":
            "అసలు పత్రాలు కాకుండా జిరాక్స్ కాపీలు ఇచ్చి, రసీదు తీసుకోండి.",
        # Offices (both original and letter-cleaned variants)
        "your nearest bank branch": "మీ దగ్గరి బ్యాంకు శాఖ",
        "the bank branch": "బ్యాంకు శాఖ",
        "a bank or lender that takes part in CGTMSE": "CGTMSE లో భాగమైన బ్యాంకు లేదా రుణ సంస్థ",
        "the District Industries Centre (DIC) or the KVIC / KVIB office in your district":
            "మీ జిల్లాలోని జిల్లా పరిశ్రమల కేంద్రం (DIC) లేదా KVIC / KVIB కార్యాలయం",
        "the District Industries Centre (DIC) or the KVIC / KVIB office":
            "జిల్లా పరిశ్రమల కేంద్రం (DIC) లేదా KVIC / KVIB కార్యాలయం",
        "a Common Service Centre (CSC) or your local agriculture office":
            "కామన్ సర్వీస్ సెంటర్ (CSC) లేదా మీ స్థానిక వ్యవసాయ కార్యాలయం",
        "a Common Service Centre (CSC) or local agriculture office":
            "కామన్ సర్వీస్ సెంటర్ (CSC) లేదా స్థానిక వ్యవసాయ కార్యాలయం",
        "your local agriculture office": "మీ స్థానిక వ్యవసాయ కార్యాలయం",
        "the local agriculture office": "స్థానిక వ్యవసాయ కార్యాలయం",
        "your bank branch or your college's student office":
            "మీ బ్యాంకు శాఖ లేదా మీ కళాశాల విద్యార్థి కార్యాలయం",
        "the bank branch or college's student office":
            "బ్యాంకు శాఖ లేదా కళాశాల విద్యార్థి కార్యాలయం",
        "your college's scholarship office": "మీ కళాశాల స్కాలర్‌షిప్ కార్యాలయం",
        "the college's scholarship office": "కళాశాల స్కాలర్‌షిప్ కార్యాలయం",
        # PMEGP pause warning
        "The PMEGP portal says new applications are not available now. They will open again after the scheme's continuation is approved. Helpdesk: 022-26712087.":
            "PMEGP పోర్టల్‌లో కొత్త దరఖాస్తులు ప్రస్తుతం అందుబాటులో లేవు. పథకం కొనసాగింపుకు ఆమోదం వచ్చిన తర్వాత మళ్ళీ తెరుచుకుంటాయి. హెల్ప్‌డెస్క్: 022-26712087.",
        # MUDRA
        "Get a quotation for the machines or goods you want to buy, with the supplier's name and price.":
            "మీరు కొనాలనుకుంటున్న యంత్రాలు లేదా సరుకులకు సరఫరాదారు పేరు, ధరతో కొటేషన్ తీసుకోండి.",
        "Apply on the Jan Samarth portal or your bank's website, or take your papers to a bank branch.":
            "Jan Samarth పోర్టల్ లేదా మీ బ్యాంకు వెబ్‌సైట్‌లో దరఖాస్తు చేయండి, లేదా మీ పత్రాలతో బ్యాంకు శాఖకు వెళ్ళండి.",
        "Choose the loan size: Shishu for the smallest loans, then Kishore, then Tarun. Tarun Plus, above ₹10 lakh, is only for people who have repaid a Tarun loan.":
            "రుణ పరిమాణాన్ని ఎంచుకోండి: చిన్న రుణాలకు శిశు, తర్వాత కిషోర్, ఆపై తరుణ్. ₹10 లక్షలకు పైబడిన తరుణ్ ప్లస్ గతంలో తరుణ్ రుణం తిరిగి చెల్లించిన వారికే.",
        "Fill in your business details and the loan you need, choose a bank and upload the documents.":
            "మీ వ్యాపార వివరాలు, కావలసిన రుణం నింపి, బ్యాంకును ఎంచుకుని పత్రాలను అప్‌లోడ్ చేయండి.",
        "Submit and keep the application number.":
            "దరఖాస్తు సమర్పించి, అప్లికేషన్ నంబర్‌ను జాగ్రత్తగా ఉంచుకోండి.",
        "The bank contacts you and decides on the loan. This is a loan that you repay.":
            "బ్యాంకు మిమ్మల్ని సంప్రదించి రుణంపై నిర్ణయం తీసుకుంటుంది. ఇది మీరు తిరిగి చెల్లించాల్సిన రుణం.",
        "Two recent colour photos": "ఇటీవలి రెండు కలర్ ఫోటోలు",
        "Address proof": "చిరునామా రుజువు",
        "For ₹2 lakh or more: the last two years' balance sheets and tax returns, and projected balance sheets":
            "₹2 లక్షలు లేదా అంతకంటే ఎక్కువ రుణానికి: గత రెండేళ్ల బ్యాలెన్స్ షీట్లు, పన్ను రిటర్నులు మరియు అంచనా బ్యాలెన్స్ షీట్లు",
        "MUDRA has no agents or middlemen. Don't pay anyone who offers to arrange this loan.":
            "MUDRA కు ఏజెంట్లు లేదా మధ్యవర్తులు లేరు. ఈ రుణం ఇప్పిస్తామని చెప్పే ఎవరికీ డబ్బు ఇవ్వకండి.",
        # CGTMSE
        "Do not apply to CGTMSE yourself. It deals only with banks and lenders.":
            "CGTMSE కి మీరే నేరుగా దరఖాస్తు చేయకండి. ఇది బ్యాంకులు మరియు రుణ సంస్థలతో మాత్రమే పనిచేస్తుంది.",
        "Ask your bank for a business loan 'with CGTMSE cover', so that you don't have to give collateral.":
            "తాకట్టు పెట్టనవసరం లేకుండా ఉండేందుకు మీ బ్యాంకును 'CGTMSE కవర్‌తో' వ్యాపార రుణం అడగండి.",
        "Hand in your project report and Udyam registration with the loan application.":
            "రుణ దరఖాస్తుతో పాటు మీ ప్రాజెక్ట్ రిపోర్ట్ మరియు ఉద్యమ్ రిజిస్ట్రేషన్ ఇవ్వండి.",
        "If the bank agrees, it arranges the guarantee. The loan must still be repaid.":
            "బ్యాంకు అంగీకరిస్తే, అదే హామీని ఏర్పాటు చేస్తుంది. రుణాన్ని మాత్రం తిరిగి చెల్లించాలి.",
        "CGTMSE says it has no agents. Don't pay anyone who offers to arrange this guarantee.":
            "CGTMSE కి ఏజెంట్లు లేరు. ఈ హామీ ఏర్పాటు చేస్తామని చెప్పే ఎవరికీ డబ్బు ఇవ్వకండి.",
        # PMKISAN
        "Get your Farmer ID first if your state asks for it. 19 states need it for new registrations. Ask your agriculture office or a Common Service Centre.":
            "మీ రాష్ట్రం అడిగితే ముందుగా మీ ఫార్మర్ ఐడీ తీసుకోండి. 19 రాష్ట్రాల్లో కొత్త నమోదుకు ఇది అవసరం. మీ వ్యవసాయ కార్యాలయం లేదా CSC లో అడగండి.",
        "Register on the PM-KISAN portal, in its mobile app, or at a Common Service Centre.":
            "PM-KISAN పోర్టల్‌లో, దాని మొబైల్ యాప్‌లో లేదా కామన్ సర్వీస్ సెంటర్‌లో నమోదు చేసుకోండి.",
        "Give your name, Aadhaar number, bank account and mobile number, and your land details.":
            "మీ పేరు, ఆధార్ నంబర్, బ్యాంకు ఖాతా, మొబైల్ నంబర్ మరియు భూమి వివరాలు ఇవ్వండి.",
        "Complete e-KYC by OTP, fingerprint or face.":
            "OTP, వేలిముద్ర లేదా ముఖ గుర్తింపు ద్వారా e-KYC పూర్తి చేయండి.",
        "Make sure your bank account is linked to Aadhaar and your land records are added to the portal.":
            "మీ బ్యాంకు ఖాతా ఆధార్‌తో లింక్ అయి ఉందని, మీ భూమి రికార్డులు పోర్టల్‌లో చేర్చబడ్డాయని నిర్ధారించుకోండి.",
        "Your state checks your details. Payment starts only after that, into your Aadhaar-linked account.":
            "మీ రాష్ట్రం మీ వివరాలను పరిశీలిస్తుంది. ఆ తర్వాతే మీ ఆధార్-లింక్ ఖాతాలోకి డబ్బు జమ అవుతుంది.",
        "Check progress under 'Know Your Status' on the portal.":
            "పోర్టల్‌లో 'Know Your Status' కింద స్థితిని చూసుకోండి.",
        "Farmer ID, if your state asks for it": "ఫార్మర్ ఐడీ, మీ రాష్ట్రం అడిగితే",
        "The portal holds payments for land bought after 1 February 2019, and where more than one family member is paid, until they are checked.":
            "1 ఫిబ్రవరి 2019 తర్వాత కొన్న భూమికి, లేదా ఒకే కుటుంబంలో ఒకరి కంటే ఎక్కువ మందికి చెల్లింపు జరుగుతుంటే పరిశీలన పూర్తయ్యే వరకు పోర్టల్ చెల్లింపులను నిలిపివేస్తుంది.",
        # KCC
        "Choose the bank where you want the card.": "మీకు కార్డు కావలసిన బ్యాంకును ఎంచుకోండి.",
        "Apply at the branch, or on the bank's website under 'Kisan Credit Card'.":
            "బ్యాంకు శాఖలో లేదా బ్యాంకు వెబ్‌సైట్‌లో 'Kisan Credit Card' కింద దరఖాస్తు చేయండి.",
        "If you get PM-KISAN, ask for the one-page form. The bank already has your basic details. A Common Service Centre can help you send it.":
            "మీకు PM-KISAN వస్తుంటే ఒక పేజీ ఫారం అడగండి. మీ ప్రాథమిక వివరాలు బ్యాంకు వద్ద ఇప్పటికే ఉంటాయి. CSC దీన్ని పంపడంలో సహాయం చేస్తుంది.",
        "Fill in the form with your land and the crops you grow.":
            "మీ భూమి మరియు మీరు పండించే పంటల వివరాలతో ఫారం నింపండి.",
        "Hand in the documents and keep the reference number.":
            "పత్రాలను అందజేసి, రిఫరెన్స్ నంబర్‌ను జాగ్రత్తగా ఉంచుకోండి.",
        "If you are eligible the bank contacts you, usually in 3 to 4 working days. You repay what you borrow.":
            "మీకు అర్హత ఉంటే బ్యాంకు సాధారణంగా 3 నుండి 4 పని దినాల్లో మిమ్మల్ని సంప్రదిస్తుంది. మీరు తీసుకున్న అప్పును తిరిగి చెల్లించాలి.",
        "Two passport-size photos": "రెండు పాస్‌పోర్ట్ సైజు ఫోటోలు",
        "List of crops with the area of each": "ప్రతి పంట విస్తీర్ణంతో పంటల జాబితా",
        "Security papers, only for loans above ₹2 lakh": "₹2 లక్షలకు పైబడిన రుణాలకు మాత్రమే హామీ పత్రాలు",
        # PM_VIDYALAXMI
        "Get your admission letter and the fee structure from your college.":
            "మీ కళాశాల నుండి అడ్మిషన్ లేఖ మరియు ఫీజు వివరాలను తీసుకోండి.",
        "Register on the PM Vidyalaxmi portal and fill in the loan application. Choose up to three banks.":
            "PM Vidyalaxmi పోర్టల్‌లో నమోదు చేసుకుని రుణ దరఖాస్తు నింపండి. గరిష్టంగా మూడు బ్యాంకులను ఎంచుకోండి.",
        "Upload your documents as PDF or JPEG files of at most 200 KB each, and submit.":
            "మీ పత్రాలను ఒక్కొక్కటి గరిష్టంగా 200 KB ఉన్న PDF లేదా JPEG ఫైళ్లుగా అప్‌లోడ్ చేసి సమర్పించండి.",
        "The bank decides on the loan and pays it out. You repay this loan.":
            "బ్యాంకు రుణంపై నిర్ణయం తీసుకుని చెల్లిస్తుంది. ఈ రుణాన్ని మీరు తిరిగి చెల్లించాలి.",
        "For help with the interest, apply again on the same portal after the first instalment is paid.":
            "వడ్డీ సహాయం కోసం, మొదటి వాయిదా చెల్లించిన తర్వాత అదే పోర్టల్‌లో మళ్ళీ దరఖాస్తు చేయండి.",
        "PAN card": "పాన్ కార్డు",
        "Entrance exam result": "ప్రవేశ పరీక్ష ఫలితం",
        "Income certificate, for help with the interest": "వడ్డీ సహాయం కోసం ఆదాయ ధృవీకరణ పత్రం",
        "The portal never asks for payment. Don't pay anyone who promises quick approval.":
            "పోర్టల్ ఎప్పుడూ డబ్బు అడగదు. త్వరగా ఆమోదం ఇప్పిస్తామని చెప్పే ఎవరికీ డబ్బు ఇవ్వకండి.",
        # MH_MAHADBT & MH_RCSM_EBC
        "Open the MahaDBT 2.0 portal, mahadbt2.maharashtra.gov.in, and register with your Aadhaar and an OTP. Create a username and password.":
            "MahaDBT 2.0 పోర్టల్ (mahadbt2.maharashtra.gov.in) తెరిచి, మీ ఆధార్ మరియు OTP తో నమోదు చేసుకోండి. యూజర్‌నేమ్, పాస్‌వర్డ్ సృష్టించండి.",
        "Log in and fill in every part of your profile: personal, address, current course, past marks and hostel.":
            "లాగిన్ చేసి మీ ప్రొఫైల్‌లోని ప్రతి భాగాన్ని నింపండి: వ్యక్తిగత వివరాలు, చిరునామా, ప్రస్తుత కోర్సు, గత మార్కులు మరియు హాస్టల్.",
        "When the profile is 100% complete, choose this scholarship from the suggested list.":
            "ప్రొఫైల్ 100% పూర్తయిన తర్వాత, సూచించిన జాబితా నుండి ఈ స్కాలర్‌షిప్‌ను ఎంచుకోండి.",
        "Answer its questions, upload your documents and submit. Keep the application number.":
            "దాని ప్రశ్నలకు సమాధానం ఇచ్చి, మీ పత్రాలను అప్‌లోడ్ చేసి సమర్పించండి. అప్లికేషన్ నంబర్‌ను ఉంచుకోండి.",
        "Give your college anything it asks for, because the application is checked there first.":
            "మీ కళాశాల అడిగిన వివరాలను ఇవ్వండి, ఎందుకంటే దరఖాస్తు మొదట అక్కడే పరిశీలించబడుతుంది.",
        "Bank account linked to Aadhaar": "ఆధార్‌తో లింక్ చేసిన బ్యాంకు ఖాతా",
        "Ration card with the student's name": "విద్యార్థి పేరు ఉన్న రేషన్ కార్డు",
        "Family declaration that this is for the first two children":
            "ఇది మొదటి ఇద్దరు పిల్లల కోసమే అని కుటుంబ ధృవీకరణ పత్రం",
        "Attendance certificate": "హాజరు ధృవీకరణ పత్రం",
        "Gap certificate, if there was a break in your studies":
            "మీ చదువులో విరామం ఉంటే గ్యాప్ సర్టిఫికెట్",
        "Applications for 2026-27 go only through MahaDBT 2.0. The later steps come from a 2023 guide to the old portal, so screens may differ. Ask your college for the last date.":
            "2026-27 దరఖాస్తులు MahaDBT 2.0 ద్వారా మాత్రమే తీసుకుంటారు. తర్వాతి దశలు పాత పోర్టల్ 2023 గైడ్ నుండి తీసుకున్నవి, కాబట్టి స్క్రీన్‌లు మారవచ్చు. చివరి తేదీ కోసం మీ కళాశాలలో అడగండి.",
        # CSSS
        "Get your one-time registration (OTR) number on the National Scholarship Portal. You need your Aadhaar and a mobile number. It is free.":
            "నేషనల్ స్కాలర్‌షిప్ పోర్టల్‌లో మీ వన్-టైమ్ రిజిస్ట్రేషన్ (OTR) నంబర్ తీసుకోండి. మీ ఆధార్, మొబైల్ నంబర్ అవసరం. ఇది ఉచితం.",
        "Finish the face check in the portal's OTR app on an Android phone. If you can't, a Common Service Centre can do it for you.":
            "ఆండ్రాయిడ్ ఫోన్‌లో పోర్టల్ OTR యాప్ ద్వారా ముఖ గుర్తింపు పూర్తి చేయండి. వీలుకాకపోతే కామన్ సర్వీస్ సెంటర్‌లో చేయించుకోవచ్చు.",
        "Log in with the OTR number, choose this scholarship, fill in the form and upload your documents.":
            "OTR నంబర్‌తో లాగిన్ అయి, ఈ స్కాలర్‌షిప్‌ను ఎంచుకుని, ఫారం నింపి మీ పత్రాలను అప్‌లోడ్ చేయండి.",
        "Tell your college or school that you have applied, because it must check your application on the portal.":
            "మీరు దరఖాస్తు చేసినట్లు మీ కళాశాల లేదా పాఠశాలకు చెప్పండి, ఎందుకంటే వారు పోర్టల్‌లో దాన్ని పరిశీలించాలి.",
        "Your institution checks the application. If something is wrong it sends it back to you to correct, so watch for SMS messages.":
            "మీ విద్యాసంస్థ దరఖాస్తును పరిశీలిస్తుంది. ఏదైనా తప్పు ఉంటే సరిదిద్దడానికి వెనక్కి పంపుతుంది, కాబట్టి SMS సందేశాలను గమనించండి.",
        "You can see the status after logging in with your OTR number.":
            "మీ OTR నంబర్‌తో లాగిన్ అయి స్థితిని చూసుకోవచ్చు.",
    },
    "hi": {
        # General steps
        "Go to the office named here and say which scheme you are asking about.":
            "यहाँ बताए गए कार्यालय में जाएँ और बताएँ कि आप किस योजना के बारे में पूछ रहे हैं।",
        "Ask for the application form, the documents they need and the last date.":
            "आवेदन फ़ॉर्म, ज़रूरी दस्तावेज़ और आख़िरी तारीख के बारे में पूछें।",
        "Hand in copies of your documents, not the originals, and keep a receipt.":
            "असली काग़ज़ नहीं, उनकी फ़ोटोकॉपी जमा करें और रसीद सँभालकर रखें।",
        # Offices (both original and letter-cleaned variants)
        "your nearest bank branch": "आपकी नज़दीकी बैंक शाखा",
        "the bank branch": "बैंक शाखा",
        "a bank or lender that takes part in CGTMSE": "CGTMSE में शामिल कोई बैंक या ऋण संस्थान",
        "the District Industries Centre (DIC) or the KVIC / KVIB office in your district":
            "आपके ज़िले का ज़िला उद्योग केंद्र (DIC) या KVIC / KVIB कार्यालय",
        "the District Industries Centre (DIC) or the KVIC / KVIB office":
            "ज़िला उद्योग केंद्र (DIC) या KVIC / KVIB कार्यालय",
        "a Common Service Centre (CSC) or your local agriculture office":
            "कॉमन सर्विस सेंटर (CSC) या आपका स्थानीय कृषि कार्यालय",
        "a Common Service Centre (CSC) or local agriculture office":
            "कॉमन सर्विस सेंटर (CSC) या स्थानीय कृषि कार्यालय",
        "your local agriculture office": "आपका स्थानीय कृषि कार्यालय",
        "the local agriculture office": "स्थानीय कृषि कार्यालय",
        "your bank branch or your college's student office":
            "आपकी बैंक शाखा या आपके कॉलेज का छात्र कार्यालय",
        "the bank branch or college's student office":
            "बैंक शाखा या कॉलेज का छात्र कार्यालय",
        "your college's scholarship office": "आपके कॉलेज का छात्रवृत्ति कार्यालय",
        "the college's scholarship office": "कॉलेज का छात्रवृत्ति कार्यालय",
        # PMEGP pause warning
        "The PMEGP portal says new applications are not available now. They will open again after the scheme's continuation is approved. Helpdesk: 022-26712087.":
            "PMEGP पोर्टल के अनुसार नए आवेदन अभी बंद हैं। योजना को जारी रखने की मंज़ूरी मिलने के बाद ये फिर खुलेंगे। हेल्पडेस्क: 022-26712087।",
        # MUDRA
        "Get a quotation for the machines or goods you want to buy, with the supplier's name and price.":
            "आप जो मशीनें या सामान ख़रीदना चाहते हैं, उसका आपूर्तिकर्ता के नाम और क़ीमत के साथ कोटेशन लें।",
        "Apply on the Jan Samarth portal or your bank's website, or take your papers to a bank branch.":
            "जन समर्थ पोर्टल या अपने बैंक की वेबसाइट पर आवेदन करें, या अपने काग़ज़ लेकर बैंक शाखा जाएँ।",
        "Choose the loan size: Shishu for the smallest loans, then Kishore, then Tarun. Tarun Plus, above ₹10 lakh, is only for people who have repaid a Tarun loan.":
            "ऋण की श्रेणी चुनें: सबसे छोटे ऋण के लिए शिशु, फिर किशोर, फिर तरुण। ₹10 लाख से ऊपर तरुण प्लस केवल उन्हीं के लिए है जिन्होंने पहले तरुण ऋण चुका दिया है।",
        "Fill in your business details and the loan you need, choose a bank and upload the documents.":
            "अपने व्यवसाय का विवरण और ज़रूरी ऋण राशि भरें, बैंक चुनें और दस्तावेज़ अपलोड करें।",
        "Submit and keep the application number.":
            "आवेदन जमा करें और आवेदन संख्या सँभालकर रखें।",
        "The bank contacts you and decides on the loan. This is a loan that you repay.":
            "बैंक आपसे संपर्क करेगा और ऋण पर निर्णय लेगा। यह ऋण है जिसे आपको वापस चुकाना होगा।",
        "Two recent colour photos": "हाल की दो रंगीन फ़ोटो",
        "Address proof": "पते का प्रमाण",
        "For ₹2 lakh or more: the last two years' balance sheets and tax returns, and projected balance sheets":
            "₹2 लाख या उससे अधिक के लिए: पिछले दो वर्षों की बैलेंस शीट, टैक्स रिटर्न और अनुमानित बैलेंस शीट",
        "MUDRA has no agents or middlemen. Don't pay anyone who offers to arrange this loan.":
            "MUDRA का कोई एजेंट या बिचौलिया नहीं है। यह ऋण दिलाने का वादा करने वाले किसी को पैसे न दें।",
        # CGTMSE
        "Do not apply to CGTMSE yourself. It deals only with banks and lenders.":
            "CGTMSE में स्वयं आवेदन न करें। यह केवल बैंकों और ऋण संस्थानों के साथ काम करता है।",
        "Ask your bank for a business loan 'with CGTMSE cover', so that you don't have to give collateral.":
            "अपने बैंक से 'CGTMSE कवर के साथ' व्यवसाय ऋण माँगें, ताकि आपको गारंटी/गिरवी न देनी पड़े।",
        "Hand in your project report and Udyam registration with the loan application.":
            "ऋण आवेदन के साथ अपनी प्रोजेक्ट रिपोर्ट और उद्यम पंजीकरण जमा करें।",
        "If the bank agrees, it arranges the guarantee. The loan must still be repaid.":
            "यदि बैंक सहमत होता है, तो वह स्वयं गारंटी की व्यवस्था करता है। ऋण फिर भी वापस चुकाना होगा।",
        "CGTMSE says it has no agents. Don't pay anyone who offers to arrange this guarantee.":
            "CGTMSE का कहना है कि उसका कोई एजेंट नहीं है। यह गारंटी दिलाने के लिए किसी को पैसे न दें।",
        # PMKISAN
        "Get your Farmer ID first if your state asks for it. 19 states need it for new registrations. Ask your agriculture office or a Common Service Centre.":
            "यदि आपका राज्य माँगता है तो पहले अपनी फ़ार्मर आईडी बनवाएँ। 19 राज्यों में नए पंजीकरण के लिए यह ज़रूरी है। अपने कृषि कार्यालय या CSC में पूछें।",
        "Register on the PM-KISAN portal, in its mobile app, or at a Common Service Centre.":
            "PM-KISAN पोर्टल, उसके मोबाइल ऐप या कॉमन सर्विस सेंटर में पंजीकरण करें।",
        "Give your name, Aadhaar number, bank account and mobile number, and your land details.":
            "अपना नाम, आधार संख्या, बैंक खाता, मोबाइल नंबर और ज़मीन का विवरण दें।",
        "Complete e-KYC by OTP, fingerprint or face.":
            "OTP, अँगूठे के निशान या चेहरे से e-KYC पूरा करें।",
        "Make sure your bank account is linked to Aadhaar and your land records are added to the portal.":
            "सुनिश्चित करें कि आपका बैंक खाता आधार से जुड़ा है और आपकी ज़मीन के काग़ज़ पोर्टल पर दर्ज हैं।",
        "Your state checks your details. Payment starts only after that, into your Aadhaar-linked account.":
            "आपका राज्य आपके विवरण की जाँच करता है। उसके बाद ही आधार से जुड़े खाते में भुगतान शुरू होता है।",
        "Check progress under 'Know Your Status' on the portal.":
            "पोर्टल पर 'Know Your Status' में स्थिति जाँचें।",
        "Farmer ID, if your state asks for it": "फ़ार्मर आईडी, यदि आपका राज्य माँगे",
        "The portal holds payments for land bought after 1 February 2019, and where more than one family member is paid, until they are checked.":
            "1 फ़रवरी 2019 के बाद ख़रीदी गई ज़मीन के लिए, या परिवार में एक से अधिक सदस्यों को भुगतान होने पर, जाँच पूरी होने तक पोर्टल भुगतान रोक देता है।",
        # KCC
        "Choose the bank where you want the card.": "वह बैंक चुनें जहाँ से आप कार्ड लेना चाहते हैं।",
        "Apply at the branch, or on the bank's website under 'Kisan Credit Card'.":
            "बैंक शाखा में आवेदन करें, या बैंक की वेबसाइट पर 'Kisan Credit Card' के अंतर्गत आवेदन करें।",
        "If you get PM-KISAN, ask for the one-page form. The bank already has your basic details. A Common Service Centre can help you send it.":
            "यदि आपको PM-KISAN मिलता है, तो एक पेज वाला फ़ॉर्म माँगें। बैंक के पास आपका मूल विवरण पहले से है। कॉमन सर्विस सेंटर इसे भेजने में मदद कर सकता है।",
        "Fill in the form with your land and the crops you grow.":
            "फ़ॉर्म में अपनी ज़मीन और उगाई जाने वाली फ़सलों का विवरण भरें।",
        "Hand in the documents and keep the reference number.":
            "दस्तावेज़ जमा करें और संदर्भ संख्या सँभालकर रखें।",
        "If you are eligible the bank contacts you, usually in 3 to 4 working days. You repay what you borrow.":
            "पात्र होने पर बैंक सामान्यतः 3 से 4 कार्य दिवसों में आपसे संपर्क करता है। आप जो उधार लेते हैं उसे वापस चुकाना होता है।",
        "Two passport-size photos": "दो पासपोर्ट साइज़ फ़ोटो",
        "List of crops with the area of each": "प्रत्येक फ़सल के क्षेत्रफल के साथ फ़सलों की सूची",
        "Security papers, only for loans above ₹2 lakh": "₹2 लाख से ऊपर के ऋण के लिए ही ज़मानत के काग़ज़",
        # PM_VIDYALAXMI
        "Get your admission letter and the fee structure from your college.":
            "अपने कॉलेज से प्रवेश पत्र और फ़ीस संरचना लें।",
        "Register on the PM Vidyalaxmi portal and fill in the loan application. Choose up to three banks.":
            "PM Vidyalaxmi पोर्टल पर पंजीकरण करें और ऋण आवेदन भरें। अधिकतम तीन बैंक चुनें।",
        "Upload your documents as PDF or JPEG files of at most 200 KB each, and submit.":
            "अपने दस्तावेज़ अधिकतम 200 KB की PDF या JPEG फ़ाइलों के रूप में अपलोड करें और जमा करें।",
        "The bank decides on the loan and pays it out. You repay this loan.":
            "बैंक ऋण पर निर्णय लेता है और राशि देता है। यह ऋण आपको वापस चुकाना होगा।",
        "For help with the interest, apply again on the same portal after the first instalment is paid.":
            "ब्याज में सहायता के लिए पहली किस्त मिलने के बाद उसी पोर्टल पर फिर आवेदन करें।",
        "PAN card": "पैन कार्ड",
        "Entrance exam result": "प्रवेश परीक्षा का परिणाम",
        "Income certificate, for help with the interest": "ब्याज में सहायता के लिए आय प्रमाण पत्र",
        "The portal never asks for payment. Don't pay anyone who promises quick approval.":
            "पोर्टल कभी पैसे नहीं माँगता। जल्दी मंज़ूरी दिलाने का वादा करने वाले किसी को पैसे न दें।",
        # MH_MAHADBT & MH_RCSM_EBC
        "Open the MahaDBT 2.0 portal, mahadbt2.maharashtra.gov.in, and register with your Aadhaar and an OTP. Create a username and password.":
            "MahaDBT 2.0 पोर्टल (mahadbt2.maharashtra.gov.in) खोलें और अपने आधार व OTP से पंजीकरण करें। यूज़रनेम और पासवर्ड बनाएँ।",
        "Log in and fill in every part of your profile: personal, address, current course, past marks and hostel.":
            "लॉग इन करें और अपनी प्रोफ़ाइल के सभी भाग भरें: व्यक्तिगत विवरण, पता, वर्तमान कोर्स, पिछले अंक और हॉस्टल।",
        "When the profile is 100% complete, choose this scholarship from the suggested list.":
            "प्रोफ़ाइल 100% पूरी होने पर सुझाई गई सूची से यह छात्रवृत्ति चुनें।",
        "Answer its questions, upload your documents and submit. Keep the application number.":
            "उसके प्रश्नों के उत्तर दें, दस्तावेज़ अपलोड करें और जमा करें। आवेदन संख्या सँभालकर रखें।",
        "Give your college anything it asks for, because the application is checked there first.":
            "आपका कॉलेज जो भी माँगे वह दें, क्योंकि आवेदन की पहली जाँच वहीं होती है।",
        "Bank account linked to Aadhaar": "आधार से जुड़ा बैंक खाता",
        "Ration card with the student's name": "छात्र के नाम वाला राशन कार्ड",
        "Family declaration that this is for the first two children":
            "पारिवारिक घोषणा कि यह पहले दो बच्चों के लिए है",
        "Attendance certificate": "उपस्थिति प्रमाण पत्र",
        "Gap certificate, if there was a break in your studies":
            "यदि पढ़ाई में अंतराल रहा हो तो गैप सर्टिफ़िकेट",
        "Applications for 2026-27 go only through MahaDBT 2.0. The later steps come from a 2023 guide to the old portal, so screens may differ. Ask your college for the last date.":
            "2026-27 के आवेदन केवल MahaDBT 2.0 के माध्यम से ही होते हैं। आगे के कदम पुराने पोर्टल की 2023 गाइड से हैं, इसलिए स्क्रीन अलग हो सकती है। आख़िरी तारीख कॉलेज में पूछें।",
        # CSSS
        "Get your one-time registration (OTR) number on the National Scholarship Portal. You need your Aadhaar and a mobile number. It is free.":
            "नेशनल स्कॉलरशिप पोर्टल पर अपना वन-टाइम रजिस्ट्रेशन (OTR) नंबर लें। इसके लिए आधार और मोबाइल नंबर चाहिए। यह मुफ़्त है।",
        "Finish the face check in the portal's OTR app on an Android phone. If you can't, a Common Service Centre can do it for you.":
            "एंड्रॉइड फ़ोन पर पोर्टल के OTR ऐप में फेस चेक पूरा करें। यदि आप नहीं कर सकते, तो कॉमन सर्विस सेंटर यह कर सकता है।",
        "Log in with the OTR number, choose this scholarship, fill in the form and upload your documents.":
            "OTR नंबर से लॉग इन करें, यह छात्रवृत्ति चुनें, फ़ॉर्म भरें और अपने दस्तावेज़ अपलोड करें।",
        "Tell your college or school that you have applied, because it must check your application on the portal.":
            "अपने कॉलेज या स्कूल को बताएँ कि आपने आवेदन कर दिया है, क्योंकि उसे पोर्टल पर आपका आवेदन जाँचना होता है।",
        "Your institution checks the application. If something is wrong it sends it back to you to correct, so watch for SMS messages.":
            "आपका संस्थान आवेदन की जाँच करता है। कोई ग़लती होने पर सुधार के लिए वापस भेजता है, इसलिए SMS संदेश देखते रहें।",
        "You can see the status after logging in with your OTR number.":
            "आप अपने OTR नंबर से लॉग इन करके स्थिति देख सकते हैं।",
    },
}


def is_enabled() -> bool:
    """APPLY_KIT is on by default; APPLY_KIT=off turns all kit data and buttons off."""
    return os.getenv("APPLY_KIT", "on").strip().lower() not in ("off", "0", "false", "no")


def today_ist() -> datetime.date:
    return datetime.datetime.now(IST).date()


def _lang(lang: str | None) -> str:
    return lang if lang in UI_LABELS else "en"


def _tr_step(text: str, lang: str) -> str:
    if lang == "en":
        return text
    return STEP_TRANSLATIONS.get(lang, {}).get(text, text)


def format_date(iso_date: str, lang: str = "en") -> str:
    d = datetime.date.fromisoformat(iso_date)
    code = _lang(lang)
    return f"{d.day} {MONTHS[code][d.month]} {d.year}"


def labels(lang: str = "en") -> dict[str, str]:
    return dict(UI_LABELS[_lang(lang)])


def _clean_office_en(office: str) -> str:
    """Drop 'in your district' and 'nearest' so the letter addresses that office directly."""
    s = office.strip()
    s = re.sub(r"\s+in your district\b", "", s, flags=re.I)
    s = re.sub(r"\byour district'?s\s+", "the ", s, flags=re.I)
    s = re.sub(r"\bnearest\s+", "", s, flags=re.I)
    s = re.sub(r"\s+near you\b", "", s, flags=re.I)
    s = re.sub(r"^your\s+", "the ", s, flags=re.I)
    s = re.sub(r"\bor your\s+", "or ", s, flags=re.I)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,")
    return s


def _office_for_letter(office_en: str, profile: dict, lang: str) -> str:
    cleaned_en = _clean_office_en(office_en)
    office = _tr_step(cleaned_en, lang) if lang != "en" else cleaned_en
    parts = [office]
    district = profile.get("district")
    if isinstance(district, str) and district.strip():
        parts.append(district.strip())
    state = profile.get("state")
    if isinstance(state, str) and state.strip():
        parts.append(str(render.value_text(rules.canonical_state(state), lang, "state")))
    return ", ".join(p for p in parts if p)


def scheme_rule_fields(scheme_id: str) -> set[str]:
    """Every profile fact used by this scheme's own rules, expanding derived facts."""
    scheme = rules.SCHEMES.get(scheme_id) or {}
    used: set[str] = set()
    for r in scheme.get("rules", []):
        used.add(r["field"])
        for cond in r.get("when", []):
            used.add(cond["field"])
    expanded = set(used)
    for f in used:
        expanded |= DERIVED_SOURCES.get(f, set())
    return expanded


def _papers_for_scheme(scheme_id: str, profile: dict, documents_have: list[str] | None, lang: str) -> dict:
    """Have and Missing papers for this specific scheme, reflecting any document photos."""
    if scheme_id not in rules.SCHEMES:
        return {"have": [], "missing": []}
    items = tools.build_checklist([scheme_id], profile, documents_have or [])["checklist"]
    have = [render.doc_name(i["document"], lang) for i in items if i["status"] == "Have"]
    missing = [render.doc_name(i["document"], lang) for i in items if i["status"] != "Have"]
    return {"have": have, "missing": missing}


def _fact_lines(scheme_id: str, profile: dict, lang: str) -> list[str]:
    """Short bullet list of ONLY facts the user stated, gating private facts on scheme rules."""
    code = _lang(lang)
    ft = FACT_TEXT[code]
    rule_fields = scheme_rule_fields(scheme_id)
    lines: list[str] = []

    # Location (only stated pieces)
    loc = []
    if profile.get("state"):
        st = render.value_text(rules.canonical_state(profile["state"]), code, "state")
        loc.append(f"{ft['state']}: {st}")
    if profile.get("district"):
        loc.append(f"{ft['district']}: {profile['district']}")
    if profile.get("area"):
        ar = render.value_text(rules.norm(str(profile["area"])), code, "area")
        loc.append(f"{ft['area']}: {ar}")
    if loc:
        lines.append(". ".join(loc))

    # Business details (stated only; never expected benefit)
    biz = []
    if profile.get("sector"):
        sec = render.value_text(rules.norm(str(profile["sector"])), code, "sector")
        if profile.get("is_new_unit") is True:
            sec = f"{sec} ({ft['new_unit']})"
        elif profile.get("is_new_unit") is False:
            sec = f"{sec} ({ft['existing_unit']})"
        biz.append(f"{ft['business']}: {sec}")
    elif profile.get("business_activity"):
        act = str(profile["business_activity"]).strip()
        if profile.get("is_new_unit") is True:
            act = f"{act} ({ft['new_unit']})"
        biz.append(f"{ft['business']}: {act}")
    if biz:
        lines.append(". ".join(biz))

    money = []
    if profile.get("project_cost_inr") is not None:
        money.append(f"{ft['project_cost']}: {render._rupees(profile['project_cost_inr'])}")
    if profile.get("own_contribution_inr") is not None:
        money.append(f"{ft['own_money']}: {render._rupees(profile['own_contribution_inr'])}")
    if money:
        lines.append(". ".join(money))

    # Student details
    course = []
    if profile.get("course_level"):
        course.append(str(render.value_text(rules.norm(str(profile["course_level"])), code, "course_level")))
    if profile.get("course_type"):
        course.append(str(render.value_text(rules.norm(str(profile["course_type"])), code, "course_type")))
    if course:
        lines.append(f"{ft['course']}: {', '.join(course)}")
    stu_extra = []
    if profile.get("admitted_via_cap") is True and ("admitted_via_cap" in rule_fields or profile.get("situation") == "student"):
        stu_extra.append(f"{ft['cap']}: {render.value_text(True, code)}")
    if profile.get("class12_percentile") is not None and "class12_percentile" in rule_fields:
        stu_extra.append(f"{ft['class12_percentile']}: {profile['class12_percentile']}")
    if profile.get("institution_in_vidyalaxmi_list") is True and "institution_in_vidyalaxmi_list" in rule_fields:
        stu_extra.append(f"{ft['vidyalaxmi_list']}: {render.value_text(True, code)}")
    if stu_extra:
        lines.append(". ".join(stu_extra))

    # Farmer details
    farm = []
    if profile.get("is_farmer") is True:
        farm.append(ft["farmer_yes"])
    if profile.get("owns_cultivable_land") is True:
        land = ft["owns_land"]
        if profile.get("land_hectares") is not None:
            land = f"{land} ({profile['land_hectares']:g} {ft['hectares']})"
        farm.append(land)
    if farm:
        lines.append(f"{ft['farming']}: {', '.join(farm)}")

    farm_checks = []
    if profile.get("is_income_tax_payer") is not None and "is_income_tax_payer" in rule_fields:
        farm_checks.append(f"{ft['income_tax_payer']}: {render.value_text(profile['is_income_tax_payer'], code)}")
    if profile.get("is_govt_employee_or_pensioner") is not None and "is_govt_employee_or_pensioner" in rule_fields:
        farm_checks.append(f"{ft['govt_employee']}: {render.value_text(profile['is_govt_employee_or_pensioner'], code)}")
    if profile.get("is_govt_employee_in_family") is not None and "is_govt_employee_in_family" in rule_fields:
        farm_checks.append(f"{ft['govt_employee_family']}: {render.value_text(profile['is_govt_employee_in_family'], code)}")
    if farm_checks:
        lines.append(". ".join(farm_checks))

    # Gender & private facts: ONLY when used by this scheme's own rules
    gated = []
    if "gender" in rule_fields and profile.get("gender"):
        gated.append(f"{ft['gender']}: {render.value_text(rules.norm(str(profile['gender'])), code, 'gender')}")
    if "category" in rule_fields and profile.get("category"):
        cat = str(profile["category"]).strip()
        cat_txt = render.value_text(rules.norm(cat), code, "category") if rules.norm(cat) in render.VALUES else cat.upper()
        gated.append(f"{ft['category']}: {cat_txt}")
    if "age" in rule_fields and profile.get("age") is not None:
        gated.append(f"{ft['age']}: {profile['age']}")
    if "annual_family_income_inr" in rule_fields and profile.get("annual_family_income_inr") is not None:
        gated.append(f"{ft['annual_income']}: {render._rupees(profile['annual_family_income_inr'])}")
    if gated:
        lines.append(". ".join(gated))

    return lines


def _build_one_letter(scheme_id: str, scheme_name: str, office_en: str, profile: dict,
                      documents_have: list[str] | None, lang: str) -> dict:
    code = _lang(lang)
    lt = LETTER_TEXT[code]
    papers = _papers_for_scheme(scheme_id, profile, documents_have, code)
    facts = _fact_lines(scheme_id, profile, code)
    to_line = f"{lt['to']} {_office_for_letter(office_en, profile, code)}"
    subject = lt["subject"].format(scheme=scheme_name)
    blanks_row1 = [
        f"{lt['name']}: {BLANK}",
        f"{lt['address']}: {BLANK}",
        f"{lt['phone']}: {BLANK}",
    ]
    blanks_row2 = [
        f"{lt['id']}: {BLANK}",
        f"{lt['bank']}: {BLANK}",
    ]
    date_line = f"{lt['date']}: {BLANK}"
    signature_line = f"{lt['signature']}: {BLANK}"

    # Plain text rendering for WhatsApp sharing and assertions
    text_lines = [date_line, "", to_line, "", subject, "", lt["opening"]]
    for f in facts:
        text_lines.append(f"- {f}")
    if papers["have"] or papers["missing"]:
        text_lines.append("")
    if papers["have"]:
        text_lines.append(f"{lt['papers_have']}: {', '.join(papers['have'])}")
    if papers["missing"]:
        text_lines.append(f"{lt['papers_missing']}: {', '.join(papers['missing'])}")
    text_lines += [
        "",
        lt["request"],
        "",
        "   ".join(blanks_row1),
        "   ".join(blanks_row2),
        signature_line,
        "",
        lt["bottom"],
    ]
    return {
        "lang": code,
        "date_line": date_line,
        "to_line": to_line,
        "subject": subject,
        "opening": lt["opening"],
        "facts": facts,
        "papers_have_label": lt["papers_have"],
        "papers_have": papers["have"],
        "papers_missing_label": lt["papers_missing"],
        "papers_missing": papers["missing"],
        "request": lt["request"],
        "blanks": [blanks_row1, blanks_row2],
        "signature_line": signature_line,
        "bottom": lt["bottom"],
        "plain_text": "\n".join(text_lines),
    }


def build_letters(scheme_id: str, scheme_name: str, office_en: str, profile: dict,
                  documents_have: list[str] | None, lang: str = "en") -> list[dict]:
    """One English letter for English chats; [user_lang_letter, english_letter] for other languages."""
    code = _lang(lang)
    en_letter = _build_one_letter(scheme_id, scheme_name, office_en, profile, documents_have, "en")
    if code == "en":
        return [en_letter]
    local_letter = _build_one_letter(scheme_id, scheme_name, office_en, profile, documents_have, code)
    return [local_letter, en_letter]


def _entry_for(scheme_id: str) -> dict:
    """Lookup in apply_steps.json; missing schemes fall back safely to general_steps."""
    raw = SCHEME_STEPS.get(scheme_id)
    if raw is not None:
        return raw
    return {
        "confirmed": "not_confirmed",
        "how": "office",
        "office": "the district office for this scheme",
        "steps": [],
        "what_happens_next": [],
        "also_ask_about": [],
        "warning": None,
        "last_date": None,
        "sources": [],
        "applications_paused": False,
    }


def _term_ok(scheme_id: str, state: dict) -> bool:
    matches = {m["id"]: m for m in (state.get("matches") or [])}
    m = matches.get(scheme_id)
    if not m or m.get("status") != "eligible":
        return False
    date = state.get(f"verify_date:{scheme_id}")
    return date is not None and not date.get("issues")


def can_show_kit(card: dict, state: dict) -> bool:
    """Exact rules from docs/HELP_ME_APPLY.md §2 for showing the 'Help me apply' button."""
    if not is_enabled():
        return False
    sid = card["id"]
    entry = _entry_for(sid)
    if entry.get("applications_paused"):
        return False
    if not _term_ok(sid, state):
        return False
    if card.get("label") == "Verified":
        return True
    return card.get("label") == "Verify" and card.get("source_check") == "unreachable"


def build_kit(card: dict, state: dict, lang: str = "en",
              today: datetime.date | None = None) -> dict | None:
    """Builds the full in-card kit + letters dict for one eligible card, or None if not allowed."""
    if not can_show_kit(card, state):
        return None
    code = _lang(lang)
    ui = labels(code)
    sid = card["id"]
    entry = _entry_for(sid)
    profile = state.get("profile") or {}
    documents_have = state.get("documents_have") or []

    confirmed = entry.get("confirmed", "not_confirmed")
    if confirmed == "official":
        raw_steps = list(entry.get("steps") or []) or list(GENERAL_STEPS)
        confidence_note = ui["confirmed_official"].format(date=format_date(CHECKED_ON, code))
    elif confirmed == "partly_confirmed":
        raw_steps = list(entry.get("steps") or []) or list(GENERAL_STEPS)
        confidence_note = ui["confirmed_partly"]
    else:
        raw_steps = list(GENERAL_STEPS)
        confidence_note = ui["confirmed_none"]

    # Deadline check in India time
    last_date_iso = entry.get("last_date")
    expired = False
    last_date_text = None
    if last_date_iso:
        check_day = today if today is not None else today_ist()
        deadline = datetime.date.fromisoformat(last_date_iso)
        if check_day > deadline:
            expired = True
            last_date_text = ui["last_date_passed"]
        else:
            last_date_text = ui["apply_by"].format(date=format_date(last_date_iso, code))

    office_en = entry.get("office") or "the district office for this scheme"
    office_text = _tr_step(office_en, code)
    lead_with_office = (
        card.get("source_check") == "unreachable"
        or card.get("apply_ok") is False
        or not card.get("apply_url")
    )
    papers = _papers_for_scheme(sid, profile, documents_have, code)
    also_ask = [_tr_step(x, code) for x in (entry.get("also_ask_about") or [])]
    warning = _tr_step(entry["warning"], code) if entry.get("warning") else None

    if expired:
        steps = []
        what_next = []
        can_make_letter = False
        letters: list[dict] = []
    else:
        steps = [_tr_step(s, code) for s in raw_steps]
        what_next = [_tr_step(s, code) for s in (entry.get("what_happens_next") or [])]
        can_make_letter = True
        letters = build_letters(sid, card["name"], office_en, profile, documents_have, code)

    return {
        "scheme_id": sid,
        "confirmed": confirmed,
        "confidence_note": confidence_note,
        "last_date": last_date_iso,
        "last_date_text": last_date_text,
        "expired": expired,
        "lead_with_office": lead_with_office,
        "office": office_text,
        "apply_url": card.get("apply_url") if card.get("apply_ok") is not False else None,
        "steps": steps,
        "papers": papers,
        "also_ask_about": also_ask,
        "what_happens_next": what_next,
        "warning": warning,
        "can_make_letter": can_make_letter,
        "letters": letters,
        "labels": ui,
    }


def attach(cards: list[dict], state: dict, lang: str = "en",
           today: datetime.date | None = None) -> list[dict]:
    """Attaches 'apply_kit' to eligible cards (and pause guidance to paused Verify cards).
    Does nothing at all when APPLY_KIT=off."""
    if not is_enabled():
        return cards
    code = _lang(lang)
    for c in cards:
        entry = SCHEME_STEPS.get(c["id"])
        if entry and entry.get("applications_paused"):
            if c.get("label") == "Verify" and entry.get("warning"):
                c["pause_warning"] = _tr_step(entry["warning"], code)
            continue
        kit = build_kit(c, state, code, today=today)
        if kit is not None:
            c["apply_kit"] = kit
    return cards
