# 16 more national schemes for BharatSahayak: checked facts

Checked on 27 December 2026. This is input for building in Antigravity; no app code has been changed for it.

**How to read it**

- Every amount below comes from the official page linked beside it. Where the newest official page is old, the entry says so and the card must show a "check the current amount" note.
- Rules are written the way `schemes.json` writes them: field, operator, value.
- "Show only if" is new. It stops a person who asks about a house from getting cards about widowhood or disability. See section 3.
- Rules marked **not in source** are choices made to keep the cards useful, not official rules.
- PIB is the Press Information Bureau, the government's official news service.

## 1. Summary

| Id | Scheme | Benefit | Status to set |
|---|---|---|---|
| VAYVANDANA | Ayushman Vay Vandana, age 70+ | Hospital cover up to ₹5 lakh a year | active |
| AYUSHMAN | Ayushman Bharat PM-JAY | Hospital cover up to ₹5 lakh per family a year | active |
| PENSION_OLDAGE | PM Vridhavastha Pension | ₹200 a month at 60–79, ₹500 at 80+ | active |
| PENSION_WIDOW | PM Vidhawa Pension | ₹300 a month at 40–79, ₹500 at 80+ | active |
| PENSION_DISABILITY | PM Divyangjan Pension | ₹375 a month under 80, ₹625 at 80+ | verify |
| FAMILY_BENEFIT | PM Parivar Labh | ₹20,000 once | active |
| JSY | Janani Suraksha Yojana | ₹600 to ₹1,400 once | active, with a note |
| ADIP | Aids for people with disabilities | Aids, up to ₹15,000 in most cases | active |
| VAYOSHRI | Rashtriya Vayoshri Yojana, age 60+ | Free aids | active |
| ESHRAM | e-Shram registration | Free registration, no cash | active |
| PMSYM | PM Shram Yogi Maandhan | ₹3,000 a month from age 60 | active |
| PMVBRY | PM Viksit Bharat Rozgar Yojana | Up to ₹15,000 for a first formal job | active, end date 2027-07-31 |
| PMKVY | PM Kaushal Vikas Yojana 4.0 | Skill training | verify |
| SURYAGHAR | PM Surya Ghar | Rooftop solar subsidy, up to ₹78,000 | verify: new applications are paused |
| PRAGATI | AICTE Pragati, for girls | ₹50,000 a year | active, end date 2026-12-31 |
| SAKSHAM | AICTE Saksham, for disabled students | ₹50,000 a year | active, end date 2026-12-31 |

PRAGATI and SAKSHAM go in the `student` group. All the others go in `women_welfare`, which is already the app's general welfare group for anyone.

## 2. The schemes

### Health

**VAYVANDANA: Ayushman Vay Vandana Card**
- Benefit: hospital treatment cover up to ₹5 lakh a year, whatever the person's income. In a family that already has PM-JAY, people aged 70+ get an extra ₹5 lakh top-up. This is cover, not cash: never add it to a total.
- Rule: `age gte 70`. Show only if age is 70 or more.
- Note for the card: people with CGHS, ECHS or CAPF cover must choose between that and this one.
- Apply: beneficiary.nha.gov.in, the Ayushman app, or a listed hospital. Helpline 14555.
- Documents: Aadhaar card. The portal uses Aadhaar e-KYC.
- Sources: [PIB, 22 Dec 2026](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2353018&reg=48&lang=2) (cover, age, top-up); [PIB, 6 Dec 2026](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2346163&reg=48&lang=2) (how to get the card); [PIB release 2082288](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2082288) (CGHS choice).

**AYUSHMAN: Ayushman Bharat PM-JAY**
- Benefit: cashless hospital treatment up to ₹5 lakh per family a year. Cover, not cash.
- Rule: `on_ayushman_list eq true`. The official list covers the bottom 40% of families, plus the families of ASHA and Anganwadi workers. The app can't work this out from income, so it must ask whether the family is on the list and say how to check.
- Runs in all 36 States and Union Territories ([PIB, 14 Dec 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2349453&reg=3&lang=1)).
- Apply and documents: as for VAYVANDANA. Other sources: the same PIB releases of 22 and 6 Dec 2026.

### Pensions and family support

These four are the National Social Assistance Programme. The Cabinet renamed it Pradhan Mantri Samajik Sahayata Yojana on 14 October 2026 and continued it to 2030-31. Add the old names as aliases: NSAP, IGNOAPS, IGNWPS, IGNDPS, NFBS.

- Sources for all four: [PIB, 22 Oct 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2326529&reg=48&lang=2) (new names, disability changes); [PIB explainer, 31 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10326_20261031_09462801.pdf) (amounts and ages).
- All need `is_bpl eq true`: the household is below the poverty line.
- Apply at the gram panchayat, the municipality or the state's social welfare department ([rural ministry FAQ](https://www.dord.gov.in/static/uploads/2024/07/1ff5b85d83a44d7b22cda3b40547ed4c.pdf)). Use this FAQ only for where to apply: its amounts are out of date.
- The figures are the central share. States add ₹50 to ₹5,700 a month, so the card should say "your state usually adds more".
- The sources don't give a document list. Suggested, **not in source**: Aadhaar card, BPL proof, bank passbook, and the proof named under each scheme.

| Id | Extra rules | Amount | Extra document | Show only if |
|---|---|---|---|---|
| PENSION_OLDAGE | `age gte 60` | ₹200 a month; ₹500 from age 80 | Age proof | age is 60 or more |
| PENSION_WIDOW | `is_widow eq true`, `age gte 40` | ₹300 a month; ₹500 from age 80 | Husband's death certificate | is_widow |
| PENSION_DISABILITY | `disability_pct gte 40`, no minimum age | ₹375 a month; ₹625 from age 80 | Disability certificate | has_disability |
| FAMILY_BENEFIT | `family_breadwinner_died eq true`, `breadwinner_age between 18 and 59` | ₹20,000 once | Death certificate | family_breadwinner_died or is_widow |

- PENSION_DISABILITY is "verify" because the new 40% limit and amounts were approved in October 2026, with revised guidelines due within three months. Until then an office may still use the old rules: 80% disability, ₹300 and ₹500. Status note: "The new 40% limit and higher amounts were approved in October 2026. Ask the office whether they have started."

### Mothers

**JSY: Janani Suraksha Yojana**
- Benefit: cash after giving birth in a government or accredited private hospital.

| State group | Village | Town | Who |
|---|---|---|---|
| Low performing states | ₹1,400 | ₹1,000 | Every woman |
| All other states | ₹700 | ₹600 | BPL, SC or ST women only |

- Low performing states: Uttar Pradesh, Uttarakhand, Bihar, Jharkhand, Madhya Pradesh, Chhattisgarh, Assam, Rajasthan, Odisha, Jammu and Kashmir.
- Rules: `is_pregnant_or_new_mother eq true`. For other states, also BPL or category SC or ST.
- Show only if is_pregnant_or_new_mother.
- The amounts are from older releases: [PIB release 1602361](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1602361&reg=48&lang=2) (amounts, who) and [PIB, 18 July 2014](https://www.pib.gov.in/newsite/PrintRelease.aspx?relid=106950) (state list). [A PIB explainer of 6 June 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jun/doc202666885701.pdf) describes the scheme but gives no amount. Show the figure with the existing "Check the current amount at the office" note, and leave it out of totals.
- Apply, **not in source**: through the ASHA worker or the nearest government health centre. Documents, **not in source**: Aadhaar card, MCP card, bank passbook.

### Disability and older people's aids

**ADIP: aids and appliances for people with disabilities**
- Benefit: up to ₹15,000 for an aid, once in 3 years; up to ₹30,000 for a high-end artificial limb; up to ₹50,000 for a motorised tricycle or wheelchair, once in 5 years. It's an aid, not cash: leave it out of totals.
- Rules: `disability_pct gte 40`, and monthly family income up to ₹30,000 (`annual_family_income_inr lte 360000`). Up to ₹22,500 a month (₹2,70,000 a year) the aid is fully paid; from ₹22,501 to ₹30,000, half is paid.
- A motorised tricycle or wheelchair needs 80% disability ([ALIMCO FAQ, undated](https://alimco.in/content/5231_1_FAQ)).
- Show only if has_disability.
- Documents: UDID card or enrolment number, disability certificate, Aadhaar card, income certificate.
- Apply: adip.depwd.gov.in or an ALIMCO centre. Helpline 1800-180-5129.
- Source: [Disability department, updated 10 Nov 2026](https://depwd.gov.in/en/adip-scheme/).

**VAYOSHRI: Rashtriya Vayoshri Yojana**
- Benefit: free aids for age-related difficulties, such as trouble walking, seeing, hearing or chewing. Show no amount.
- Rules: `age gte 60`; `has_age_related_difficulty eq true`; and either BPL or income up to ₹15,000 a month.
- Show only if age is 60 or more. The page says "senior citizens"; 60 is the usual meaning, **not in source**.
- Documents: Aadhaar card, income certificate.
- Apply: an ALIMCO centre or the district social welfare officer. Helpline 1800-180-5129.
- Sources: [PIB, 27 July 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2290067&reg=48&lang=2); [ALIMCO FAQ](https://alimco.in/content/5231_1_FAQ) (documents).

### Workers, jobs and skills

**ESHRAM: e-Shram registration**
- Benefit: a free registration number that links workers to other schemes. The portal's own FAQ says there is no cash benefit, so the card must not suggest money.
- Rules: `age gte 16`, `is_unorganised_worker eq true`, `is_epfo_esic_member eq false`, `is_income_tax_payer eq false`.
- The portal FAQ says 16 to 59; the newer PIB release says 16 and above. Use the PIB rule.
- Show only if is_unorganised_worker.
- Documents: Aadhaar card, and a mobile number linked to Aadhaar. Without one, go to a Common Service Centre.
- Apply: eshram.gov.in or a Common Service Centre.
- Sources: [PIB, 25 Aug 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2303053&reg=48&lang=2); [e-Shram FAQ](https://eshram.gov.in/faqs).

**PMSYM: PM Shram Yogi Maandhan**
- Benefit: at least ₹3,000 a month from age 60. The person pays ₹55 to ₹200 a month until then and the government pays the same. Leave it out of totals.
- Rules: `age between 18 and 40`, `is_unorganised_worker eq true`, `monthly_income_inr lte 15000`, `is_epfo_esic_member eq false`, `is_income_tax_payer eq false`. NPS members are also excluded.
- Show only if is_unorganised_worker.
- Documents: Aadhaar card, bank passbook, mobile number.
- Apply: a Common Service Centre or maandhan.in.
- Sources: [PIB, 3 Aug 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2293891&reg=48&lang=2); [PIB, 31 Oct 2026](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2330727&lang=1&reg=3); [Labour Ministry leaflet](https://www.labour.gov.in/static/uploads/2025/06/2e7e01b90e6358cb82f396615fc87a94.pdf) (documents).

**PMVBRY: PM Viksit Bharat Rozgar Yojana, Part A**
- Benefit: one month's EPF wage, up to ₹15,000, once. The first part comes after 6 months in the job; the second after 12 months and a financial literacy course. Part of it goes into a savings instrument.
- Rules: `is_first_formal_job eq true` (first time registered with EPFO), `monthly_wage_inr lte 100000`, job started between 1 August 2025 and 31 July 2027.
- Show only if is_first_formal_job. Use "up to", and leave it out of totals.
- Apply: there is no form for the worker. They create a UAN with face authentication in the UMANG app, and the employer registers.
- Documents: Aadhaar card. **Not in source**: bank passbook for an Aadhaar-linked account.
- Sources: [PIB, 1 Aug 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2292862&reg=48&lang=1); [PIB, 18 Aug 2025](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2157513&reg=3&lang=2) (UAN and portals).

**PMKVY: PM Kaushal Vikas Yojana 4.0**
- Benefit: short skill training with a certificate. The scheme's own site calls it free. Show no amount.
- Set to "verify", for two reasons. The Cabinet approval found covers only up to 2025-26, although [PIB on 24 Dec 2026](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2354566&reg=48&lang=2) reports people trained up to 11 Dec 2026. Official pages also differ on age: 15 to 45 in the [scheme guidelines](https://www.msde.gov.in/static/uploads/2024/04/PMKVY-4.0-Guidelines.pdf), 15 to 59 in [PIB, 7 Feb 2025](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2100847&reg=48&lang=2).
- Status note: "Training was still running in December 2026. Ask the training centre about open batches and the age limit."
- Rules: `age between 15 and 45`, the narrower range. Show only if wants_skill_training.
- Documents: Aadhaar card, and a mobile number linked to it.
- Apply: Skill India Digital Hub, skillindiadigital.gov.in ([scheme FAQ, undated](https://www.pmkvyofficial.org/faq)).

### Home

**SURYAGHAR: PM Surya Ghar Muft Bijli Yojana**
- **Set to "verify": households can't apply on the national portal now.** The ministry paused new applications because the target of 1 crore was reached ([PIB, 18 Dec 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2351419&V=8&reg=48&lang=2)). It will announce new slots on the portal. [Mercom, 22 Dec 2026](https://mercomindia.com/pm-surya-ghar-revises-timelines-portal-to-reopen-on-january-4-2027), a news site, says it reopens on 4 January 2027; no official page was found for that date. Status note: "New applications are paused. Watch pmsuryaghar.gov.in for new slots."
- Benefit: subsidy for rooftop solar. ₹30,000 for 1 kW, ₹60,000 for 2 kW, ₹78,000 for 3 kW or more. It's paid after the system is installed and checked, so show "up to ₹78,000" and leave it out of totals.
- Higher rates, up to ₹85,800, in Uttarakhand, Himachal Pradesh, Jammu and Kashmir, Ladakh, the North East with Sikkim, Andaman and Nicobar, and Lakshadweep.
- Rules: `owns_house_roof eq true`, `has_electricity_connection eq true`. The system must be connected to the grid and use Indian-made panels.
- Show only if wants_rooftop_solar: the person mentions solar or their electricity bill.
- Documents: electricity bill with the consumer number, bank passbook or cancelled cheque.
- Apply, when it reopens: pmsuryaghar.gov.in. Choose a vendor registered there.
- Sources: [Renewable energy ministry guidelines](https://mnre.gov.in/static/uploads/2025/08/f20f6d61628866e66b612810b49abd78.pdf) (rates, conditions; systems must be installed by 31 March 2027); [PIB, 13 March 2025](https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID=2111106&reg=48&lang=2) (amounts). 

### Students

Both are open now on the National Scholarship Portal. **It lists 31 December 2026 as the last date for students**, so the card should say "Apply by 31 December 2026". From 1 January 2027 the card should say that applications have closed, not that the scheme has ended.

| | PRAGATI | SAKSHAM |
|---|---|---|
| Who | Girls, up to two per family | Students with 40% disability or more |
| Rules | `gender eq female` | `disability_pct gte 40` |
| Show only if | gender is female | has_disability |

- Rules for both: `annual_family_income_inr lt 800000`, `course_level in ug, diploma`, `is_aicte_approved_course eq true`, `is_first_year eq true`. A student who joined straight into the second year (lateral entry) also counts.
- Benefit: ₹50,000 a year, for up to 4 years of a degree or 3 years of a diploma.
- Neither can be taken with another central, state or AICTE scholarship. Put them in one exclusive group with the other student scholarships, so a total counts only the largest, and say so on the card.
- Documents: Class 10 marksheet, Class 12 marksheet (degree), admission proof from the college, family income certificate, Aadhaar card, and an Aadhaar-linked bank account. For SAKSHAM, add the disability certificate (**not in source**).
- Apply: scholarships.gov.in.
- Sources: [National Scholarship Portal list](https://scholarships.gov.in/All-Scholarships) (open for 2026-27, dates); [Pragati FAQ](https://scholarships.gov.in/public/schemeGuidelines/AICTE/AICTE_2010_F.pdf) and [Saksham FAQ](https://scholarships.gov.in/public/schemeGuidelines/AICTE/AICTE_2013_F.pdf) (rules and amount; both are older documents still published on the portal).

## 3. Code behaviour to add

1. **"Show only if".** Add an optional `show_if` list to a scheme. `rules.match()` leaves the scheme out unless at least one condition is true for this person. A missing fact counts as not true.
2. **New facts.** The rules above use: `on_ayushman_list`, `is_bpl`, `is_widow`, `has_disability`, `disability_pct`, `family_breadwinner_died`, `breadwinner_age`, `is_pregnant_or_new_mother`, `has_age_related_difficulty`, `is_unorganised_worker`, `is_epfo_esic_member`, `monthly_income_inr`, `is_first_formal_job`, `monthly_wage_inr`, `wants_skill_training`, `wants_rooftop_solar`, `owns_house_roof`, `has_electricity_connection`, `is_aicte_approved_course`, `is_first_year`, and one for the job's start date.
   - Give each a plain label in `FACT_LABELS`, and add the numbers to `NUMERIC_FACTS`, so a number the person never said isn't saved.
   - `collect_profile` must list every fact that `show_if` uses, or the model can't fill it in.
   - A `disability_pct` above 0 means `has_disability` is true.
3. **A person speaking for someone else.** "My mother is a widow" must not mark the speaker as a widow. "I am not disabled" must not set `has_disability`.
4. **PMMVY, already in the app.** Today it shows as available to any woman aged 19 or more. Add the rule `is_pregnant_or_new_mother eq true` and the same `show_if`.
5. **Amounts.** Work them out in `benefits.py`, never in the model.
6. **Languages.** Every name, summary, rule label, note and explanation needs English, Telugu and Hindi. The app's translations haven't been checked by a native speaker; keep saying so.
7. **NMMS, already in the app.** Its note says applications closed on 15 November 2026. That is the date in [PIB, 31 Oct 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2330936), but the scholarship portal still lists 31 December for students while school verification closed on 30 November. Keep "verify", with this note: "The announced last date was 15 November 2026, and school verification closed on 30 November. Ask your school before applying."

## 4. People from states we don't cover

The app has state schemes only for Telangana, Andhra Pradesh and Maharashtra.

1. Recognise all 28 states and 8 Union Territories in English, Telugu and Hindi, plus short forms such as UP, MP, TN, WB and J&K. Today only the three covered states are read from the person's own words.
2. If the person's state has no state schemes in `schemes.json`, show this once above the cards and in the spoken answer: **"We checked only national schemes for {state}. Your state may have its own schemes too. You can look for them on myscheme.gov.in."**
3. Work out the covered states from `schemes.json`, so the message goes away by itself when a state is added.
4. Link to https://www.myscheme.gov.in/find-scheme, the government's scheme search.
5. Never show another state's scheme, and never say that the state has no schemes.

## 5. Tests that prove it works

No test may call Gemini or open a web page.

| Person | Expected |
|---|---|
| Woman, 72, Kerala, BPL | VAYVANDANA eligible; PENSION_OLDAGE ₹200 a month; national-only message names Kerala |
| Man, 81, Bihar, BPL | PENSION_OLDAGE ₹500 a month |
| Widow, 45, Tamil Nadu, BPL | PENSION_WIDOW ₹300 a month; FAMILY_BENEFIT asks whether the family's main earner died |
| Widow, 35, BPL | PENSION_WIDOW not eligible: the minimum age is 40 |
| Man, 30, 50% disability, family income ₹3 lakh, BPL | ADIP eligible, half paid; PENSION_DISABILITY ₹375, shown as "check first" |
| Same man with 30% disability | Both not eligible |
| Pregnant woman, village, Uttar Pradesh, general, not BPL | JSY ₹1,400 |
| Pregnant woman, town, Karnataka, general, not BPL | JSY not eligible |
| Pregnant woman, village, Karnataka, SC | JSY ₹700 |
| Construction worker, 28, ₹12,000 a month, no EPFO, no income tax | ESHRAM and PMSYM eligible |
| Same worker aged 45 | ESHRAM eligible; PMSYM not eligible |
| Girl, first-year engineering (AICTE), Gujarat, income ₹5 lakh | PRAGATI ₹50,000 a year |
| Same girl, income ₹8 lakh | PRAGATI not eligible |
| Man, 40, asks only about a house | No widow, disability, pregnancy, solar or worker cards |
| Woman, 65, not pregnant | No PMMVY and no JSY card |

Also test that:
- "My mother is a widow" and "I am not disabled" set nothing about the speaker.
- Insurance cover, pensions, JSY, aids, solar and PMVBRY are never in the total.
- PRAGATI and SAKSHAM show "closed" wording from 1 January 2027.
- The national-only message appears for a person from Kerala in all three languages, and never for Telangana, Andhra Pradesh or Maharashtra.
- Every new scheme has a benefit, an explanation and an official source in all three languages.
- The three sample stories give the same results as before.

## 6. Left out on purpose

- **Free ration (NFSA):** each state chooses the families, so the app can't check who qualifies. A person with the card already gets it.
- **Niramaya health insurance:** the official page found was last updated in January 2025 and gives no fee.
- **Apprenticeships (NAPS):** the government's part, up to ₹1,500 a month, is confirmed, but the full stipend and entry rules weren't.
- **Senior Citizens Savings Scheme:** the 8.2% rate is confirmed, but it's a savings account rather than help, and the deposit limit wasn't confirmed.
