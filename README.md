# ThinkBridge
**Wysa Technical Product Intern · Problem 1: Coaching without a conversation**

A two-role, async coaching prototype that helps learners practise independent reasoning. Coaches set a structured objective and see aggregate progress; learners practise privately. No messaging or open chat exists.

## Quick start (Windows, macOS, Linux)

Requirements: Python 3.11+ (tested with Python 3.12). Node 20.19+ or 22.12+ is needed only to rebuild the frontend. This repository includes the compiled frontend for easy local review; it is not a hosted service.

1. Extract the archive and open a terminal in the `ThinkBridge` directory.
2. Create an environment:
   - Windows PowerShell: `python -m venv .venv` then ` .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt`
   - macOS/Linux: `python3 -m venv .venv` then `./.venv/bin/python -m pip install -r backend/requirements.txt`
3. If `frontend/dist/index.html` is absent (e.g. from a source-only Git checkout), build it: `cd frontend`, `npm ci`, `npm run build`, then `cd ..`.
4. Start from the repository root:
   - Windows: ` .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`
   - macOS/Linux: `./.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`
5. Open **http://127.0.0.1:8000**. Swagger API docs are at http://127.0.0.1:8000/docs.

No Gemini key is required. A local SQLite database is created automatically. Use fake credentials and fictional examples. Stop the server with Ctrl+C. Do not commit the database or any API key.

### Review in five minutes

- Create a coach account using a fictional email, choose **Reason with evidence → Work decisions**, and create a plan.
- Copy its invitation code. Open a new **incognito/private window** to preserve the coach's session. Create a learner account with a different fictional email, and join with the code. The code is an access artefact, not a message channel.
- Complete the baseline. Complete all three guided reflections, then the follow-up. The practice prompt is selected from the chosen skill's allowlist; the response is stored privately.
- Refresh the coach dashboard. View stage, exercise count, coverage comparison and question-selection audit; raw answers are unavailable.
- In the learner dashboard, try the optional blinded quality-review export. Account and plan deletion are available on both roles. A deletion removes the shared plan data for both parties.

Example demo values: baseline answers “Initial idea only.” (coverage 0/5), then follow-up answers of at least five words (coverage 5/5). These are synthetic fixtures, not evidence of thinking improvement. In a genuine trial, ask participants to provide meaningful answers and obtain blinded quality ratings.

## Optional Gemini (server side only)

Set these environment variables **in the terminal running FastAPI**; do not put keys in frontend files, screenshots or Git.

PowerShell:
```powershell
$env:GEMINI_API_KEY = "YOUR_KEY"
$env:GEMINI_MODEL = "gemini-2.5-flash"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

macOS/Linux:
```bash
export GEMINI_API_KEY="YOUR_KEY"
export GEMINI_MODEL="gemini-2.5-flash"
./.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Gemini receives only a catalog skill, approved question bank, unused indices and a coarse categorical signal (brief/detailed). It selects an unused index. The backend parses JSON and rejects invalid or repeated indices. Missing credentials, network errors, invalid output or timeouts trigger local rules; the selection source is displayed. The configured model must be available to your account. Mocked success, invalid and timeout paths are tested. A manual live-key attempt triggered fallback; successful live provider access has not been verified. No free-text learner response, account identifiers, or coach data are transmitted to Gemini. Local adaptation is intentionally simple and only changes question order.

### Frontend development
In terminal A: set `THINKBRIDGE_ORIGIN=http://127.0.0.1:5173` and run FastAPI at port 8000. In terminal B: `cd frontend && npm ci && npm run dev`. Open http://127.0.0.1:5173 (match the exact origin; don't use localhost instead). The Vite proxy forwards /api. For ordinary review use the compiled same-origin app.

## Architecture

```
Coach browser                  Learner browser
      |                            |
      +---- React / Tailwind -------+
                    |
        FastAPI same-origin API
       auth + role / ownership checks
                    |
              SQLite database
           /                    \
 objective + aggregate     private reflections
                    |
      Allowlisted question selector
            /                  \
    Local rule             Gemini (optional)
               validated index only
```

- Each account has one fixed role. Coach selects context and skill from four structured objectives, creates a one-use invite for a single learner. Multiple plans and accounts are supported.
- Immutable plan intent: no free text from coach enters the learner experience. Three distinct approved questions; each selection is checked at runtime by allowlist membership.
- State machine: invite → baseline → three ordered reflections → follow-up; the backend enforces transitions and prevents duplicate submissions.
- Assessments use matched but distinct fictional scenarios, no AI hints; the dashboard counts fields with at least five words out of five. This **coverage proxy is not quality**, is gameable, and should not be interpreted clinically.
- Learner can download a blindly ordered pair of assessments and an anchored 0–2 rubric locally, plus a separate private order key. Independent reviewer may rate 0–10 and compare, with learner consent; no results or exports are automatically shared. The two scenarios are not psychometrically validated or fully counterbalanced.
- Authentication: scrypt salted password hashes, expiring random session cookies, hashed session tokens, SameSite=Strict, HttpOnly, role and ownership checks, browser origin checks, no-store API responses. Plan/account deletion cascades to associated text.
- Raw text is private at the application access-control layer, not encrypted at rest. No real sensitive data should be used. The prototype does not perform mental-health assessment, treatment, crisis detection or intervention.
- Deployment limits: HTTPS + THINKBRIDGE_SECURE_COOKIE=1 and explicit THINKBRIDGE_ORIGIN required outside local review; add rate limiting, email verification, recovery, encryption, migrations, audit logging, data retention policy, and safety/privacy review before public use. Do not expose the demo database publicly.

## Tests

API tests (no external key needed):
```bash
python -m unittest discover -s tests -v
```
Use a temporary database for the import if desired: set THINKBRIDGE_DB to a temporary path. Tests create isolated DBs per case and replace the backend DB path within the test process. Keep Gemini off; mocked provider tests don't send external requests.
Optional UI test: install Playwright (`python -m pip install playwright`); install a compatible Chromium or set `CHROMIUM_PATH` to its executable, then start an isolated server on port 8765 and run `python tests/ui_smoke.py`. Override `THINKBRIDGE_TEST_URL` if necessary. The test generates unique fictional accounts and exercises two separate browser contexts.

See `docs/test-results.txt` for executed checks, environment limitations and build result. See `docs/decision-log.md` for trade-offs, `docs/walkthrough.md` for recording notes and `docs/measurement-plan.md` for a proposed pilot. The one-page write-up is also in the docs folder.

## API map

| Endpoint | Role | Purpose |
|---|---|---|
| POST /api/register, /api/login, /api/logout | all | Account/session |
| GET /api/me, /api/catalog | signed in | Current identity, approved catalogs |
| POST /api/plans | coach | Structured plan |
| POST /api/join | learner | Claim invite |
| GET /api/plans, /api/plans/{id} | owner | Role-filtered plan data |
| POST /api/plans/{id}/assessment/{phase} | learner | Baseline or post |
| POST /api/plans/{id}/exercise/{step} | learner | Reflect; unlock next question |
| DELETE /api/plans/{id}, /api/account | owner | Remove associated data |

## Submission
This is a working local prototype and source package, not a hosted application. Do not commit any personal database or API key. The two-role workflow was manually exercised with synthetic AI-assisted inputs; this was functional testing, not an independent user trial. A live-key attempt triggered the rule-based fallback. No successful live Gemini call, real participant trial or efficacy result is claimed.
