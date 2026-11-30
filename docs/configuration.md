# Configuration

Every setting is an environment variable and every one is optional: the app starts with no `.env` file.
Features that need a missing key report "key not set" when used. One `SARVAM_API_KEY` enables voice input and
read-aloud; any one of `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY` or `SARVAM_API_KEY` enables
Saathi's answers (see `LLM_PROVIDER` and `LLM_FALLBACKS`).

## Where values come from

- **Backend without Docker:** `backend/app/core/config.py` loads `.env` from the repository root (if present),
  then reads the process environment. Real environment variables win over `.env`. Settings are read once per
  process; restart the backend after changing them.
- **Docker Compose:** `docker-compose.yml` passes the variables listed in its `environment:` block from the
  repo-root `.env` (or your shell) into the backend container, with the defaults shown below. Any other backend
  variable must be added to that block to take effect under Compose. Restart with `docker compose up`.
- **Frontend:** `BACKEND_URL` and `NEXT_PUBLIC_API_BASE_URL` are read when the frontend is built. Under Compose
  `BACKEND_URL` is a build argument, so changing it needs `docker compose up --build`.

## Backend

### Keys and providers

| Variable | Default | In Compose | Purpose |
|---|---|---|---|
| `SARVAM_API_KEY` | empty | yes | Sarvam key for speech-to-text and read-aloud (and answers, if `sarvam` is added to `LLM_FALLBACKS`). Empty: voice returns 503 "Voice key not set" and replies are read by the browser. |
| `ANTHROPIC_API_KEY` | empty | yes | Optional Anthropic key (Claude) for answers and photo reading, with `LLM_PROVIDER=anthropic` or `anthropic` in `LLM_FALLBACKS`. |
| `GEMINI_API_KEY` | empty | yes | Google Gemini key for answers and photo reading (OpenAI-compatible endpoint). |
| `GROQ_API_KEY` | empty | yes | Groq key for answers (no photo reading). With no AI key at all, chat returns 503 "AI key not set" naming every key; emergency messages still get the fixed emergency reply. |
| `WISPR_API_KEY` | empty | yes | Wispr Flow key; used only with `STT_PROVIDER=wispr`. |
| `STT_PROVIDER` | `sarvam` | yes | `sarvam` (Saaras) or `wispr` (Wispr Flow). |
| `LLM_PROVIDER` | `gemini` | yes | First AI provider to try: `gemini`, `groq`, `anthropic` or `sarvam`. |
| `LLM_FALLBACKS` | `groq` | yes | Providers tried next, in order. Unconfigured ones are skipped; empty disables failover. A provider that is down, rate-limited or rejects its key hands over to the next, except after a tool that changes something has run (so a task or complaint is never created twice; a repeated hospital search is fine) and never after a refusal or a rejected request. |
| `TTS_PROVIDER` | `sarvam` | yes | `sarvam` (Bulbul) or `browser` (no server voice; the browser's `speechSynthesis` reads replies). |
| `HOSPITAL_DIRECTORY` | `demo` | yes | Hospital directory implementation; only `demo` (fictional data) exists. |

An unknown provider name raises a `ValueError` naming the valid choices the first time a route needs that
provider (the request fails with a 500); the rest of the app keeps working.

### Model and voice tuning

| Variable | Default | In Compose | Purpose |
|---|---|---|---|
| `LLM_MODEL` | `claude-opus-5-5` | yes | Claude model id. |
| `LLM_EFFORT` | `low` | yes | Claude `output_config.effort`; higher is more thorough, slower and costlier. |
| `SARVAM_STT_MODE` | `codemix` | yes | Saaras output mode; `codemix` keeps English words in Latin script. |
| `SARVAM_TTS_SPEAKER` | empty | yes | Bulbul voice name; empty uses the model's default voice. |
| `SARVAM_STT_MODEL` | `saaras:v4` | no | Sarvam speech-to-text model. |
| `SARVAM_TTS_MODEL` | `bulbul:v3` | no | Sarvam text-to-speech model. |
| `LLM_TIMEOUT_SECONDS` | `30` | yes | Longest wait for one AI call before it counts as failed and the next provider takes over. |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | yes | Gemini model id. Flash-lite is the dependable free-tier choice; on a free key the larger flash models were out of quota or overloaded in testing. |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | yes | Groq model id. |
| `GEMINI_REASONING`, `GROQ_REASONING` | empty | no | Optional `reasoning_effort` sent to that provider; empty leaves the provider default. |
| `GEMINI_URL`, `GROQ_URL` | provider's OpenAI-compatible chat URL | no | Override only for a proxy or test server. |
| `SARVAM_LLM_MODEL` | `sarvam-105b` | no | Sarvam chat model. |
| `SARVAM_LLM_REASONING` | `low` | no | Sarvam `reasoning_effort`; empty turns reasoning off. |
| `SARVAM_STT_URL` | `https://api.sarvam.ai/speech-to-text` | no | Override only for a proxy or test server. |
| `SARVAM_TTS_URL` | `https://api.sarvam.ai/text-to-speech` | no | As above. |
| `SARVAM_LLM_URL` | `https://api.sarvam.ai/v1/chat/completions` | no | As above. |
| `WISPR_API_URL` | `https://platform-api.wisprflow.ai/api/v1/dash/api` | no | As above. |

### Security and limits

| Variable | Default | In Compose | Purpose |
|---|---|---|---|
| `COOKIE_SECURE` | `false` | yes | Adds `Secure` to the `saathi_session` cookie. Set `true` when the app is served over HTTPS. |
| `RATE_LIMIT_ENABLED` | `true` | yes | Turns the per-session rate limit on the expensive endpoints on or off. |
| `RATE_LIMIT_PER_MINUTE` | `20` | yes | Requests per session per sliding minute, shared by messages, transcribe, speak and document upload. Must be at least 1. |
| `MAX_REQUEST_BYTES` | `31457280` (30 MB) | no | Largest request body; larger requests get 413. |
| `CORS_ORIGINS` | `http://localhost:3000` | no | Comma-separated origins allowed to call the backend directly with credentials. Not needed through the Next.js proxy. |

Boolean variables accept `1`, `true`, `yes` or `on` (any case); anything else is false.

### Storage

| Variable | Default | In Compose | Purpose |
|---|---|---|---|
| `DATABASE_URL` | `sqlite:///./ayushman_saathi.db` | set to `sqlite:////app/data/ayushman_saathi.db` | SQLAlchemy URL. The default is relative to the working directory (`backend/` when run locally). Under Compose it lives in the `saathi-data` volume. |
| `STORAGE_DIR` | `./storage` | set to `/app/storage` | Directory for uploaded files. Under Compose it is the `saathi-storage` volume. |

## Frontend

| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_URL` | `http://localhost:8000` | Where the Next.js server proxies `/api/v1/*` (`frontend/next.config.ts`). Compose passes `http://backend:8000` as a build argument; changing it needs a rebuild. |
| `NEXT_PUBLIC_API_BASE_URL` | `/api/v1` | Base URL the browser uses for API calls. Leave unset to go through the proxy; set it only to call a backend directly (then add the frontend origin to `CORS_ORIGINS`, and note the session cookie is then set on the backend's origin). |
| `NODE_ENV` | `production` in the image, `development` under `npm run dev` | In development the CSP also allows `'unsafe-eval'` and WebSocket connections for hot reload. |

`next.config.ts` also sets, without variables: the security headers (Content-Security-Policy, Permissions-Policy
`microphone=(self), camera=(self), geolocation=()`, `Referrer-Policy: no-referrer`, `nosniff`,
`X-Frame-Options: DENY`), `output: "standalone"`, and a 120-second proxy timeout, long enough for a document
read or a slow model reply.

## `.env.example`

Copy it to `.env` at the repo root. It lists `SARVAM_API_KEY`, `ANTHROPIC_API_KEY`, `LLM_MODEL`, commented-out
`STT_PROVIDER=wispr` / `WISPR_API_KEY`, `COOKIE_SECURE`, `RATE_LIMIT_ENABLED` and `RATE_LIMIT_PER_MINUTE`.

## Getting keys

- **Sarvam:** dashboard.sarvam.ai, then API keys. One key covers speech-to-text, read-aloud and Sarvam-105B.
- **Anthropic:** console.anthropic.com, then API Keys.
- **Gemini:** aistudio.google.com, then Get API key.
- **Groq:** console.groq.com, then API Keys.
- **Wispr Flow (optional):** platform.wisprflow.ai, then API Keys. API access is approval-gated; until the
  account is approved, keys are rejected and the app shows "Voice key is invalid".
