# API

The backend serves JSON under `/api/v1`. In the browser, call it through the Next.js server
(`http://localhost:3000/api/v1/...`); the backend itself listens on port 8000. Interactive OpenAPI docs are at
`http://localhost:8000/docs`. Language codes are `en`, `hi`, `bn`, `mr`, `te`, `ta`, `gu`, `kn`, `ml`, `or` and `pa` everywhere (`GET /api/v1/languages`, [languages.md](languages.md)).

## Session cookie

Every `/api/*` request belongs to a session. A request without a valid `saathi_session` cookie gets a new
random session, returned as:

```
Set-Cookie: saathi_session=<43-character token>; Path=/api; Max-Age=7776000; HttpOnly; SameSite=Lax
```

`Secure` is added when `COOKIE_SECURE=true`. Browsers send the cookie back automatically (the frontend uses
`credentials: "same-origin"`). A cookie that does not match the token format is replaced with a new session.
All data below is scoped to the session; another session's ids return 404. With `curl`, keep the cookie with
`-c jar -b jar`.

## Rate limits

`POST /conversations/{id}/messages`, `POST /voice/transcribe`, `POST /voice/speak` and `POST /documents` share
one budget of `RATE_LIMIT_PER_MINUTE` requests (default 20) per session in a sliding 60-second window. A
request without a valid cookie is counted against its client address. Beyond the limit:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 37

{"detail": "Too many requests. Please wait a minute and try again."}
```

## Common headers and errors

- Every response carries `X-Request-ID` (the request's own value if it sent a valid one, otherwise a new id),
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`; `/api`
  responses also carry `Cache-Control: no-store`.
- Errors are `{"detail": "<message safe to show the user>"}`. Pydantic validation errors use FastAPI's
  standard 422 shape (`detail` is a list).
- Request bodies over 30 MB (`MAX_REQUEST_BYTES`) are rejected with 413 before they are read in full.
- Status codes and their causes: [architecture.md](architecture.md#error-handling).

## Health

### `GET /health`

Liveness. `200 {"status": "ok", "service": "ayushman-saathi-api"}`.

### `GET /ready`

Readiness: runs `SELECT 1` on the database. `200 {"status": "ready"}` or `503 {"status": "unavailable"}`.
Used by the backend container's healthcheck. Neither probe is under `/api`, so they set no cookie and are not
reachable through the Next.js proxy.

## Voice

### `GET /api/v1/voice/status`

Which providers are configured:

```json
{"voice": true, "ai": true, "tts": true, "voice_provider": "sarvam", "ai_provider": "anthropic", "tts_provider": "sarvam"}
```

### `POST /api/v1/voice/transcribe` (rate limited)

`multipart/form-data`:

| Field | Required | Notes |
|---|---|---|
| `audio` | yes | 16 kHz mono 16-bit WAV, at most 25 MB. Sarvam (default) accepts at most 30 seconds. |
| `language` | no | A supported language code (`GET /api/v1/languages`); default `en`. |
| `conversation_id` | no | Must belong to the session; its turns are passed to the provider as context. |

`200 {"text": "...", "detected_language": "gu-IN"}` (`detected_language` may be `null`).
Errors: 400 empty recording; 404 conversation not found; 413 over 25 MB; 422 recording over 30 s or rejected
by the provider; 429; 502; 503 key not set, invalid or provider busy.

### `POST /api/v1/voice/speak` (rate limited)

Body `{"text": "...", "language": "hi"}`; `text` is 1 to 1,500 characters. Returns `200` with
`Content-Type: audio/wav` and the audio bytes. Errors: 422 validation or provider rejection; 429; 502;
503 when `TTS_PROVIDER=browser` ("Server voice is off..."), the key is not set or invalid, or the provider is
busy. The frontend then reads the reply with the browser's `speechSynthesis`.

## Conversations

### `POST /api/v1/conversations`

Body `{"language": "gu"}` (default `en`). `200 {"id": "<uuid>", "language": "gu"}`.

### `GET /api/v1/conversations`

The session's conversations, most recently updated first, at most 100:

```json
[{"id": "<uuid>", "language": "hi", "title": "First 60 characters of the first user message",
  "created_at": "2026-11-30T10:00:00.000+00:00", "updated_at": "2026-11-30T10:05:12.345+00:00"}]
```

`title` is `"New conversation"` until the first message.

### `GET /api/v1/conversations/{conversation_id}`

```json
{"id": "<uuid>", "language": "hi", "messages": [{"role": "user", "content": "...", "cards": []},
  {"role": "assistant", "content": "...", "cards": [{"type": "emergency", "numbers": [...]}]}]}
```

Document-role messages are not included. 404 if not in this session.

### `DELETE /api/v1/conversations/{conversation_id}`

Deletes the conversation and its messages. Grievance drafts made in it are kept, with their conversation link
cleared. `200 {"deleted": true}`; 404 if not in this session.

### `POST /api/v1/conversations/{conversation_id}/messages` (rate limited)

```json
{"message": "My father needs a knee operation in Ahmedabad", "language": "en", "document_text": null}
```

| Field | Rules |
|---|---|
| `message` | 1 to 5,000 characters; 400 if only whitespace. |
| `language` | A supported language code, default `en`; the reply language. |
| `document_text` | Optional, at most 30,000 characters. Stored as a `document` message and sent to the model as untrusted data. |

Response:

```json
{"conversation_id": "<uuid>", "reply": "...", "language": "en", "cards": [ ... ], "emergency": false}
```

- `emergency` is `true` when the deterministic detector matched the message; `cards` then starts with an
  `emergency` card. If the model fails on such a message, the reply is a fixed localised emergency message and
  the status is still 200.
- A model refusal is answered with a fixed localised reply (200). An empty model answer is replaced by a fixed
  "couldn't finish that answer" reply.
- Errors: 404 conversation; 400 empty message; 422 validation; 429; 502; 503 key not set, invalid or busy.

#### Card union

Cards are produced by the emergency detector and the agent tools, stored with the assistant message, and
returned again by `GET /conversations/{id}`. TypeScript: `Card` in `frontend/lib/types.ts`.

| `type` | Shape |
|---|---|
| `emergency` | `{"type": "emergency", "numbers": [{"label": "Ambulance", "number": "108"}, {"label": "Emergency", "number": "112"}]}` |
| `hospitals` | `{"type": "hospitals", "query": {"city": "Ahmedabad", "treatment": "knee replacement" or null}, "items": [Hospital, ...], "data_label": "..."}` (at most 5 items) |
| `task_added` | `{"type": "task_added", "task": Task}` |
| `grievance_draft` | `{"type": "grievance_draft", "draft": Grievance}` |
| `memory_suggestion` | `{"type": "memory_suggestion", "content": "Father is 72 and has diabetes."}` (not saved until the user calls `POST /memory`) |

## Hospitals

### `GET /api/v1/hospitals?city=Ahmedabad&treatment=knee&limit=10`

| Query | Rules |
|---|---|
| `city` | Required, 1 to 100 characters. Names in any supported script and common aliases (Amdavad, Baroda, Bombay, Madras, Calcutta) match; close spellings match too. |
| `treatment` | Optional, at most 200 characters, matched to a specialty by keyword in any supported language. |
| `limit` | 1 to 50, default 10. |

```json
{"items": [Hospital, ...], "data_label": "Demo data for trying Saathi, not a real hospital list. ..."}
```

`Hospital`: `{id, name, address, city, district, state, phone, ownership ("public" | "private"), specialties
[], pmjay_empanelled, treatment_status ("verified" | "needs_confirmation" | "unavailable" | null), source
("demo")}`. `treatment_status` is `null` without a treatment, and `needs_confirmation` for every hospital in
the city when the treatment matches no specialty. An unknown city returns `items: []`. The demo directory is
fictional; see [providers.md](providers.md#hospital-directory).

## Journey

`Task`: `{id, title, status ("pending" | "done"), source ("user" | "saathi"), created_at, completed_at}`.

| Endpoint | Body | Response |
|---|---|---|
| `GET /api/v1/journey/tasks` | | `[Task, ...]`, oldest first, at most 200 |
| `POST /api/v1/journey/tasks` | `{"title": "..."}` (1 to 200 characters, trimmed) | `Task` with `source: "user"` |
| `PATCH /api/v1/journey/tasks/{task_id}` | `{"status": "done"}` and/or `{"title": "..."}` | `Task`; `completed_at` is set when it becomes `done` and cleared when it goes back to `pending` |
| `DELETE /api/v1/journey/tasks/{task_id}` | | `{"deleted": true}` |
| `GET /api/v1/journey/timeline` | | `[{"at": "...", "kind": "conversation" \| "document" \| "task_added" \| "task_done" \| "grievance", "title": "..."}]`, newest first, at most 50 |

404 for a task not in this session.

## Documents

### `POST /api/v1/documents` (rate limited)

`multipart/form-data` with `file`: PDF, PNG or JPEG, at most 10 MB. Extension, declared content type and file
signature must agree; PDFs must not need a password and may have at most 30 pages; images may have at most
40 megapixels.

```json
{"id": "<uuid>", "filename": "discharge.pdf", "media_type": "application/pdf",
 "extracted_text": "...", "created_at": "...",
 "note": "Extracted content is untrusted input; verify important details with the hospital."}
```

PDF text comes from PyMuPDF (at most 30,000 characters); photos are read by the LLM. Without an AI key a photo
is stored with a "key not set" text. Errors: 413 too large, too many pages or pixels; 415 unsupported type or
signature mismatch; 422 password-protected PDF, unreadable image, or a photo when no configured AI provider can read images; 429;
502; 503.

### `GET /api/v1/documents`

Newest first, at most 100: `[{"id", "filename", "media_type", "created_at", "preview"}]` with the first 160
characters of the text as `preview`.

### `GET /api/v1/documents/{document_id}`

`{"id", "filename", "media_type", "extracted_text", "created_at"}`. 404 if not in this session.

### `DELETE /api/v1/documents/{document_id}`

Deletes the row and the stored file. `{"deleted": true}`. Text already sent in a conversation stays in that
conversation.

## Grievances

### `GET /api/v1/grievances`

Drafts prepared by Saathi's `prepare_grievance` tool, newest first, at most 100. `Grievance`:

```json
{"id": 1, "hospital_name": "...", "patient_name": null, "incident_date": "last Monday",
 "issue_type": "asked_to_pay", "amount_charged": 15000, "summary": "...",
 "evidence_to_attach": ["Bill", "Ayushman card"], "missing_details": ["Patient name"],
 "where_to_submit": [{"channel": "Helpline", "detail": "Call 14555"}, {"channel": "Online", "detail": "cgrms.pmjay.gov.in"}],
 "created_at": "..."}
```

`issue_type` is one of `denied_treatment`, `asked_to_pay`, `missing_documents`, `poor_care`, `other`. Drafts
are never submitted by the app.

## Memory

Saved details are added to Saathi's system prompt (at most the 20 newest).

| Endpoint | Body | Response |
|---|---|---|
| `GET /api/v1/memory` | | `[{"id": 1, "content": "..."}]` |
| `POST /api/v1/memory` | `{"content": "...", "consent": true}` (1 to 1,000 characters) | `{"id": 1, "saved": true}`; 400 "Explicit consent is required" without `consent: true` |
| `DELETE /api/v1/memory/{memory_id}` | | `{"deleted": true}`; 404 if not in this session |
| `DELETE /api/v1/memory/all` | | `{"deleted": true}` |

## My data

### `GET /api/v1/me/export`

Everything stored for the session:

```json
{"conversations": [{"id", "language", "created_at", "updated_at", "messages": [{"role", "content", "cards", "created_at"}]}],
 "memories": [{"id", "content", "created_at"}], "tasks": [Task], "documents": [Document with extracted_text],
 "grievances": [Grievance]}
```

Exported messages include `document`-role messages. The frontend saves it as
`ayushman-saathi-data-<date>.json`.

### `DELETE /api/v1/me`

Deletes the session's conversations, messages, saved details, tasks, documents (rows and stored files) and
grievances. `{"deleted": true}`. The cookie stays valid and now points to an empty session.

## Reference

### `GET /api/v1/benefits`

Static general PM-JAY information:

```json
{"items": [{"title": "PM-JAY general coverage", "description": "...", "source_label": "General scheme information",
  "verification": "official_source_required"}]}
```

### `GET /api/v1/languages`

The supported languages, English first, from the backend language packs
([languages.md](languages.md)):

```json
[{"code": "en", "name": "English", "native_name": "English", "bcp47": "en-IN"},
 {"code": "or", "name": "Odia", "native_name": "ଓଡ଼ିଆ", "bcp47": "od-IN"}]
```

`bcp47` is the code sent to Sarvam (`od-IN` for Odia). Every `language` field in the API accepts exactly these
`code` values; anything else is a `422`.
