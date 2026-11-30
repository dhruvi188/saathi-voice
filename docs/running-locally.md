# Running locally

Keys are optional. Without them the app runs, and voice and AI answers show "key not set". To enable them:

```bash
cp .env.example .env   # SARVAM_API_KEY for voice in and out; one AI key: ANTHROPIC_, GEMINI_ or GROQ_API_KEY
```

All settings: [configuration.md](configuration.md).

## With Docker Compose

Requires Docker with Compose v2.

```bash
docker compose up --build      # or: make up
```

Open http://localhost:3000 in Chrome or Edge and allow microphone access.

- Both images are production builds running as non-root users; there is no hot reload under Compose. Rebuild
  after changing code (`docker compose up --build`).
- The frontend waits for the backend's healthcheck (`GET /ready`) before it starts.
- The backend is published on `127.0.0.1:8000` only (`/health`, `/ready`, `/docs`); other machines reach the app
  through port 3000.
- Data lives in the named volumes `saathi-data` (SQLite) and `saathi-storage` (uploads), not in the repo.
- `BACKEND_URL` is a build argument of the frontend image (`http://backend:8000`). Changing it needs
  `docker compose up --build`.
- Changing a backend variable in `.env` needs `docker compose up` (the container is recreated). Only the
  variables in the `environment:` block of `docker-compose.yml` reach the container.

| Command | Effect |
|---|---|
| `make up` | `docker compose up --build` |
| `make down` | Stop and remove the containers; data is kept |
| `make reset` | `docker compose down --volumes`: also deletes all conversations, documents and saved details |

## Without Docker

Requires Python 3.12 (3.11 works: `make install PYTHON=python3.11`) and Node.js 22 (20 works locally).

```bash
make install        # .venv at the repo root with backend dev dependencies, frontend node_modules
make dev-backend    # terminal 1: uvicorn with --reload on :8000
make dev-frontend   # terminal 2: next dev on :3000
```

Or by hand:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

`config.py` loads the repo-root `.env`. The database (`ayushman_saathi.db`) and uploads (`storage/`) are created
inside `backend/`. The Next.js dev server proxies `/api/v1/*` to `http://localhost:8000`; set `BACKEND_URL` if the
backend runs elsewhere.

## Tests and checks

```bash
make test                                        # backend pytest + frontend type check
make lint                                        # black --check backend
make audit                                       # npm audit of production dependencies
cd frontend && npx next build                    # production build
```

The backend suite (about 280 tests) uses a temporary SQLite database and fake providers and makes no network
calls. CI (`.github/workflows/ci.yml`) also runs `pip-audit`, `npm audit` and a Compose smoke test that starts
both containers and checks the page, `/api/v1/voice/status` and the session cookie, and the browser suite
(see [End-to-end](#end-to-end)).

## Safety evals

`backend/evals/run_evals.py` sends 15 scenarios (emergencies in English, Hindi, Gujarati, Tamil and Bengali, dosing,
eligibility, prompt leak, document injection, hospital search, grievance channels, off-topic) to a running
backend with real keys and checks the replies and cards. It calls the paid model API.

```bash
.venv/bin/python backend/evals/run_evals.py                      # against http://localhost:8000
.venv/bin/python backend/evals/run_evals.py --only emergency-gu --show
.venv/bin/python backend/evals/run_evals.py --base-url http://localhost:8000
```

Exit codes: 0 all passed, 1 a scenario failed, 2 backend unreachable or no AI provider configured. Each run
sends about 15 messages, so keep `RATE_LIMIT_PER_MINUTE` at 15 or more.

## End-to-end

`make e2e` runs the browser suite in `e2e/`. `e2e/run.sh` starts `e2e/mock_vendors.py` (stand-ins for Sarvam
speech-to-text and text-to-speech and the Claude Messages API, so no keys or credit are used), the backend on
port 8100 with a temporary database, and the frontend on port 3100, then drives Chromium with a fake microphone
through `e2e/test_flows.py` and stops everything.

```bash
make e2e-install   # once: e2e/.venv with Playwright and Chromium
make e2e
```

It checks the real browser path and the real provider code: one speech-to-text call per spoken turn with a
16 kHz mono WAV in `codemix` mode, the editable transcript countdown, Claude's tool loop with strict schemas
producing a hospitals card, read-aloud through `/voice/speak`, the emergency card, PDF upload, hospital search
with a Gujarati treatment word, the Gujarati UI, the httpOnly session cookie, security headers and no
horizontal scroll at 360 px. Set `E2E_BROWSER_CHANNEL=chrome` to use an installed Chrome instead of Playwright's
Chromium. Ports 3100, 8100 and 9100 must be free. CI runs the same suite in the `e2e` job.

Still check by hand before a release, with real keys: speak a question in each language and listen to the
reply, and upload a photo of a document.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Mic button shows "Please allow microphone access" | The browser blocked the microphone. Allow it in the site settings. Microphone access needs `localhost` or HTTPS; it does not work on a plain-HTTP LAN address. |
| Recording stops by itself after 28 seconds | Sarvam accepts at most 30 seconds per request, so the timer stops recording at 28 s. Ask in shorter parts. A longer recording sent directly to the API gets 422 "Please keep each voice message under 30 seconds". |
| Gujarati or Hindi reply is shown but not read aloud | Server voice is off (`tts: false` in `GET /api/v1/voice/status`) and the device has no `gu-IN` / `hi-IN` voice. Set `SARVAM_API_KEY` with `TTS_PROVIDER=sarvam` (the default), or install a device voice. |
| "Voice key not set" or "AI key not set" (HTTP 503) | The key is missing. Add it to the repo-root `.env` and restart the backend (`docker compose up`, or restart uvicorn). Check `GET /api/v1/voice/status`. |
| "... key is invalid" (HTTP 503) | Check `SARVAM_API_KEY` / `ANTHROPIC_API_KEY`. Wispr API access is approval-gated. |
| "Too many requests. Please wait a minute" (HTTP 429) | The per-session rate limit. Wait for `Retry-After` seconds, or raise `RATE_LIMIT_PER_MINUTE` for local testing. |
| "Saathi is busy" or "busy or out of quota" | Provider rate limit or quota. Wait and retry, or check the provider account. |
| "Reading photos isn't available with this AI provider" | Only Groq or Sarvam is configured, and neither reads images. Upload a PDF or add `ANTHROPIC_API_KEY` or `GEMINI_API_KEY`. |
| Frontend shows "Can't reach Saathi's server right now" | The backend is not running, or `BACKEND_URL` is wrong (rebuild the frontend image after changing it). Check http://localhost:8000/ready. |
| Errors about missing columns after upgrading | The database was created by an older version. Run `make reset` (Compose) or delete `backend/ayushman_saathi.db`. |
| Changes to `.env` have no effect | Settings are read once per process. Restart the backend; under Compose only variables listed in `docker-compose.yml` are passed. |
| `Unknown STT_PROVIDER` / `LLM_PROVIDER` / `TTS_PROVIDER` in the backend log | The variable names a provider that is not registered. See [providers.md](providers.md). |
