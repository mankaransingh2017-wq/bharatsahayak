# Application steps for the three sample stories: check and corrections

Checked on 27 December 2026 against `apply_steps.json` and `schemes.json` in version .24.

**How it was checked:** the official sites couldn't be opened directly from here. Every page was read through a tool that summarises it, and some were stored copies. Pages marked "no" below couldn't be read at all.

## Fix before the demo

### 1. PMEGP: new applications appear to be paused (Lakshmi's main scheme)

- The application portal is now **https://pmegp.msme.gov.in/** ([PIB, 2 Oct 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2318369&reg=48&lang=2)). The app still links to the old KVIC portal.
- Three non-government sources say new applications can't be sent now. [Subsidy Setu](https://subsidysetu.com/blog/pmegp-2026-status-eligibility-documents) quotes the portal, last checked on 5 December: "Fresh application submission under PMEGP is presently unavailable." The others are [Yojana Mitra, 13 Dec 2026](https://yojanamitra.co/blog/pmegp-application-status-check) and an [Amar Ujala report, 30 Nov 2026](https://www.newsminimalist.com/articles/pmegp-20-portal-closure-stalls-youth-business-dreams-in-una-a7654a86).
- No government page found confirms the pause, and the portal itself couldn't be read. PIB on 24 December describes the scheme but doesn't say whether applications are open.
- **Do first:** open https://pmegp.msme.gov.in/ and look for that notice.
- **If the notice is there, or the page can't be checked:**
  - In `schemes.json`, set PMEGP's `status` to `verify`, and `status_note` to "The portal is not taking new applications now, as reported in December 2026. Ask the DIC office when it reopens."
  - Lakshmi's report then shows MUDRA and CGTMSE under "You can apply now", and PMEGP under "Check first" with MUDRA as the alternative. The "₹1,40,000" total goes away, because the app adds up only what can be applied for now. This was tried on .24.
  - 9 of the 107 tests expect PMEGP to be available and need their expected results updated. No test should be deleted.
  - `docs/DEMO_SCRIPT.md` and `docs/WRITEUP.md` say she can apply for PMEGP now, so they need the same change. PMEGP won't have the "Help me apply" button; use MUDRA for the letter demo.
- **Either way:** change PMEGP's `apply_url` to https://pmegp.msme.gov.in/. Helpdesk: 022-26712087, support-pmegp@msme.gov.in ([portal help page](https://pmegp.msme.gov.in/Home/HelpDesk)).

### 2. MahaDBT: wrong portal for this year (the student's two schemes)

- MahaDBT's own home page says applications for 2026-27, new and renewal, go only through **https://mahadbt2.maharashtra.gov.in/** ([notice](https://mahadbt.maharashtra.gov.in/home/index)). The old portal is for earlier years, until 31 December 2026.
- Change `apply_url` for MH_MAHADBT, MH_RCSM_EBC and MH_GIRLSFEE. The app links all three to the old portal.
- First step for MH_MAHADBT and MH_RCSM_EBC: "Open the MahaDBT 2.0 portal, mahadbt2.maharashtra.gov.in, and register with your Aadhaar and an OTP. Create a username and password."
- Keep `partly_confirmed`: the profile and "suggested schemes" steps come from a 2023 guide to the old portal. No official last date for 2026-27 was found.
- For MH_RCSM_EBC, the [official scheme page](https://mahadbt.maharashtra.gov.in/SchemeData/SchemeData?str=E9DDFA703C38E51A4CECAB91C2B36920) (from 2022-23) also lists a family declaration that it's for the first two children, an attendance certificate, and a gap certificate if there was a gap in studies. Add these to `also_ask_about`.

### 3. MUDRA: link to Jan Samarth

- [SIDBI](https://www.sidbi.in/blog/how-to-apply-for-pm-mudra-loan-online), updated 23 Dec 2026, says to apply on **https://www.jansamarth.in/**, on the lender's own site, or at a branch. [SBI](https://sbi.bank.in/web/business/sme/sme-government-schemes/pmmy) says the same, and that Udyami Mitra is opened by bank branches with a login. [MUDRA's own page](https://www.mudra.org.in/) (undated copy) still names Udyami Mitra.
- Change `apply_url` to https://www.jansamarth.in/. New `warning`: "MUDRA has no agents or middlemen. Don't pay anyone who offers to arrange this loan." That is on MUDRA's own page.
- Add to the loan-size step: "Tarun Plus, above ₹10 lakh, is only for people who have repaid a Tarun loan."

### 4. PM-KISAN: Farmer ID

- [PIB, 10 March 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2237740&reg=3&lang=2): a Farmer ID is **mandatory for new registrations in 19 states**. The page doesn't name them.
- Maharashtra, the farmer's state, has asked for a Farmer ID for farm schemes since 15 April 2025 ([Free Press Journal](https://www.freepressjournal.in/mumbai/maharashtra-makes-farmer-id-mandatory-for-agricultural-scheme-benefits-from-april-15)). No official page found names it among the 19.
- Add as the first step: "Get your Farmer ID first if your state asks for it. 19 states need it for new registrations. Ask your agriculture office or a Common Service Centre."

### 5. Kisan Credit Card: simpler official route

- [PIB, March 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/mar/doc2026311819801.pdf): there is a one-page form on bank websites and on pmkisan.gov.in. Common Service Centres can fill it in and send it to the bank.
- Add the step: "If you get PM-KISAN, ask for the one-page form. The bank already has your basic details. A Common Service Centre can help you send it."
- Replace "Security papers, for larger limits" with "Security papers, only for loans above ₹2 lakh". Loans up to ₹2 lakh have needed no collateral since 1 January 2025.
- Add this PIB link to its sources.

### 6. PM Vidyalaxmi: small changes

- Add: "Choose up to three banks." Files must be PDF or JPEG, at most 200 KB each ([portal FAQ](https://pmvidyalaxmi.co.in/PublicFaq.aspx)).
- Add the income certificate to `also_ask_about`; it's needed for the interest help.
- Add the portal FAQ to its sources. It's better than the bank page used now.

## Checked, no change needed

- **CGTMSE:** its own site says it deals only with banks and lenders and has no agents. Helpline 1800-222-659. The advice to ask the bank for "CGTMSE cover" follows from this; it isn't a quoted step.
- **PM-KISAN's other steps:** registration by portal, app or service centre, the three kinds of e-KYC, Aadhaar-linked bank account and land records all match [PIB, June 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jun/doc2026620898101.pdf).
- **Soil Health Card:** "not confirmed" is right. Official pages say trained staff collect the samples, but not how a farmer asks for a test, or whether there is a charge.

## Which pages could be read

| Scheme | Steps | Office | Link to apply |
|---|---|---|---|
| PMEGP | Partly: an Uttar Pradesh government PDF describes the old portal | Yes | New address confirmed by PIB; page itself: no |
| MUDRA | Yes, SIDBI and SBI | Yes | Page itself: no |
| CGTMSE | Yes | Yes | Yes |
| PM Vidyalaxmi | Yes, portal FAQ | Bank: yes. College office: not in the sources | Home page: no; its FAQ page: yes |
| MH_MAHADBT, MH_RCSM_EBC | Partly | College scholarship office: from a college notice | New address confirmed by MahaDBT; page itself: no |
| PM-KISAN | Yes | Service centre: yes. Agriculture office: not in the sources | Yes |
| KCC | Yes | Yes | myScheme page: yes |
| SHC | No | Not confirmed | Not opened |

## Outside the sample stories

**SURYAGHAR** (rooftop solar): new applications on the national portal are paused, confirmed by [PIB, 18 Dec 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2351419&V=8&reg=48&lang=2). Set it to `verify`. `NATIONAL_SCHEMES.md` is updated. In `apply_steps.json`, add the warning "New applications are paused. Watch pmsuryaghar.gov.in for new slots."
