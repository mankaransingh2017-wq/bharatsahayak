# BharatSahayak

**Find the government schemes you really qualify for, checked against official sources, in Telugu, Hindi or English.**

**Live app:** https://YOUR-SERVICE-URL.run.app (filled in after deploying)  
**Demo video:** YOUR-VIDEO-LINK  
**Open a sample story directly:** add `#try=lakshmi` or `#try=student` to the live link

![Architecture](docs/architecture.png)

## The problem

Many people who qualify for government schemes never apply. They don't know which schemes exist or whether they qualify. Most scheme pages are in English, and some schemes have quietly ended. A chatbot that guesses makes this worse: it can tell someone to apply for a scheme they don't qualify for, or for one that closed last year.

## What BharatSahayak does

You describe your situation by voice or text, for example "I want to start a pickle business in Nirmal with ₹1 lakh of my own". BharatSahayak then:

1. **Asks only for the facts it is missing**, at most two at a time.
2. **Checks every scheme's rules in code.** It covers 52 central and state schemes for Telangana, Andhra Pradesh and Maharashtra. The model never decides eligibility.
3. **Checks the official source today.** It checks end dates and status, and opens each scheme's official page. A scheme whose term has ended is labelled "Check first" and gets an alternative you also qualify for.
4. **Builds your document checklist**, leaving out documents that don't apply to you. A photo of a document ticks it off. Only the document type is read; numbers and names are not read, and the photo is not stored.
5. **Answers in the language you pick** (Telugu, Hindi or English; more Indian languages are added once they pass a whole-chat test), with:
   - cards (Verified, Check first, Needs info, Not eligible) with official links, each saying in plain words what the scheme is and what it gives: the kind of money (a grant, yearly money, a loan to repay, insurance cover, fees paid) and, where the official source gives a figure, the amount worked out in code for this person ("about ₹1,40,000: 35% of your ₹4 lakh project");
   - a total of the money you keep from schemes you can apply for now, only where adding up is honest (no loans, no schemes that can't be taken together);
   - a "How I decided" panel for every rule;
   - voice playback;
   - print and WhatsApp sharing.

## How it works

Everything runs in one Cloud Run service.

| Part | What it does |
|---|---|
| **Main agent** (Google ADK) | Talks to the user and asks for missing facts. Calls the helpers in order: the eligibility agent first, then the verifier and document agents together. Writes a short introduction, questions and next steps. |
| **Eligibility agent** | `collect_profile()` saves the facts and runs the rules engine. A food business such as pickles is always matched as food processing. |
| **Verifier agent** | `verify_matched_schemes()` checks end dates and opens each official page. Pages must be on allow-listed `.gov.in` domains, with backup official pages. It also checks that the apply page opens. |
| **Document agent** | `checklist_for_matches()` builds the checklist. `record_document()` ticks off a document shown by photo. |
| **Rules engine** | `bharat_sahayak/rules.py` and `schemes.json`. Rules are data. Each result lists every rule as passed, failed or unknown. |
| **Report** | `report.py` and `render.py` build the cards and the scheme list from the tools' results, with fixed Telugu, Hindi and English wording. Nothing in the list comes from the model's memory. |
| **Second check** | Gemini 4 reads the person's words, the saved facts, the rules engine's output, the documents list and the finished report, and looks for problems. It runs in the background, once per report. The page shows the result under that report when it arrives and never waits for it. |

### Gemini models

| Use | Model |
|---|---|
| Replies, helpers, translating reasons | `gemini-3.5-flash-lite`. `gemini-3.1-flash-lite` takes over when it reaches its per-minute limit. |
| Second check of each report | Gemini 4 (`gemini-4-helium`), one background call per report. It never delays the reply. |
| Main agent (optional) | With `GEMINI4=live`, Gemini 4 is tried for the replies when it answers within 12 seconds. It is off by default: on a free key Gemini 4 is slow and allows only 20 requests a day per model. |
| Voice in, document type from a photo | `gemini-3.5-flash-lite` |
| Voice out | `gemini-3.8-flash-tts`, with the browser's own voice as a fallback |

### Reliability

- Every model call has a time limit. A call that hangs is dropped and retried, and a busy model falls back to the next one.
- Calls are paced under each model's per-minute quota. After a rate limit, the app waits as long as Google suggests.
- If Gemini is busy for the last step, the real results are still shown.
- A daily cap (`DAILY_REQUEST_LIMIT`, default 400) protects the key during public judging.
- The code also checks the model: numbers the person never said are not saved, facts they stated are kept, and a reply that asks for an ID number has that sentence removed.
- `GEMINI4=off|review|live` switches Gemini 4 use, so tests and rehearsals don't use up its 20 free requests a day.
- 107 automated tests run with no key and no network. They cover rules, cards, languages, agent order, pacing, fallbacks and the server.

## Google tools used

- Google ADK
- Gemini API: text, audio, vision and text-to-speech
- Google Cloud Run
- Cloud Build
- Artifact Registry
- Secret Manager

Built for the Gemini 4 Sprints; the code runs as-is in Antigravity or any Python 3.12 setup.

## Run locally

Needs Python 3.12 and a Gemini API key from Google AI Studio.

```bash
uv venv --python 3.12 && source .venv/bin/activate     # or: python3.12 -m venv .venv
pip install -r requirements.txt
cp .env.example .env            # then put your key in .env (never commit it)
pytest -q tests                 # 107 tests, no key or network needed
python checks/repeat_test.py    # optional: runs the three sample stories 3 times each with your key and checks the results
python checks/language_test.py ta kn   # optional: whole chats in each language, results checked in code
uvicorn server:app --port 8080  # open http://localhost:8080
```

## Deploy to Cloud Run

```bash
gcloud auth login
bash deploy.sh YOUR-PROJECT-ID
```

`deploy.sh` does the following:
- turns on the APIs the app needs;
- stores the key from `.env` in Secret Manager (it is never printed or built into the image);
- deploys to `asia-south1` with one warm instance;
- prints the live URL and checks `/healthz`.

It uses one instance because chats are kept in memory.

## Project layout

```
server.py                    FastAPI: page, streaming chat, voice, photo, review, health
bharat_sahayak/agent.py      ADK agents, model fallback, pacing, reply language
bharat_sahayak/tools.py      Tools: profile, matching, verification, checklist
bharat_sahayak/rules.py      Rules engine
bharat_sahayak/report.py     Cards from tool results
bharat_sahayak/render.py     Scheme list in Telugu, Hindi and English
bharat_sahayak/review.py     Background Gemini 4 second check
bharat_sahayak/schemes.json  52 schemes: rules, documents, dates, official sources
static/index.html            The web page
static/look.css              The look: layout, colours, stamps; fonts are in static/fonts (SIL Open Font License)
tests/                       Automated tests
docs/                        Architecture diagram, writeup, demo video script
```

## Prepared before the event / Built in Antigravity and during the sprint

To be open with the judges about what was done when:

**Prepared before the event (16 to 27 Dec 2026):** the idea and pitch, the scheme data (`schemes.json`), the rules engine, the ADK agents and tools, the web page, the tests, the deploy script and these docs. It was tested locally with a free Gemini API key.

**Built in Antigravity before the event (27 Dec 2026):** the Hindi farmer story (a farmer in Nashik, Maharashtra). A team member gave Antigravity's agent a written prompt; the agent planned the change, then added the third story button, the `#try=farmer` link and a rules test, changing only `static/index.html` and `tests/test_rules.py`. Only those two files changed, and the full test suite passed.

**Fixes found by testing the farmer story (27 Dec, outside Antigravity):** facts the person plainly states, such as "no one at home has a government job or pension", are read back from their own words if the model leaves them out; translations retry on the second Flash-Lite model; fixed Hindi and Telugu text for the sample stories' scheme details (written with AI help, not yet checked by a native speaker); a photo message keeps the chat's language.

**During the sprint (28 Dec):** _to fill in: the Cloud Run deploy, changes from mentor feedback, and the demo video._

## My schemes, What's new and login

The app opens on the login screen, with the language choice on it, and the main page shows after login. `ACCOUNT_FEATURES=none` switches login, history and news off, and the page opens straight on the chat.

- **My schemes** lists the schemes the person qualified for in past checks, and a tick-list of documents they have. Ticks carry into new checks. With the demo login or as a guest, it stays in that browser. Only scheme ids, dates, state and ticks are kept, never the person's words, income, ID numbers or files.
- **What's new** shows scheme news from `bharat_sahayak/news.json`, written by hand from official pages. Each item links to its official source, and past last dates drop off by themselves. It is not a live feed. The Telugu and Hindi text was written with AI help and not yet checked by a native speaker.
- **Login** is a demo by default: it shows its own code, sends no SMS and says so on the page. People stay logged in until they tap Log out. "Continue as guest" skips it (`GUEST_LINK=off` removes that link), and `#try=` links open their sample story without login. `LOGIN_MODE=sms` uses Firebase phone sign-in and keeps the same small record in Firestore. Setup is in [docs/LOGIN_SETUP.md](docs/LOGIN_SETUP.md).
- **DigiLocker** is a plain link. Fetching documents from it needs approval for a registered organisation.

## Languages

People pick their language at the top of the page. The pick decides the reply, the cards, the documents list, the page's words and voice input; typing in English letters keeps it, and writing in the script of another offered language switches to that language. Telugu, Hindi and English have hand-written screen text. Another language (Tamil, Kannada, Marathi, Bengali and others are prepared) is offered only after it passes `checks/language_test.py`, which runs whole chats in that language, including short openers like "I need help with a house", and checks every saved fact, every result and the script of every card in code. Its screen words come from a language pack made by `checks/make_language_pack.py`. To offer it, add its code to `LANGUAGES` in `.env` (for example `LANGUAGES=en,hi,te,ta`).

When the app misses a fact in any language, it asks for it; it never fills it with a guess. Numbers must be ones the person said, in digits or in number words.

## Limits

- It covers 52 schemes: central schemes plus Telangana, Andhra Pradesh and Maharashtra. 10 have hand-checked rules. The app marks the rest as draft summaries.
- Some official sites are slow or offline at times. The app then says so and shows the last-checked date or a backup official page.
- Screen text in languages other than English, and scheme text in all languages, was written with AI help and has not yet been checked by native speakers.
- This is guidance, not an approval. Always confirm at the official website or office.
