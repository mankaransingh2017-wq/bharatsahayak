# BharatSahayak Workspace Rules

## Existing Repo Layout (Do Not Duplicate)
- Entry point: `server.py`
- Core package: `bharat_sahayak/`
- Frontend: `static/`
- Tests: `tests/` (run with `pytest`)
- Deployment: `Dockerfile` and `deploy.sh`
- Docs: `README.md`, `docs/`, and `progress.md`
- Always read `README.md` and `progress.md` before proposing a plan.

## Non-Negotiable Guardrails
- **Rules-First Eligibility:** Eligibility decisions must come strictly from deterministic Python rules (`bharat_sahayak/`). Never let the LLM decide eligibility.
- **No Unsourced Claims:** Only reference allow-listed `.gov.in` URLs. Check scheme end dates and flag lapsed schemes as `"Verify"`.
- **Parallel Sub-Agents:** Keep `Document Assistant` and `Scheme Verifier` running in parallel on Gemini Flash-Lite under the ADK Orchestrator.
- **Document Privacy:** `detect_document_type()` returns document type only; never persist raw user photos or PII.
- **Secrets:** Never hardcode API keys or commit `.env`.

## Verification & Workflow
- Always run `pytest` after edits; all 107+ tests must remain green.
- Make surgical changes inside existing modules—never create parallel `app/` folders.
- At the end of every milestone, update `progress.md` (Intentional Compaction).
