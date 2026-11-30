# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-11-30

### Added

- Eleven languages end to end: English, Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam,
  Odia and Punjabi, for speech-to-text, the UI, replies and read-aloud. Each is a language pack
  (`backend/app/locales/<code>.json`, `frontend/lib/i18n/<code>.ts`) checked by `tests/test_locales.py`;
  `GET /api/v1/languages` lists them. Demo hospitals added for Kolkata, Pune, Hyderabad, Chennai, Bengaluru,
  Kochi, Bhubaneswar and Amritsar. See `docs/languages.md`.
- Browser end-to-end suite (`e2e/`, `make e2e`, CI `e2e` job): Playwright with a fake microphone against mock
  Sarvam and Claude servers covers the voice turn, tool loop, read-aloud, emergency card, documents, hospital
  search, Gujarati UI, session cookie and 360 px layout.
- Saathi is a tool-using agent: `search_hospitals`, `add_journey_task`, `prepare_grievance` and
  `suggest_memory`. Replies carry `cards` (`emergency`, `hospitals`, `task_added`, `grievance_draft`,
  `memory_suggestion`) and an `emergency` flag; cards are stored with the message.
- Deterministic emergency detector for English, Hindi and Gujarati (native and romanised) that adds the 108 /
  112 card and a fixed reply even when the AI fails.
- Read-aloud through Sarvam Bulbul (`POST /api/v1/voice/speak`, `TTS_PROVIDER=sarvam|browser`), falling back to
  the browser's `speechSynthesis`.
- Gemini and Groq as AI providers next to Claude and Sarvam-105B, through one OpenAI-compatible adapter, with
  automatic failover in `LLM_PROVIDER` / `LLM_FALLBACKS` order (default Claude, Gemini, Groq, Sarvam). Failover
  skips providers without a key, never repeats a request after a tool ran, and never retries a refusal. Any one
  AI key is enough; one `SARVAM_API_KEY` enables voice in and out.
- Sarvam read-aloud normalises numbers and abbreviations (`enable_preprocessing`), so 14555 and ₹5 lakh are read
  naturally.
- A browser that cannot record audio gets its own message instead of the microphone-permission one.
- The language picker is an in-app list showing each language in its own script with its English name, usable
  by keyboard (arrows, Enter, Escape).
- Speech recognition hints now include the selected language's treatment words (a live test heard "घुटने", knee,
  as "उठने" without them), each AI call times out after `LLM_TIMEOUT_SECONDS` (30) so failover is quick, read-only
  tools no longer block failover, a failed photo read reports "busy" rather than "can't read photos" when that is
  the cause, and replies write phone numbers and web addresses in digits.
- Hospital search over a fictional demo directory (`GET /api/v1/hospitals`, `HOSPITAL_DIRECTORY=demo`).
- Journey tasks stored on the server (`/api/v1/journey/tasks` with `PATCH` and `DELETE`) and an activity
  timeline (`GET /api/v1/journey/timeline`).
- Past conversations: `GET /api/v1/conversations` and `DELETE /api/v1/conversations/{id}`.
- Documents are stored with their text: `GET /api/v1/documents`, `GET` and `DELETE /api/v1/documents/{id}`.
- Grievance drafts (`GET /api/v1/grievances`), data export (`GET /api/v1/me/export`) and delete-everything
  (`DELETE /api/v1/me`).
- Tables `journey_tasks`, `documents` and `grievances`; columns `messages.cards` and
  `conversations.updated_at`.
- Frontend fully localised in English, Hindi and Gujarati, with tabs Home, Talk to Saathi, Find hospitals, Get
  help, My journey, My documents, Benefits guide and Privacy & memory; cards in chat; a correctable transcript
  with a 3-second auto-send countdown; a recording timer; download and delete my data.
- Accessibility: live-region announcements, visible focus rings, 44 px targets, reduced motion, and a 360 px
  mobile layout with a More sheet.
- `backend/evals/run_evals.py`: 10 multilingual safety scenarios against a live backend (exit 1 on failure, 2
  when not configured).

### Changed

- Saathi answers with Gemini (`gemini-flash-lite-latest`) and falls back to Groq (`openai/gpt-oss-20b`); both
  have free tiers. Claude and Sarvam-105B remain optional providers.

- Speech-to-text defaults to Sarvam Saaras v4 in `codemix` mode, with a 30-second limit per recording; the
  frontend stops recording at 28 seconds. Wispr Flow is optional (`STT_PROVIDER=wispr`).
- Refusal, empty-answer and emergency fallback replies are localised in English, Hindi and Gujarati.
- Docker: production builds, healthchecks (`GET /ready`), named volumes `saathi-data` and `saathi-storage`,
  `BACKEND_URL` as a frontend build argument, no hot reload under Compose. A database from 0.2.0 must be reset
  (`make reset`).

### Security

- Sessions use a server-issued `saathi_session` cookie (random 256-bit id, `HttpOnly`, `SameSite=Lax`,
  `Path=/api`, 90 days, `Secure` with `COOKIE_SECURE=true`) instead of the client-chosen `X-Demo-Session` header.
- Per-session rate limit on sending messages, transcribing, read-aloud and document upload
  (`RATE_LIMIT_PER_MINUTE`, default 20; `429` with `Retry-After`).
- Uploads are checked by file signature; password-protected PDFs, PDFs over 30 pages and images over
  40 megapixels are rejected. Request bodies over 30 MB (`MAX_REQUEST_BYTES`) are rejected with `413`.
- Security headers on the frontend (CSP, Permissions-Policy, Referrer-Policy) and the API (`nosniff`,
  `X-Frame-Options`, `Cache-Control: no-store`); `X-Request-ID` and request logs without bodies or query strings.
- `GET /ready` checks the database. Containers run as non-root users; the backend port is published on
  `127.0.0.1` only.
- Backend dependencies upgraded (FastAPI 0.165.0 with Starlette 1.10.0, Uvicorn 0.55.0, python-multipart
  0.0.34, python-dotenv 1.2.4): `pip-audit` reports no known vulnerabilities and is now a blocking CI step.
  `npm audit --omit=dev` is clean (postcss and sharp overridden to patched versions, Next 15.5.29).
- Dependabot, a Compose smoke test in CI, pre-commit hooks, `SECURITY.md` and `CONTRIBUTING.md`.

### Removed

- The `X-Demo-Session` header and the browser-held session id.
- The browser-only journey checklist, replaced by server-stored tasks.

## [0.2.0] - 2026-11-30

### Added

- Voice input through the Wispr Flow API: the browser records 16 kHz mono WAV, and the backend sends it with
  the chosen language, a healthcare dictionary and the last 6 conversation turns (`POST /api/v1/voice/transcribe`).
- Saathi's answers from Anthropic Claude (default `claude-opus-5-5`, effort `low`) with server-side refusal
  fallback; replies are read aloud with the browser's speech synthesis.
- Text reading for photographed documents (PNG, JPEG) using Claude.
- Pluggable providers: `SpeechToText` and `LanguageModel` protocols selected by `STT_PROVIDER` / `LLM_PROVIDER`.
- Typed errors mapped to HTTP status codes and user-safe messages; `GET /api/v1/voice/status` reports which
  keys are set.
- Backend tests, `Makefile`, GitHub Actions CI, and documentation in `docs/`.
- Next.js proxies `/api/v1/*` to the backend, so Docker Compose needs only port 3000 in the browser.

### Changed

- The app starts without any keys or `.env` file and shows "key not set" where a key is needed.
- Uploaded documents are kept in the conversation as untrusted data, wrapped in `<uploaded_document>` tags.

### Removed

- `RUN_LOCAL_MAC.md` and `run-local.sh`; see `docs/running-locally.md`.

## [0.1.0] - 2026-11-29

### Added

- Initial scaffold: FastAPI backend and Next.js frontend.
- Text chat with Saathi in Gujarati, Hindi and English.
- PDF upload with text extraction.
- Consent-based memory with view and delete.
- Journey checklist and PM-JAY benefits guide.
