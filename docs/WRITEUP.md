# BharatSahayak: the government schemes you really qualify for, in your language

**Subtitle:** Speak or type in Telugu, Hindi or English. Gemini understands you, code checks the rules, and official sources are checked the same day.

**Live app:** https://bharatsahayak-576495991994.asia-south1.run.app · **Code:** https://github.com/mankaransingh2017-wq/bharatsahayak · **Video:** https://youtu.be/BmvA0ufFTl8

**To test it:** open the live app and tap **Continue as guest**. No account is needed. Or open a sample story directly: [Lakshmi's pickle business in Telugu](https://bharatsahayak-576495991994.asia-south1.run.app/#try=lakshmi).

## The problem

India has hundreds of central and state schemes for small businesses, farmers, students and families. Many people who qualify never apply. They don't know which schemes exist or whether they qualify, most scheme pages are in English, and some schemes close or pause without much notice.

Take Lakshmi, our sample user, from a village in Nirmal district, Telangana. She speaks Telugu and wants to start a pickle business: a ₹4 lakh project with ₹1 lakh of her own money. The best-known scheme for her, PMEGP, has paused new applications. Another, PMFME, reached the end of its term in September 2026. A general chatbot could easily send her to either one.

## What it does

BharatSahayak is a web app that works on a phone. It:

- asks only for the facts it still needs;
- checks the person against the rules of 52 central and state schemes;
- checks each matched scheme's official source on the day;
- builds a document checklist;
- reads the income or category from a photo of a certificate, and uses it only after the person taps Yes;
- helps with the application, through a "Help me apply" button on schemes that are open;
- answers in Telugu, Hindi or English, on screen or read aloud.

The answer is a set of cards:

- **Verified:** you can apply now.
- **Check first:** the scheme has ended, paused or is unclear, with a working alternative.
- **Needs info:** the missing fact, in plain words.
- **Not eligible:** with the reason.

Each card has a "How I decided" panel that shows every rule as passed, failed or unknown, and a link to the official page.

For Lakshmi, the app puts the MUDRA loan first, with CGTMSE, a loan guarantee she can ask her bank about. It moves PMEGP and PMFME to "Check first" and says why. It adds up only money she can apply for now, so it shows no total made from a paused subsidy.

## How it works

One Cloud Run service runs a FastAPI backend and four Google ADK agents:

- **Main agent:** talks to the user and asks for missing facts.
- **Eligibility agent:** saves the facts and runs the rules engine.
- **Verifier agent:** checks end dates and opens official pages.
- **Document agent:** builds the checklist.

The eligibility agent runs first. The verifier and document agents then run at the same time, and the page shows each agent's progress live.

![Architecture](architecture.png)

### The model never decides eligibility

The rules are data, such as "project cost up to ₹10 lakh", and Python checks them. Gemini understands the person, pulls out the facts from Telugu, Hindi or English, asks for what's missing and explains the result. Gemini can misread a detail, so the person can correct it in the chat and get a new answer. The rules themselves stay explainable and testable. For example, one test checks that a general-category user is never told to get a caste certificate.

### Sources are checked the same day

For each matched scheme, the verifier compares its end date and status with today's date. It then opens the official page from an allow-list of government domains and checks that the scheme is named on it. If that page is down, it tries an official backup, such as a Press Information Bureau release, and the card says which page was opened.

### The list is built from tool results

In early tests, the model left out groups and mixed up links. Now code builds the scheme list, links and documents from saved tool results. Gemini writes the parts that need language skill: the introduction, the questions and the next steps.

## How we used Gemini

- **Gemini 3.5 Flash-Lite** writes the replies, runs the helper agents, transcribes speech and reads document photos.
- **Gemini 4** makes a second check in the background. It compares the finished report with the person's words, the saved facts and the rules engine's output. In our tests on a free key, Gemini 4 was too slow for live chat and limited to 20 requests a day, so we gave it a job that keeps nobody waiting.
- **Gemini text-to-speech** reads the answer aloud.

Calls have time limits, retries and pacing. If Gemini is busy at the last step, the checked results still appear.

**Privacy:** the app handles document photos in memory and never saves them. Text, voice and photos are sent to the Gemini API to be understood. No account is needed. If someone registers, their details stay only in the server's memory, with the password hashed, and are lost when the app restarts. The Gemini key is kept in Secret Manager.

## How it was built

We started with a real problem: many people never claim schemes they qualify for. We researched the schemes online, checked the official government sources, and studied why people miss out. Before the event, we turned that into a first version with the help of AI coding tools. From 27 December, we used Google Antigravity to build the parts below.

**Built in Google Antigravity:**

- 27 December: the Hindi farmer story. From a written prompt, the agent added the story, its link and a rules test.
- 28 December: the fixes for PMEGP, MUDRA and the MahaDBT scholarship portal, after checking official sources; "Help me apply"; the redesign and login page; the scheme spotlights and citizen tools; and the Cloud Build files.
- 29 December: the certificate photo feature. We tested it with made-up certificates.

**For the submission (29 December):** we deployed to Google Cloud Run in Mumbai, and made a few fixes outside Antigravity: MUDRA's source check, the sample story links, the filter buttons, the login wording, and replies that repeated costs the person never gave. 152 automated tests pass.

## What we learned

- **Keep decisions in code, and give language to the model.** This fixed most of the wrong answers we saw in testing.
- **Scheme facts change quickly.** PMEGP's pause changed our main demo story the day before the event.
- **Government sites are often slow or down.** An honest "could not open just now" is better than a silent failure.

## Limits and what's next

Only 10 of the 52 schemes have hand-checked rules, and the app marks the rest as drafts. The state schemes cover Telangana, Andhra Pradesh and Maharashtra. Next, we want to hand-check the rest, add more states and languages, and build a mode for Common Service Centre operators, who help many people a day.

*BharatSahayak gives guidance, not approval. Please confirm each scheme at its official website or office.*
