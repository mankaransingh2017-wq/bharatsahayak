# Antigravity plan: real work built in Antigravity (start now, finish by the sprint)

The challenge page says: "Build your solution using Google AI Studio or Antigravity." The code prepared so far was not written in either. So build two features **in Antigravity with its Gemini agent**, starting now, and say truthfully in the README and writeup what was made there.

## One-time setup (5 minutes)

1. Install Antigravity from https://antigravity.google/download and sign in with your Google account.
2. **File > Open Folder** → `~/bharatsahayak`.
3. Open Antigravity's terminal (Terminal > New Terminal) and run, one line at a time:
   ```bash
   source .venv/bin/activate
   cat VERSION                       # should say 2026-12-27.7 or later
   git status 2>/dev/null || git init
   git check-ignore .env && echo "OK: .env is ignored"
   git add -A && git commit -m "Prepared before Antigravity (version $(cat VERSION))"
   pytest -q tests                   # 46 passed
   ```
   The `check-ignore` line must print `OK: .env is ignored`. If it doesn't, stop and tell us before committing.

**Getting later reference versions without losing your Antigravity work.** From now on, new reference versions arrive on a separate `reference` branch and are merged in, so nothing you built is overwritten. Create it once, right after the first commit above:
```bash
git branch reference
```
Each later refresh then looks like this (the version number changes):
```bash
git switch reference
rsync -a --exclude .env --exclude .venv --exclude .git ~/bharatsahayak-reference/ ./
git add -A && git commit -m "Reference version $(cat VERSION)"
git switch main && git merge reference -m "Merge reference $(cat VERSION)"
```
If git reports a conflict, stop and send us the output.

Rules for each feature:
- Make a branch first: `git switch -c feature-<name>`.
- Paste the prompt into Antigravity's agent panel. Let it make a plan, read the plan, then let it write the code.
- Review the changed files in Antigravity's diff view. Only the files named in the prompt should change.
- A feature stays only if **all** its checks pass. Otherwise undo it (bottom of each feature).
- Take 2 or 3 screenshots of Antigravity at work (the prompt, the agent's plan, the diff) for the writeup and the social post.

## Feature 1: Hindi farmer story (about 30 to 60 minutes, very low risk)

**Why:** the demo shows Telugu and English; Hindi is our third language but has no sample. A farmer story also shows a fourth life situation. It is mostly data and page text, so it can't break the other stories.

First: `git switch -c feature-farmer`

**Prompt to paste into the Antigravity agent:**
> In this repo, add a third sample story to `static/index.html`: a farmer in Maharashtra who writes in Hindi.
> 1. In the `DEMOS` object, add `farmer` with exactly this message: "मैं महाराष्ट्र के नाशिक ज़िले में किसान हूँ। मेरी उम्र 42 साल है, मैं पुरुष हूँ, OBC वर्ग से। मेरे पास 1.5 हेक्टेयर अपनी खेती की ज़मीन है। मैं आयकर नहीं भरता और घर में कोई सरकारी नौकरी या पेंशन वाला नहीं है। मुझे कौन सी सरकारी योजनाएँ मिल सकती हैं?"
> 2. On the opening screen, add a third story button in the same style as the two existing `.story` buttons, with `data-demo="farmer"`, the language tag हिंदी, the title "Farmer, Nashik (Maharashtra)" and the line "1.5 hectares of his own land. Which farm schemes can he get?". The `.stories` grid should show three buttons side by side on desktop and one per row on phones.
> 3. Make the link `#try=farmer` start this story (the existing `#try=` code should already handle it once `DEMOS.farmer` exists; check).
> 4. In `tests/test_rules.py`, add `test_hindi_farmer_story` that builds this profile: situation farmer, state Maharashtra, district Nashik, gender male, category obc, is_farmer true, owns_cultivable_land true, land_hectares 1.5, age 42, is_income_tax_payer false, is_govt_employee_or_pensioner false. Run `rules.match()` and assert that PMKISAN, PMFBY and KCC are eligible, PMKMY is not_eligible (age limit), and MH_NAMOSHETKARI is needs_info.
> Do not change any other file. Then run `pytest -q tests` and show me the result.

**What you should see:**
1. The agent changes only `static/index.html` and `tests/test_rules.py`, and `pytest -q tests` shows **47 passed**.
2. Start the app: `uvicorn server:app --port 8080`, then open http://localhost:8080. The opening screen shows three story buttons.
3. Open http://localhost:8080/#try=farmer (or tap the farmer button). After about 10 to 30 seconds:
   - the agents' progress list fills in;
   - the reply, the card labels (सत्यापित, जानकारी चाहिए, पात्र नहीं) and the documents list are in Hindi;
   - PM-KISAN, crop insurance (PMFBY) and Kisan Credit Card show as Verified or Check first; PM Kisan Maandhan shows Not eligible (age 18 to 40); Namo Shetkari asks whether he already gets PM-KISAN.
4. Tap **New chat**, then the Lakshmi and Pune buttons: both work as before.

**If all checks pass, keep it:**
```bash
git add -A && git commit -m "Hindi farmer story, built in Antigravity"
git switch main && git merge feature-farmer
```

**To undo it (if any check fails):**
```bash
git restore . && git switch main && git branch -D feature-farmer
```
Nothing else changes; the app is back to version .6.

---

## Feature 2: fill in income or category from a certificate photo (about 2 hours, low risk because it is switchable)

**Why:** it was the top upgrade from the review of other entries, it uses Gemini vision for something useful, and it saves the user typing. It stays safe because nothing is saved until the user confirms.

**Prompt for the Antigravity agent:**
> Extend `/api/detect-document` in `server.py`: when the photo is an income certificate or a caste certificate, also ask Gemini for the yearly family income in rupees (a number) or the caste category (one of general, sc, st, obc, sebc), and return them as `suggested_facts`. Never ask for or return names, ID numbers, addresses or dates of birth. Behind an env setting `PHOTO_PREFILL=true` (default false). In `static/index.html`, when `suggested_facts` is present, show a small confirm box: "Your certificate shows family income ₹X a year. Use this?" with Yes / No. Only on Yes, send a chat message saying "My family income is X rupees a year" (or the category). Add a test that the endpoint's prompt does not ask for names or numbers, using a fake client. Keep the photo in memory only, as now.

**Acceptance checks:**
1. `pytest -q tests` passes.
2. With `PHOTO_PREFILL=false`, the photo button behaves exactly as before.
3. With `PHOTO_PREFILL=true`, a photo of a sample income certificate (make one: a plain page saying "Annual family income: Rs 2,40,000") shows the confirm box; Yes updates the cards (for the Pune student, more scholarships should match); No changes nothing.
4. The server log and the reply show no name or ID number.

**Rollback:** set `PHOTO_PREFILL=false` (no redeploy of code needed if it is already deployed: `gcloud run services update bharatsahayak --region asia-south1 --update-env-vars PHOTO_PREFILL=false`), or `git switch main && git branch -D feature-prefill` before deploying.

---

## After the features

1. Fill in the README section "Built during the sprint", naming exactly what was built in Antigravity (and with which prompts).
2. Add the same two lines to `docs/WRITEUP.md` under "How it works", plus one Antigravity screenshot.
3. Merge only the features that passed: `git switch main && git merge feature-farmer` (and `feature-prefill`).
4. `pytest -q tests`, then `bash deploy.sh PROJECT-ID`, then test both stories on the live URL from your phone.
