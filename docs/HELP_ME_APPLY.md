# "Help me apply" kit: what to build

Written for version 2026-12-27.24. Facts were checked on 27 December 2026. This describes behaviour; no app code has been written for it.

**The idea:** the app already says which schemes a person can apply for. This adds the next step: how to apply, and a one-page letter to take to the office.

**Files that go with this:** `apply_steps.json` (steps, offices, papers and sources for each scheme, in English). Put it in `bharat_sahayak/`. Put this document in `docs/`.

## 1. What the person sees

1. A scheme card the person can apply for now has a **Help me apply** button, next to the existing Apply link.
2. Tapping it opens the kit inside the card. Tapping again closes it. From top to bottom:
   - **Last date**, if the scheme has one.
   - **What to do**: numbered steps.
   - **Where to go**: the office, and the official Apply link.
   - **Your papers**: which ones they have, which they still need, and other papers the office may ask for.
   - **What happens next**.
   - A short note saying how sure we are (section 3), and the warning if there is one.
   - A **Make my letter** button.
3. **Make my letter** shows a one-page letter in the person's language, followed by the same letter in English for the office. If the chat is in English, there is only one.
4. Under it are **Print / save PDF** and **Share on WhatsApp**. Print prints only the letter, not the whole page.

It must look like the rest of the page (same colours, fonts, button sizes) and fit a 360-pixel-wide phone without sideways scrolling. Buttons are at least 44 pixels high.

## 2. When the button appears

- The person passes the scheme's rules, **and** the app's status and end-date check found no problem.
- It still appears if the official page simply couldn't be opened just now. Government sites are often slow, and the person can still go to the office. In that case, or when the Apply page isn't opening, the kit leads with the office.
- Never on a scheme with `applications_paused` set to true in `apply_steps.json` (now PMEGP and SURYAGHAR).
- Never on schemes that have ended or whose status is unclear, that need more information, or that the person doesn't qualify for.

Expected in the three sample stories:

| Story | Button on | No button on |
|---|---|---|
| Lakshmi, pickle business | MUDRA, CGTMSE | PMFME (its term ended), PMEGP (new applications paused) |
| Farmer in Nashik | PMKISAN, KCC, SHC | PMFBY, PMKUSUM (status unclear) |
| Student in Pune | PM_VIDYALAXMI, MH_MAHADBT, MH_RCSM_EBC | schemes that aren't a match |

## 3. How to use `apply_steps.json`

Each scheme has `confirmed`, with three possible values. The person must see the difference:

| Value | Schemes | Show |
|---|---|---|
| `official` | 29 | The steps, and "Steps from official sources, checked 27 December 2026" |
| `partly_confirmed` | 15 | The steps, and "Confirm these steps at the office" |
| `not_confirmed` | 14 | The file's `general_steps`, and "We could not confirm the exact steps. Ask at the office." |

- `official` means the steps came from an official page. It doesn't mean applications are open today.
- `warning`, when present, is always shown, whatever the value.
- `last_date`: show "Apply by 31 December 2026". After that date (India time), replace the steps with "The last date has passed. Ask whether applications will open again." and hide the letter button.
- `also_ask_about`: papers named by the source that aren't in the app's own list. Show them as "The office may also ask for", never as Have or Missing.
- `sources` are for checking and for the README. The person's links are the scheme's existing `apply_url` and `source_url`. Don't use `sources` as Apply links.
- The file also covers the 16 schemes in `NATIONAL_SCHEMES.md`. Ignore ids that aren't in `schemes.json` yet. They start working when those schemes are added.
- A scheme that isn't in the file gets the general steps. It must never cause an error.

## 4. The letter

Built in code from saved facts. Gemini is never called.

**Rules**
1. Use only facts the person gave. Never guess, and never fill a gap with a likely value.
2. Always leave a blank line to fill in by hand for: name, address, phone number, Aadhaar or other ID number, bank account, date and signature. The app doesn't ask for these, and must not offer boxes to type them in.
3. A fact the person didn't give is left out of the letter.
4. Category, income and age are private. Include them only if that scheme's own rules use them. Some rules use a fact the app works out: for example, PMEGP's "special category" comes from gender and category, so both of those count as used.
5. Never say the person is approved or entitled. Say they wish to apply, and ask the office to check.
6. Never mention an expected amount of benefit. The project cost and own money they stated are fine.
7. Print this at the bottom: "This is a letter prepared with BharatSahayak from what the applicant said. It is not an official form."
8. Don't store the letter or its text anywhere, including "My schemes".

**Order:** date (blank); To (the office from the file); Subject; one opening sentence; facts as a short list; papers attached (ones they have, then ones to follow); request; blanks; signature; bottom line.

**Fixed wording.** The Telugu and Hindi here were written with AI help and are not yet checked by a native speaker.

| Part | English | Telugu | Hindi |
|---|---|---|---|
| To | To, | గౌరవనీయులైన అధికారి గారికి, | सेवा में, |
| Subject | Subject: Request for help to apply for {scheme} | విషయం: {scheme} కోసం దరఖాస్తు చేయడానికి సహాయం కోరుతూ | विषय: {scheme} के लिए आवेदन में सहायता का अनुरोध |
| Opening | I wish to apply for this scheme. My details are below. | నేను ఈ పథకానికి దరఖాస్తు చేయాలనుకుంటున్నాను. నా వివరాలు కింద ఉన్నాయి. | मैं इस योजना के लिए आवेदन करना चाहता/चाहती हूँ। मेरा विवरण नीचे है। |
| Papers with me | Papers I have | నా దగ్గర ఉన్న పత్రాలు | मेरे पास ये दस्तावेज़ हैं |
| Papers to follow | Papers I still need to get | నేను ఇంకా తీసుకోవాల్సిన పత్రాలు | ये दस्तावेज़ अभी बनवाने हैं |
| Request | Please check whether I qualify and tell me the next step. | నాకు అర్హత ఉందో లేదో పరిశీలించి, తర్వాత ఏం చేయాలో తెలియజేయగలరు. | कृपया जाँचें कि मैं पात्र हूँ या नहीं, और अगला कदम बताएँ। |
| Name | Name | పేరు | नाम |
| Address | Address | చిరునామా | पता |
| Phone | Phone | ఫోన్ | फ़ोन |
| ID | ID number, if the office asks | గుర్తింపు సంఖ్య, కార్యాలయం అడిగితే | पहचान संख्या, यदि कार्यालय माँगे |
| Bank | Bank account, if the office asks | బ్యాంకు ఖాతా, కార్యాలయం అడిగితే | बैंक खाता, यदि कार्यालय माँगे |
| Date | Date | తేదీ | तारीख |
| Signature | Signature | సంతకం | हस्ताक्षर |
| Bottom line | This is a letter prepared with BharatSahayak from what the applicant said. It is not an official form. | ఈ లేఖ దరఖాస్తుదారు చెప్పిన వివరాలతో BharatSahayak ద్వారా తయారైంది. ఇది అధికారిక ఫారం కాదు. | यह पत्र आवेदक की बताई बातों से BharatSahayak की मदद से बना है। यह सरकारी फ़ॉर्म नहीं है। |

**Example: Lakshmi's story, MUDRA, English**

> Date: ____________
>
> To, the bank branch, Nirmal, Telangana
>
> **Subject: Request for help to apply for Pradhan Mantri MUDRA Yojana**
>
> I wish to apply for this scheme. My details are below.
> - State: Telangana. District: Nirmal. Area: village
> - Business: food processing (new unit)
> - Project cost: ₹4,00,000. My own money: ₹1,00,000
>
> Papers I still need to get: Aadhaar card, PAN card, project report / business plan, bank statement (6 months), business address proof, passport-size photo
>
> Please check whether I qualify and tell me the next step.
>
> Name: ____________ Address: ____________ Phone: ____________
> ID number, if the office asks: ____________ Bank account, if the office asks: ____________
> Signature: ____________
>
> _This is a letter prepared with BharatSahayak from what the applicant said. It is not an official form._

In the letter, drop "in your district" and "nearest" from the office name, because the letter goes to that office. Her name isn't printed even though the sample is called Lakshmi: she never says it in her message.

## 5. Words on the page

Same note on the Telugu and Hindi: AI help, not yet checked by a native speaker.

| English | Telugu | Hindi |
|---|---|---|
| Help me apply | దరఖాస్తుకు సహాయం | आवेदन में मदद |
| What to do | ఏం చేయాలి | क्या करना है |
| Where to go | ఎక్కడికి వెళ్ళాలి | कहाँ जाना है |
| Your papers | మీ పత్రాలు | आपके दस्तावेज़ |
| The office may also ask for | కార్యాలయం ఇవి కూడా అడగవచ్చు | कार्यालय ये भी माँग सकता है |
| What happens next | తర్వాత ఏం జరుగుతుంది | आगे क्या होगा |
| Make my letter | నా లేఖ తయారు చేయండి | मेरा पत्र बनाएँ |
| Apply by {date} | {date} లోపు దరఖాస్తు చేయండి | {date} तक आवेदन करें |
| Steps from official sources, checked {date} | అధికారిక ఆధారాల నుండి, {date} న సరిచూశాం | आधिकारिक स्रोतों से, {date} को जाँचा गया |
| Confirm these steps at the office | ఈ వివరాలను కార్యాలయంలో నిర్ధారించుకోండి | ये कदम कार्यालय में पक्का कर लें |
| We could not confirm the exact steps. Ask at the office. | ఖచ్చితమైన వివరాలు నిర్ధారించలేకపోయాం. కార్యాలయంలో అడగండి. | सही कदम पक्के नहीं हो सके। कार्यालय में पूछें। |
| The last date has passed. Ask whether applications will open again. | చివరి తేదీ ముగిసింది. మళ్ళీ దరఖాస్తులు తీసుకుంటారా అని అడగండి. | आख़िरी तारीख निकल गई है। पूछें कि आवेदन फिर खुलेंगे या नहीं। |

The steps need Telugu and Hindi too, stored as fixed text, so that opening a kit never calls Gemini. Until a step is translated, show it in English rather than leaving it out.

## 6. How it fits into the app

- Put the logic in a new file, `bharat_sahayak/apply_kit.py`, and the page part in a new `static/apply.js` and `static/apply.css`. Change `server.py` and `static/index.html` as little as possible.
- Send the kit with the cards in the final answer, so opening it is instant and needs no extra request.
- The setting `APPLY_KIT` is on by default. With `APPLY_KIT=off`, no button and no kit data appear, and the app behaves as it does today.
- When a document photo changes the papers list, the kit and the letter use the new list.
- Leave alone: `.env`, `schemes.json`, `rules.py`, `benefits.py`, `agent.py`, `account.*`, `look.css`, `deploy.sh`. Add no new packages.

## 7. Tests that prove it works

No test may call Gemini or open a web page.

1. The three stories give the buttons in section 2.
2. PMFME (ended) and any scheme with `applications_paused` never have a kit. A scheme whose page was only unreachable still has one.
3. Every active scheme in `schemes.json` has an entry in `apply_steps.json`. An entry with steps has at least one source. A `not_confirmed` entry has none and shows the general steps.
4. Ids in the file that aren't in `schemes.json`, and schemes that aren't in the file, cause no error.
5. Lakshmi's MUDRA letter contains ₹4,00,000, ₹1,00,000 and Nirmal, and blanks for name, address, phone, ID, bank and signature.
6. With the project cost removed from the profile, the letter has no project cost and no made-up figure.
7. A letter for a scheme whose rules don't use income doesn't mention income. The same goes for category and age.
8. No letter contains "approved", "eligible", "entitled" or an expected benefit amount. Every letter has the "not an official form" line.
9. The kit's headings and the letter exist in English, Telugu and Hindi. A Telugu chat gives a Telugu letter and an English one; an English chat gives one letter.
10. On 31 December 2026 (India time) CSSS shows "Apply by". On 1 January 2027 it shows that the last date has passed, with no letter button.
11. With `APPLY_KIT=off`, the answer has no kit data.
12. All existing tests still pass, and the sample stories give the same schemes and amounts as before.

## 8. Suggested order

- **3A:** the button and the kit, with English steps; Telugu and Hindi for the headings, and for the steps of the nine schemes in the sample stories.
- **3B:** the letter, print and WhatsApp.
- **3C:** Telugu and Hindi for the remaining steps (about 260 short phrases in the whole file). If time is short, leave this out; the steps then show in English.

**What to look for:** in Lakshmi's story, tap the button on MUDRA. You should see five numbered steps in Telugu, the bank branch, and her papers. Make the letter: Telugu first, then English, with a blank line for her name. Print preview shows only the letter.

## 9. Facts to be careful about

- **Ladki Bahin (Maharashtra):** a news report said new registrations were halted. No official page was found saying they have reopened, so the warning must show.
- **PMEGP:** the portal moved to pmegp.msme.gov.in. The portal itself confirms that new applications are paused. Its notice, seen on 27 December 2026, says: "Fresh application submission under PMEGP is presently unavailable. The facility will be enabled upon approval for continuation of the Scheme with the revised guidelines by the competent authority." If it opens again, set `applications_paused` to false, take the pause out of `warning`, and give PMEGP the button.
- **Links to change in `schemes.json` (a separate change, not part of this kit):** `apply_url` for PMEGP to https://pmegp.msme.gov.in/, for MUDRA to https://www.jansamarth.in/, and for MH_MAHADBT, MH_RCSM_EBC and MH_GIRLSFEE to https://mahadbt2.maharashtra.gov.in/. While PMEGP is paused, also set its `status` to `verify`. That takes the ₹1,40,000 total out of Lakshmi's report. The details are in `steps-check/CORRECTIONS.md`.
- **Lek Ladki (Maharashtra):** the official steps go through the Anganwadi worker, but the app's own note says applications moved to MahaDBT 2.0.
- **YASASVI:** the portal shows the college scheme closed on 11 December 2026, while the school scheme is open to 31 December.
- **CSSS:** the portal's last date is 31 December 2026, three days after the sprint.
- **Read through summaries:** most pages were read by a tool that summarises them, and some copies were undated. The nine sample-story schemes were checked a second time, also through summaries; the others were not. Any other scheme may have paused or moved.
