# Submission checklist (as of version 2026-12-27.7, 26 Dec 2026)

Pass = checked. Can't check yet = needs a real deploy, an account, or Broski.

## Official challenge page

| Requirement (from the page) | Status | Evidence |
|---|---|---|
| "actively use Google ecosystem tools, the Gemini API" | Pass | Google ADK agents, Gemini API for chat, voice, photo and speech; Secret Manager; Cloud Run |
| "integrates real calls with the backend Gemini API ... rather than pre-rendered hardcoded logic" | Pass | Every turn calls Gemini (main agent and three helpers). The scheme list is built from live tool results, not pre-written. Tested on the Mac with a real key. |
| "Live, working software ... Static mockups ... strictly prohibited" | Pass locally | Both stories run end to end on Broski's Mac |
| "deployed on Google Cloud Run" | Can't check yet | `deploy.sh` is ready; needs the event-day account |
| "accessible, live Cloud Run URL ... public and operational" | Can't check yet | `--allow-unauthenticated`, one warm instance; check `/healthz` after deploy |
| Submit "source repository" | Can't check yet | Needs Broski to publish the GitHub repo |
| Submit "architecture overview" | Pass | `docs/architecture.png` / `.svg`, README "How it works" |
| "Build your solution using Google AI Studio or Antigravity" | Open: not met yet | The prepared code was not written in AI Studio or Antigravity; that it runs in Antigravity does not meet this by itself. Plan: build two features on the day in Antigravity with its Gemini agent and say so in the README and writeup (`docs/ANTIGRAVITY_PLAN.md`) |
| Code written before the event allowed? | Open: ask the organisers on the 28th | Not banned or allowed in writing. README says openly what was prepared before. If not allowed, rebuild in a fresh repo on the day (guide, Route B) |
| Post with #GoogleCloud #GoogleDeepMind #GeminiBuildathon | Can't check yet | Broski, after deploying |

## What past (Bangalore) entries had

| Item | Status | Where |
|---|---|---|
| README: problem, features, architecture, setup, live link | Pass (links are placeholders) | `README.md` |
| Architecture diagram | Pass | `docs/architecture.png` |
| Kaggle-style writeup (their limit was 1,500 words) | Draft ready, about 1,150 words | `docs/WRITEUP.md` |
| Public demo video | Script ready; recording needs the live URL | `docs/DEMO_SCRIPT.md` |
| Cloud Run in Mumbai (asia-south1) | Pass | `deploy.sh` |
| Key in Secret Manager, not in code | Pass | `deploy.sh`; `.env` ignored by git, Docker and gcloud |
| Backup model and daily cap | Pass | Flash-Lite pair with pacing; `DAILY_REQUEST_LIMIT` |
| Sample stories one tap away | Pass | Opening screen, and `#try=lakshmi` / `#try=student` links |

## Deployability

| Check | Status | How it was checked |
|---|---|---|
| Docker image builds from the repo's Dockerfile | Pass | Built here (this sandbox needed its own proxy certificate added in a test copy; the real Dockerfile is unchanged) |
| Listens on Cloud Run's `PORT` | Pass | Container run with `PORT=9090`: page and `/healthz` answered |
| Starts with no `.env` and no key | Pass | `/healthz` answers with `key_configured: false`; chat gives a clear "key not set" message |
| No `.env`, key or local path in the image | Pass | Built with a dummy `.env` present: not in the image; no test key and no `/Users/...` paths found |
| Streaming progress | Pass in the container; Cloud Run can't check yet | NDJSON lines arrived one by one; `X-Accel-Buffering: no` set. Cloud Run supports streamed responses, but only a deploy proves it |
| Microphone | Can't check yet | Needs https, which Cloud Run gives by default; works on localhost. The page now explains when the mic is blocked |
| Photo upload | Can't check yet | Photos are shrunk to 1600px JPEG in the browser (well under Cloud Run's 32 MB limit) |
| Background work (Gemini 4 check) between requests | Can't check yet | `--no-cpu-throttling` added so it isn't paused; only a deploy proves it |
| Chats survive across messages | Pass by design | One instance (`--max-instances 1`), sessions in memory |
| gcloud found on Broski's Mac | Can't check yet | `deploy.sh` now looks in the Homebrew folders and sets `CLOUDSDK_PYTHON` to a Python 3.10 to 3.13 |
