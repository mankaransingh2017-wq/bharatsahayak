# BharatSahayak: from "which scheme can help me?" to a checked plan, in your language

*Draft writeup for the Gemini 4 Sprints submission. About 1,150 words (Kaggle limit was 1,500 in Bangalore). Replace the links before posting.*

**Live app:** YOUR-SERVICE-URL · **Code:** YOUR-REPO-URL · **Video:** YOUR-VIDEO-LINK

## The problem

India has hundreds of central and state schemes for small businesses, farmers, students and families. Many people who qualify never apply. They don't know which schemes exist or whether they qualify, most scheme pages are in English, and some schemes end without much notice.

Lakshmi lives in a village in Nirmal district, Telangana. She wants to start a pickle business: a ₹4 lakh project with ₹1 lakh of her own money. She speaks Telugu. A search gives her dozens of pages. A general chatbot may tell her to apply for a food-processing scheme whose term ended in September 2026, or for a scheme meant only for SC/ST entrepreneurs.

## What we built

BharatSahayak is a web app that works on a phone. Lakshmi can speak or type in Telugu, Hindi or English. It:

- asks only for the facts it still needs;
- checks her against the real rules of 52 central and state schemes;
- checks each scheme's official source on the day;
- builds her document checklist;
- answers in her language.

The answer is a set of cards:
- **Verified:** she can apply now.
- **Check first:** the scheme has ended or is unclear, so we suggest a working alternative.
- **Needs info:** we name the missing fact in plain words.
- **Not eligible:** with the reason.

Every card links to the official page that was actually opened. It also has a "How I decided" panel that shows each rule as passed, failed or unknown.

For Lakshmi, the app finds two schemes she can apply for now: MUDRA (for the ₹3 lakh loan she needs, via Jan Samarth) and CGTMSE loan guarantee. It flags PMFME because its extended term ended in September 2026, and flags PMEGP because its new portal (`pmegp.msme.gov.in`) has paused fresh applications pending revised guidelines—suggesting MUDRA instead of sending her to a closed or paused scheme. It rules out Stand-Up India and two Telangana schemes, with reasons. When an online portal doesn't open, it says so and names the bank branch or district office to visit.

## How it works

The app is one Cloud Run service with a FastAPI backend and Google ADK agents:

- **Main agent:** talks to the user and decides what to ask.
- **Eligibility agent:** saves the facts and runs a deterministic rules engine.
- **Verifier agent:** checks end dates and opens official pages.
- **Document agent:** builds the checklist and ticks off a document from a photo.

The main agent always runs the eligibility agent first. The verifier and the document agent then run at the same time. The page streams each agent's progress live, so the user sees the work as it happens.

### Design choice 1: the model never decides eligibility

Eligibility rules live in `schemes.json` as data: fields, operators and values, such as "project cost up to ₹10 lakh" or "food processing unit". Python checks them. Gemini's job is to understand the person and pull out the facts, including from Telugu or Hindi. It also asks for anything missing and explains the result.

This makes every answer explainable and testable. We have tests showing that a general-category user is never told to get a caste certificate. Another test shows that a pickle business is treated as food processing whatever words the user chose.

### Design choice 2: check the source today

A scheme list goes stale. For each scheme the user qualifies for, the verifier does three things:
- it compares the end date and status with today's date;
- it opens the official page, from an allow-list of government domains, and checks that the scheme is named on it;
- it checks that the apply page opens.

If the main official site is down, which happened during our testing, it tries backup official pages such as the PIB release. The card then says which page was opened. We treat a dated press release as proof that a scheme exists, not that it is open today. Only the status and end-date check decides that.

### Design choice 3: the list is built from tool results, not written from memory

In early tests the model left out groups, mixed up links and translated only part of the report. Now the scheme list, links, documents and disclaimer are built in code from the tools' saved results, with fixed Telugu, Hindi and English wording. One Gemini call translates the free-text reasons, and the results are cached. Gemini still writes the part that needs language skill: a short introduction, questions for missing facts, and three next steps. Those steps may only name schemes the person can apply for now.

### Gemini models, and staying up on a free key

The replies are written by **Gemini 3.5 Flash-Lite**. A second Flash-Lite model shares the load when the first reaches its per-minute limit.

We wanted Gemini 4 for the main agent, but on our free key it took 20 to 90 seconds per answer and allows only 20 requests a day per model, which is too slow and too few for a live chat. So Gemini 4 has a job that keeps nobody waiting: after each report, it makes one background call to check the report against the person's words, the saved facts, the rules engine's output and the documents list. The page shows "Second check by gemini-4-helium: no problems found in this report" under that report, or lists what it found.

Other reliability work:
- numbers the person never said are not saved, and facts they stated are kept, checked in code against their own words;
- every call has a time limit;
- a hung call is dropped and retried;
- calls are paced under each model's quota, and the app waits as long as Google suggests after a rate limit;
- if the model is busy at the last step, the real results are still shown;
- a daily cap protects the key during public judging.

### Voice, photos and privacy

Gemini transcribes speech in all three languages, and Gemini text-to-speech reads the answer aloud. For a document photo, Gemini returns only the type of document, such as "PAN card". The photo stays in memory and is never stored. ID numbers and names are not read. The key lives in Secret Manager.

## Prepared before, built during the sprint

We prepared the scheme data, rules engine, agents, page and tests before the event, and tested them with a free key. Before the event we also built the Hindi farmer story in Antigravity: its agent added the third story, its link and a test from a written prompt, changing only two files, and the full test suite passed. Testing that story led to fixes made outside Antigravity: facts the person states are kept, and translations retry on a second model. During the sprint we _[fill in: what was built on 28 Dec]_ and deployed to Cloud Run.

## What we learned

- **Keep facts and decisions in code, and give language to the model.** This removed almost every wrong answer we saw.
- **Free-tier limits shape the design.** Fewer calls per turn mattered more than faster calls. We cut a full turn from about 11 model calls to about 6, and the replies got faster and more reliable.
- **Government sites are often slow or down.** Backup official sources and honest "could not open just now" messages are better than silent failures.

## What's next

- More states and schemes, with hand-checked rules. Today 10 of 52 are hand-checked, and the app marks the rest as drafts.
- Reading income or category from a certificate photo, with the user's confirmation.
- A mode for the operators at Common Service Centres, who help many people a day.

*BharatSahayak gives guidance, not approvals. Users should confirm every scheme at the official website or office.*
