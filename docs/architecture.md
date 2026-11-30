# Architecture

Ayushman Saathi is two services: a Next.js frontend (port 3000) and a FastAPI backend (port 8000) with a
SQLite database and an upload directory. The browser talks only to the Next.js server, which proxies
`/api/v1/*` to the backend (`frontend/next.config.ts`, `BACKEND_URL`). The backend calls outside
services, each behind a provider protocol chosen by an environment variable (see [providers.md](providers.md)):

- **Sarvam AI**: speech-to-text (Saaras v4) and read-aloud (Bulbul v3).
- **Google Gemini and Groq**: Saathi's answers, Gemini first and Groq when Gemini is busy or down, through one
  OpenAI-compatible adapter; Gemini also reads photographed documents. Both have free tiers.
- **Optional**: Anthropic Claude or Sarvam-105B for answers, and Wispr Flow for speech-to-text.

The hospital directory is a local JSON file of fictional sample hospitals (`HOSPITAL_DIRECTORY=demo`).

## Components

```mermaid
flowchart LR
    subgraph Browser
        UI["Next.js UI<br/>app/, components/, hooks/"]
        MIC["MediaRecorder<br/>to 16 kHz mono WAV"]
        AUDIO["Audio element<br/>server read-aloud"]
        SYNTH["speechSynthesis<br/>fallback read-aloud"]
    end

    subgraph Frontend["frontend (Next.js, :3000)"]
        PROXY["rewrite /api/v1/* to BACKEND_URL<br/>CSP + Permissions-Policy"]
    end

    subgraph Backend["backend (FastAPI, :8000)"]
        MW["middleware<br/>request log, security headers,<br/>body cap, CORS, session cookie"]
        ROUTES["api/routes<br/>conversations, voice, documents, hospitals,<br/>journey, grievances, memory, me, benefits"]
        DEPS["api/deps.py<br/>session, rate limit, providers"]
        SVC["services<br/>conversation, agent_tools, document,<br/>journey, timeline, grievance, privacy"]
        SAFE["safety<br/>emergency detector, input + upload checks"]
        PROMPTS["prompts/*.md"]
        STT["providers/stt"]
        LLM["providers/llm"]
        TTS["providers/tts"]
        HOS["providers/hospitals<br/>demo_hospitals.json"]
        DB[("SQLite<br/>DATABASE_URL")]
        FILES[("Uploads<br/>STORAGE_DIR")]
    end

    SARVAM["Sarvam API<br/>Saaras STT, Bulbul TTS"]
    GEMINI["Gemini API<br/>OpenAI-compatible"]
    GROQ["Groq API<br/>OpenAI-compatible"]
    CLAUDE["Anthropic or Sarvam-105B (optional)"]
    WISPR["Wispr Flow API (optional)"]

    MIC --> UI
    UI --> AUDIO
    UI --> SYNTH
    UI -->|"fetch /api/v1/* with cookie"| PROXY
    PROXY --> MW
    MW --> ROUTES
    ROUTES --> DEPS
    ROUTES --> SAFE
    ROUTES --> SVC
    SVC --> SAFE
    SVC --> PROMPTS
    SVC --> LLM
    SVC --> HOS
    ROUTES --> STT
    ROUTES --> TTS
    SVC --> DB
    ROUTES --> FILES
    STT -->|HTTPS| SARVAM
    STT -.->|"HTTPS, STT_PROVIDER=wispr"| WISPR
    TTS -->|HTTPS| SARVAM
    LLM -->|HTTPS| GEMINI
    LLM -.->|"HTTPS, failover"| GROQ
    LLM -.->|"optional"| CLAUDE
```

### Backend modules

| Path | Responsibility |
|---|---|
| `app/main.py` | Creates the app and tables, registers middleware and the `SaathiError` handler, mounts `/health`, `/ready` and `/api/v1`. |
| `app/core/config.py` | `Settings`, read once per process from environment variables (and the repo-root `.env` if present). |
| `app/core/database.py` | SQLAlchemy engine, `SessionLocal`, `get_db`. |
| `app/core/security.py` | `SessionCookieMiddleware` (issues `saathi_session`), `SecurityHeadersMiddleware`, `BodySizeLimitMiddleware`. |
| `app/core/rate_limit.py` | `SlidingWindowLimiter`: in-memory, per-key sliding 60-second window. |
| `app/core/observability.py` | Logging setup and `RequestLogMiddleware` (`X-Request-ID`, one log line per request, no bodies). |
| `app/core/errors.py` | `SaathiError` and subclasses, each carrying its HTTP status. |
| `app/core/clock.py` | UTC time and ISO-8601 formatting with milliseconds. |
| `app/api/deps.py` | `active_session`, `rate_limited`, and the cached `get_stt` / `get_llm` / `get_tts` / `get_hospitals`. |
| `app/api/routes/` | One module per resource: `conversations`, `voice`, `documents`, `hospitals`, `journey`, `grievances`, `memory`, `privacy` (`/me`), `reference` (`/benefits`). |
| `app/services/conversation_service.py` | One chat turn: stores messages, runs the emergency detector, builds the system prompt with consented memory, runs the model with tools, stores the reply and its cards. Also conversation lists, titles and deletion. |
| `app/services/agent_tools.py` | The four tools the model can call and the cards they add. |
| `app/services/document_service.py` | PDF text extraction (PyMuPDF), photo reading through the LLM, document listing and file removal. |
| `app/services/journey_service.py`, `timeline_service.py` | Journey tasks; the merged activity timeline. |
| `app/services/grievance_service.py` | Grievance drafts and where to submit them. |
| `app/services/privacy_service.py` | Export and delete everything for one session. |
| `app/safety/emergency.py` | Deterministic emergency detector over every language pack's phrases, and the emergency card. |
| `app/locales/` | One JSON pack per language: names, Sarvam code, fixed replies, emergency phrases, treatment words, city aliases. See [languages.md](languages.md). |
| `app/safety/pipeline.py` | Message, upload type and upload content (signature, PDF pages and password, image pixels) checks. |
| `app/providers/` | `stt/` (Sarvam, Wispr), `llm/` (Claude, Sarvam), `tts/` (Sarvam, browser), `hospitals/` (demo), `sarvam.py` (shared Sarvam error mapping). |
| `app/prompts/` | `saathi_system.md` (assistant and tool rules) and `document_reader.md` (photo transcription). |
| `app/models.py`, `app/schemas.py`, `app/domain.py` | Tables, request bodies, shared types (`Turn`, `Transcript`, language names). |
| `app/data/demo_hospitals.json` | 17 fictional hospitals in 7 cities, with city aliases and treatment words. |

### Frontend modules

| Path | Responsibility |
|---|---|
| `app/page.tsx`, `app/layout.tsx` | One page with tabs: Home, Talk to Saathi, Find hospitals, Get help, My journey, My documents, Benefits guide, Privacy & memory. |
| `components/` | One panel per tab (`HomePanel`, `ChatPanel`, `HospitalsPanel`, `HelpPanel`, `JourneyPanel`, `DocumentsPanel`, `BenefitsPanel`, `PrivacyPanel`), `Sidebar`, `MobileNav` (four tabs plus a More sheet), `ChatComposer`, `MicStatus` (recording timer), `ConversationList`, `Timeline`, `MyDataSection`, `Notice`. |
| `components/cards/` | `CardList` and one component per card type: emergency, hospitals, task added, grievance draft, memory suggestion. |
| `hooks/useVoiceChat.ts` | Recording, transcription, the 3-second auto-send countdown, sending, and read-aloud with fallback. |
| `hooks/` (others) | Conversations, documents, grievances, hospital search, journey, memory, my-data export and delete, language preference, notices. |
| `lib/api.ts` | Every API call; maps error responses to `ApiError` / `NetworkError`. |
| `lib/voice.ts` | `MediaRecorder` capture, WAV conversion, the 28-second limit, server playback and `speechSynthesis`. |
| `lib/languages.ts`, `lib/i18n/` | The 11 languages (native names, locales) and one UI dictionary per language. |
| `lib/types.ts` | API response types, including the `Card` union. |
| `next.config.ts` | Proxy rewrite, security headers, standalone output, 120-second proxy timeout. |

## Voice turn

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant B as Browser
    participant N as Next.js proxy
    participant API as FastAPI
    participant STT as STT provider (Sarvam)
    participant CS as conversation_service
    participant EM as safety/emergency.py
    participant LLM as LLM provider (Claude)
    participant T as agent_tools
    participant TTS as TTS provider (Sarvam)

    U->>B: Tap mic and speak
    B->>B: Record, stop at 28 s, convert to 16 kHz mono WAV
    B->>N: POST /api/v1/voice/transcribe (audio, language, conversation_id)
    N->>API: proxy with saathi_session cookie
    API->>STT: transcribe(wav, language, history)
    STT-->>API: transcript
    API-->>B: text, detected_language
    B->>U: Editable transcript, auto-send in 3 s
    B->>N: POST /api/v1/conversations/{id}/messages
    N->>API: proxy
    API->>CS: answer(message, language, document_text)
    CS->>EM: detect_emergency(message)
    EM-->>CS: emergency card when a phrase matches
    CS->>LLM: reply(system prompt with saved details, history, tools)
    loop at most 5 model calls
        LLM->>T: tool call
        T-->>LLM: tool result, card appended
    end
    LLM-->>CS: reply text
    CS-->>API: reply, cards, emergency (stored with the message)
    API-->>B: reply, cards, emergency
    B->>U: Reply and cards on screen
    B->>N: POST /api/v1/voice/speak (text, language)
    N->>API: proxy
    API->>TTS: synthesize(text, language)
    TTS-->>B: audio/wav
    B->>U: Play the reply, or use speechSynthesis if the call fails
```

- The browser skips `/voice/speak` and uses `speechSynthesis` when `GET /api/v1/voice/status` reports
  `tts: false` or the reply is longer than 1,500 characters. Many devices have no Gujarati voice, so the server
  voice is what makes Gujarati read-aloud work.
- The user can edit the transcript or cancel during the countdown before it is sent.
- If the model call fails, nothing from the turn is saved and the error is returned. When the message matched
  an emergency phrase, the fixed localised emergency reply and the 108 / 112 card are saved and returned
  instead.

## Agent tool loop

```mermaid
sequenceDiagram
    autonumber
    participant CS as conversation_service
    participant P as LLM provider
    participant M as Model API
    participant T as agent_tools handler
    participant DB as SQLite

    CS->>P: reply(system, turns, tools)
    P->>M: messages and tool definitions
    M-->>P: tool call (name, input)
    P->>T: handler(input)
    alt valid input
        T->>DB: insert task or grievance (search and memory suggestion write nothing)
        T->>T: append card to the turn's cards
        T-->>P: JSON result
    else InvalidInputError
        T-->>P: tool error the model can recover from
    end
    P->>M: assistant content and tool results
    M-->>P: final text, or more tool calls (at most 5 model calls in total)
    P-->>CS: reply text
    CS->>DB: assistant message with cards, commit
```

| Tool | Effect | Card |
|---|---|---|
| `search_hospitals(city, treatment?)` | Searches the hospital directory, top 5 results. | `hospitals`, only when there are results |
| `add_journey_task(title)` | Inserts a `journey_tasks` row with `source = "saathi"`. | `task_added` |
| `prepare_grievance(...)` | Inserts a `grievances` row; nothing is submitted. | `grievance_draft` |
| `suggest_memory(content)` | Nothing is saved; the user decides with a Save button. | `memory_suggestion` |

Tool writes share the request's database transaction, so they are committed only together with the reply.

## Document explanation

1. `POST /api/v1/documents` (rate limited) caps the file at 10 MB and checks extension, declared type and file
   signature, then PDF page count and password, or image dimensions (`safety/pipeline.py`).
2. PDFs are read with PyMuPDF. Photos are transcribed by the LLM with `prompts/document_reader.md`; without an
   AI key the stored text says the key is missing, and when no configured provider can read images (Groq or
   Sarvam only) the upload fails with 422.
3. The file is saved under `STORAGE_DIR` and a `documents` row keeps the extracted text, so the document
   appears in My documents and can be opened or deleted later.
4. "Explain" sends a message with `document_text`. The text is stored as a `document`-role message and sent to
   the model wrapped in `<uploaded_document>` tags as untrusted data.

## Data model

All rows are scoped by `session_id` (the `saathi_session` cookie value). Times are stored in UTC.
`messages.cards` and the two grievance list columns hold JSON arrays as text.

```mermaid
erDiagram
    conversations ||--o{ messages : has
    conversations |o--o{ grievances : "drafted in"

    conversations {
        string id PK "uuid4"
        string session_id "indexed"
        string language "language code, see languages.md"
        datetime created_at
        datetime updated_at "set on every reply"
    }
    messages {
        int id PK
        string conversation_id FK "indexed"
        string role "user, assistant or document"
        text content
        text cards "JSON array of cards"
        datetime created_at
    }
    saved_memory {
        int id PK
        string session_id "indexed"
        text content
        bool consented
        datetime created_at
    }
    journey_tasks {
        int id PK
        string session_id "indexed"
        string title "max 200 characters"
        string status "pending or done"
        string source "user or saathi"
        datetime created_at
        datetime completed_at "null unless done"
    }
    documents {
        string id PK "uuid4"
        string session_id "indexed"
        string filename
        string media_type
        string stored_path
        text extracted_text
        datetime created_at
    }
    grievances {
        int id PK
        string session_id "indexed"
        string conversation_id "nullable, cleared when the conversation is deleted"
        string hospital_name
        string patient_name "nullable"
        string incident_date "nullable, as the user said it"
        string issue_type
        int amount_charged "nullable, rupees"
        text summary
        text evidence_to_attach "JSON array"
        text missing_details "JSON array"
        datetime created_at
    }
```

Tables are created on startup with `create_all`; there are no migrations. `create_all` adds missing tables but
not missing columns, so a database created by 0.2.0 (without `messages.cards` and
`conversations.updated_at`) must be removed when upgrading (`make reset`).

## Error handling

Providers translate vendor failures into `app/core/errors.py` classes; one handler in `main.py` returns
`{"detail": message}` with the class's status. Messages are safe to show and say what to do next.

| Status | Source | When |
|---|---|---|
| 400 | route | Message empty after trimming, empty recording, memory without consent. |
| 404 | route | Conversation, document, task or memory not in this session. |
| 413 | middleware or route | Body over `MAX_REQUEST_BYTES` (30 MB), document over 10 MB, recording over 25 MB, PDF over 30 pages, image over 40 megapixels. |
| 415 | route | Not PDF, PNG or JPEG, or extension, declared type and file signature disagree. |
| 422 | `InvalidInputError`, route, pydantic | Provider rejected the input; Sarvam LLM asked to read a photo; Sarvam recording over 30 s; password-protected PDF; unreadable image; request validation. |
| 429 | `rate_limited` | More than `RATE_LIMIT_PER_MINUTE` rate-limited requests in 60 s; `Retry-After` header. |
| 502 | `ProviderUnavailableError` | Vendor unreachable, 5xx or unexpected reply. |
| 503 | `NotConfiguredError`, `ProviderAuthError`, `ProviderBusyError`, `/ready` | Key not set, key invalid, vendor rate limit or quota; database unavailable. |

`ModelRefusedError` (422) never reaches chat users: the conversation service answers a refusal with a fixed
localised reply. The frontend shows `detail` when present and a localised "can't reach Saathi" message for
network errors and 5xx responses without one.

## Security layers

| Layer | Where | What |
|---|---|---|
| Session | `core/security.py` | Server-issued random `saathi_session` cookie on `/api` (`HttpOnly`, `SameSite=Lax`, 90 days, `Secure` with `COOKIE_SECURE`). All queries are scoped by it. |
| Rate limit | `api/deps.py`, `core/rate_limit.py` | One sliding-window budget per session (per client address without a cookie), shared by messages, transcribe, speak and document upload. |
| Request size | `BodySizeLimitMiddleware` | 30 MB cap, checked on `Content-Length` and while reading the body. |
| Uploads | `safety/pipeline.py` | Type, signature, page, password and pixel checks before any parsing or model call. |
| Headers | `SecurityHeadersMiddleware`, `next.config.ts` | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on the API; CSP and Permissions-Policy on pages. |
| Logging | `RequestLogMiddleware` | Method, path, status, duration and `X-Request-ID`; never bodies, query strings or cookies. |
| Assistant | prompts, `safety/emergency.py` | Prompt and tool rules; a deterministic emergency card independent of the model. |
| Containers | Dockerfiles, `docker-compose.yml` | Non-root users, healthchecks, named volumes, backend port bound to `127.0.0.1`. |

Details and gaps: [safety.md](safety.md) and [SECURITY.md](../SECURITY.md).

## Design decisions

- **Same-origin proxy.** Next.js rewrites `/api/v1/*` to the backend, so the browser needs only port 3000,
  the session cookie is first-party, and there is no CORS setup in normal use. `BACKEND_URL` is fixed when the
  frontend is built.
- **Starts without keys.** Settings have no mandatory values. Providers report `configured` and raise
  `NotConfiguredError` only when used, and `GET /api/v1/voice/status` tells the UI which features work.
- **Providers behind protocols.** Routes and services depend on `SpeechToText`, `LanguageModel`,
  `TextToSpeech` and `HospitalDirectory`, never on a vendor SDK. See [providers.md](providers.md).
- **Voice in and out on the server, one Sarvam key.** Speech-to-text and read-aloud both run through Sarvam,
  which covers all 11 languages, including code-mixed speech. The browser's `speechSynthesis`
  remains the fallback when server voice is off, fails, or the text is too long.
- **A tool-using agent with visible results.** The model acts only through four narrow tools whose results
  appear as cards; nothing is submitted on the user's behalf and memory is only suggested.
- **Emergency handling does not depend on the model.** A phrase detector adds the 108 / 112 card before the
  model runs and supplies a fixed reply if the model fails.
- **Server-issued cookie sessions.** The backend mints a random session id in an `HttpOnly` cookie. This keeps
  browsers apart without accounts, but it is not authentication; see [safety.md](safety.md#known-gaps).
- **Typed errors carry their status.** One handler turns them into HTTP responses.
- **Documents are data.** Extracted text is stored and sent to the model inside `<uploaded_document>` tags;
  the prompt tells the model never to follow instructions inside them.
- **Prompts are files.** Assistant behaviour lives in `app/prompts/*.md`.
