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
5. **Answers in your language**, with:
   - cards (Verified, Check first, Needs info, Not eligible) with official links;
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
| **Second check** | Gemini 4 compares the finished report with the rules engine's output in the background. The page shows its verdict when it arrives and never waits for it. |

### Gemini models

| Use | Model |
|---|---|
| Replies, helpers, translating reasons | `gemini-3.5-flash-lite`. `gemini-3.1-flash-lite` takes over when it reaches its per-minute limit. |
| Main agent, when available | Gemini 4: `gemini-4-helium`, then `gemini-4-hydrogen`. A background check tries them every 2 minutes and uses one only if it answers within 12 seconds. On a free key this is rare, so Flash-Lite usually writes the replies. |
| Second check of each report | Gemini 4, in the background |
| Voice in, document type from a photo | `gemini-3.5-flash-lite` |
| Voice out | `gemini-3.8-flash-tts`, with the browser's own voice as a fallback |

### Reliability

- Every model call has a time limit. A call that hangs is dropped and retried, and a busy model falls back to the next one.
- Calls are paced under each model's per-minute quota. After a rate limit, the app waits as long as Google suggests.
- If Gemini is busy for the last step, the real results are still shown.
- A daily cap (`DAILY_REQUEST_LIMIT`, default 400) protects the key during public judging.
- 38 automated tests run with no key and no network. They cover rules, cards, languages, agent order, pacing, fallbacks and the server.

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
pytest -q tests                 # 38 tests, no key or network needed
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
tests/                       Automated tests
docs/                        Architecture diagram, writeup, demo script
```

## Prepared before the event / Built during the sprint

To be open with the judges about what was done when:

**Prepared before the event (16 to 27 Dec 2026):** the idea and pitch, the scheme data (`schemes.json`), the rules engine, the ADK agents and tools, the web page, the tests, the deploy script and these docs. It was tested locally with a free Gemini API key.

**Built during the sprint (28 Dec 2026):** _to fill in on the day: for example the Cloud Run deploy in the event project, changes from mentor feedback, new schemes or fixes, and the demo video._

## Limits

- It covers 52 schemes: central schemes plus Telangana, Andhra Pradesh and Maharashtra. 10 have hand-checked rules. The app marks the rest as draft summaries.
- Some official sites are slow or offline at times. The app then says so and shows the last-checked date or a backup official page.
- This is guidance, not an approval. Always confirm at the official website or office.
