# Security

Ayushman Saathi is a prototype. Use fictional patient information only; it is not built or certified to hold
real health records.

## Reporting a vulnerability

Please report security problems privately, not in a public issue:

- Use GitHub's **Report a vulnerability** button on the repository's Security tab (private advisory), or
- email the maintainers listed on the repository profile with the subject `SECURITY: Ayushman Saathi`.

Include the affected version or commit, steps to reproduce, and the impact you expect. We aim to acknowledge
a report within 3 working days and to agree a fix and disclosure date with you. Please do not access other
people's data or degrade the service while testing.

## Data the app handles

| Data | Where it goes | Kept |
|---|---|---|
| Voice recordings | Browser → backend → speech-to-text provider (Sarvam by default, or Wispr Flow) | Not stored by the backend |
| Messages and replies | SQLite on the backend; message text goes to the language model provider | Until the user deletes it (`DELETE /api/v1/me`) or the volume is removed |
| Uploaded documents (PDF, PNG, JPEG) | Backend storage volume; photos go to the language model provider to read the text | Until the user deletes them |
| Saved details (memory) | SQLite, only with the user's explicit consent | Until the user deletes them |
| Reply text for read-aloud | Text-to-speech provider (Sarvam), or the browser's own voices | Not stored by the backend |

API keys are read from environment variables on the backend only. They are never sent to the browser,
returned in API responses or written to logs.

## What is protected

- **Session isolation.** Each browser gets a random session id (`secrets.token_urlsafe(32)`, 256 bits) in the
  `saathi_session` cookie, issued by the backend: `HttpOnly` (page scripts cannot read it), `SameSite=Lax`
  (not sent on cross-site form posts), `Path=/api`, 90-day lifetime, and `Secure` when `COOKIE_SECURE=true`.
  Every query is scoped to that session; ids that do not match the token format are replaced with a new
  session.
- **Rate limits.** Expensive endpoints (send message, transcribe, speak, document upload) allow
  `RATE_LIMIT_PER_MINUTE` requests (default 20) per session in a sliding 60-second window, and answer `429`
  with `Retry-After` beyond that. Requests without a valid session cookie share a limit per client address.
- **Request size.** Request bodies over 30 MB (`MAX_REQUEST_BYTES`) are rejected with `413` before they are
  read in full; documents are limited to 10 MB and recordings to 25 MB.
- **Upload checks.** Uploads must be PDF, PNG or JPEG, with extension, declared type and file signature all
  agreeing. PDFs must not need a password and may have at most 30 pages. Images may have at most
  40 megapixels, read from the file header without decoding the image.
- **Untrusted content.** Document text is passed to the model as data inside `<uploaded_document>` tags and the
  system prompt forbids following instructions in it. See [docs/safety.md](docs/safety.md).
- **HTTP headers.** The frontend sends a Content-Security-Policy (same-origin scripts and connections,
  `frame-ancestors 'none'`), `Permissions-Policy` (microphone and camera for this site only, no geolocation),
  `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY`. API responses
  also carry `Cache-Control: no-store`.
- **Logging.** The backend logs method, path, status, duration and a request id (`X-Request-ID`) per request.
  It never logs bodies, query strings, transcripts, documents, cookies or keys, and Uvicorn's access log is
  turned off in the container because it would include query strings.
- **Containers.** Both images run as non-root users; data lives in named Docker volumes. The backend port is
  published on `127.0.0.1` only; browsers reach the API through the Next.js server on port 3000.
- **Dependencies.** Dependabot proposes weekly updates for pip, npm, GitHub Actions and base images. CI runs
  `pip-audit -r backend/requirements.txt` and `npm audit --omit=dev --audit-level=critical`, both as blocking
  checks. Both currently report no known vulnerabilities (FastAPI 0.165.0 with Starlette 1.10.0,
  python-multipart 0.0.34, python-dotenv 1.2.4; postcss and sharp overridden to patched versions).

## What is not protected

- **No user accounts.** A session cookie is a bearer token: anyone who copies it can read that session's data.
  Clearing cookies starts a new, empty session; the old data stays until it is deleted.
- **Session ids are not signed or tracked server-side.** Any well-formed id is accepted, so a client can mint
  new sessions freely. The rate limit is a cost guard for normal clients, not protection against a determined
  attacker; put a gateway or WAF limit in front of a public deployment.
- **In-memory rate limits.** Counters live in one backend process and reset on restart; they are not shared
  across replicas.
- **HTTPS is not terminated by the app.** Serve it behind a TLS proxy and set `COOKIE_SECURE=true`.
- **No encryption at rest.** The SQLite file and uploaded files are stored unencrypted in the Docker volumes.
- **Third parties.** Audio, text and photos sent to Sarvam and Anthropic are handled under their own data
  policies.
- **Prompt-level safety.** The emergency card comes from a deterministic phrase detector, but it can miss
  emergencies described in other words; diagnosis refusal and the document-injection defence rely on the model
  and prompts. See the known gaps in [docs/safety.md](docs/safety.md).
- **CSP allows inline scripts and styles**, which Next.js needs without a nonce setup; it does not stop an
  injected inline script if one ever reached the page.
