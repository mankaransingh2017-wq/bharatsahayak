# Demo video script (3 minutes)

Record the screen of the **live Cloud Run URL** on a phone-sized browser window (Chrome DevTools, iPhone 12 size), with your voice over it. Do one full practice run first, so official pages and Gemini are warm. Keep the second check's result if it shows up; if it doesn't, carry on without it.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:15 | Login screen: pick a language, type a made-up number, enter the demo code shown, tap **Log in** | "Millions of Indians qualify for government schemes and never apply. They don't know which ones exist, whether they qualify, or whether a scheme is still open. This is BharatSahayak." |
| 0:15–0:30 | The main page opens: point at the six shops, then open "How it works" at the bottom | "Four Gemini agents built with Google ADK, running on Cloud Run. The rules are checked in code, so the model never guesses who qualifies. And every scheme is checked against its official source today." |
| 0:30–0:45 | Next to "See an example", tap **a pickle business (Telugu)** | "Lakshmi lives in a village in Nirmal, Telangana. She wants to start a pickle business, and she writes in Telugu." |
| 0:45–1:05 | The live progress list fills in | "You can see each agent working. The eligibility agent checks the rules first. Then the verifier opens the official pages while the document agent builds her checklist, both at the same time." |
| 1:05–1:35 | Scroll down the Telugu cards and their stamps | "Everything comes back in Telugu. She can apply for PMEGP now, with an estimated ₹1.4 lakh subsidy, and for MUDRA. PMFME, the food-processing scheme, is flagged: its term ended in September 2026, so we suggest PMEGP instead of sending her to a closed scheme." |
| 1:35–1:50 | Open **How I decided** (in Telugu: నేను ఎలా నిర్ణయించాను) on PMEGP; point at the source link | "Every decision shows the rules it checked, and links to the page we actually opened: here the PIB release. When PMEGP's own portal doesn't open, the card says so and names the district office to visit." |
| 1:50–2:05 | Open Not eligible, then show the documents list | "Schemes she doesn't qualify for are explained, not hidden. Her checklist only has documents that apply to her: no caste certificate for a general-category applicant." |
| 2:05–2:15 | Scroll up to the reply and tap **Listen** (it is in Telugu: వినండి) | (Let a few seconds of the Telugu voice play.) |
| 2:15–2:40 | Tap **New chat** (in Telugu: కొత్త చాట్), then the last example, the student (its name is now in Telugu; the answer comes in English) | "Now an engineering student in Pune, in English. Different situation, same checks: what they can apply for, what still needs a detail, and what does not fit, with reasons." |
| 2:40–2:50 | The "Second check by gemini-4-…" line, if it appeared | "In the background, Gemini 4 double-checks each report against the rules engine, without making anyone wait." |
| 2:50–3:00 | Tap **New chat** to return to the shops | "BharatSahayak: the right schemes, checked today, in your own language. Built with Gemini, Google ADK and Cloud Run." |

## Backup plan

- **Gemini busy or slow:** the list still appears, built from the tool results. Wait 60 seconds before the second story; the app paces itself under the free-tier limit.
- **An official site is down:** the card says so and links the backup official page. This is a feature: point it out.
- **Wi-Fi fails:** play the recording from the practice run.
- **A judge wants to try it:** give them the live link with `#try=lakshmi`, which skips the login screen and opens straight into the sample story.

## Shots to capture for the writeup and social post

1. The login screen and the main page with the six shops, on a phone.
2. The live agent progress list.
3. Lakshmi's cards, with PMFME flagged and PMEGP suggested.
4. "How I decided" opened on one card.
5. The architecture diagram (`docs/architecture.png`).
