# Ayushman Saathi

A voice-first healthcare companion that helps Indian families use Ayushman Bharat PM-JAY. People speak or type
in any of 11 Indian languages (Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Odia, Punjabi or English; mixing is fine) and hear the answer read back. Saathi explains benefits and
documents, finds hospitals, keeps a checklist of next steps, and drafts a complaint when a hospital refuses
covered treatment or asks for money.

It is a prototype: use fictional patient information only.

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine with Compose v2)
running, Git, and Chrome, Edge or Safari for the microphone.

```bash
git clone <this repository's URL> ayushman-saathi
cd ayushman-saathi
docker compose up --build
```

Open http://localhost:3000. The first build takes a few minutes. The app starts without any keys or `.env` file;
features that need a key show a "key not set" message. To turn on voice and AI answers:

```bash
cp .env.example .env   # add the keys below, then:
docker compose up --build
```

Stop with `Ctrl+C`, or `docker compose down` if it runs in the background (`docker compose up --build -d`).
Data survives restarts; `docker compose down --volumes` (or `make reset`) wipes it.

| Variable | Used for |
|---|---|
| `SARVAM_API_KEY` | Speech-to-text (Saaras v4) and read-aloud (Bulbul v3) in all 11 languages. One key covers both. dashboard.sarvam.ai |
| `GEMINI_API_KEY` | Saathi's answers and reading photographed documents with Gemini (`gemini-flash-lite-latest`, free tier). aistudio.google.com |
| `GROQ_API_KEY` | Backup answers when Gemini is busy or down (`openai/gpt-oss-20b`, free tier). console.groq.com |
| `ANTHROPIC_API_KEY` | Optional: Claude instead (`LLM_PROVIDER=anthropic`). console.anthropic.com |
| `WISPR_API_KEY` | Optional: Wispr Flow speech-to-text instead of Sarvam (`STT_PROVIDER=wispr`). |

Saathi answers with Gemini and moves to Groq when Gemini is busy, rate-limited or down (`LLM_PROVIDER=gemini`,
`LLM_FALLBACKS=groq`); either key alone is enough. Claude and Sarvam-105B are optional providers. All settings:
[docs/configuration.md](docs/configuration.md). Without Docker: [docs/running-locally.md](docs/running-locally.md).

## Features

- **Voice:** tap the mic and speak; recording stops at 28 seconds with a visible timer. The transcript can be
  corrected before it sends itself after 3 seconds. Replies are read aloud by Sarvam, or by the browser's
  voice when server voice is off.
- **Guidance:** short spoken answers about PM-JAY coverage, cards and helplines, with no diagnosis, no
  prescriptions and no eligibility promises. Past conversations can be reopened or deleted.
- **Documents:** upload a PDF or photo of a prescription, bill or discharge summary; Saathi explains it in plain
  words. Documents stay in My documents until deleted.
- **Hospitals:** search by city and treatment in any supported language, or ask Saathi. The directory is
  fictional demo data and every result says so.
- **Journey:** a checklist of next steps that you or Saathi add, and a timeline of conversations, documents,
  tasks and complaints.
- **Help and grievances:** Saathi drafts a complaint with the details and evidence needed, and shows where to
  submit it (14555, cgrms.pmjay.gov.in). It never submits anything itself.
- **Privacy:** details are remembered only when you tap Save on Saathi's suggestion; download or delete all
  your data at any time.
- **Safety:** an emergency described in any of the 11 languages shows the 108 / 112 card even if the AI is down.
- **Accessibility:** the whole UI in all 11 languages, with the picker showing each in its own script; screen-reader announcements, visible focus,
  44 px touch targets, reduced motion, and a 360 px mobile layout with a More sheet.

## How it works

The browser records 16 kHz mono WAV and sends it through the Next.js server, which proxies `/api/v1/*` to the
FastAPI backend. The backend transcribes it (Sarvam), checks for emergency phrases, and runs Claude with
Saathi's rules, the user's saved details and four tools (hospital search, journey task, grievance draft,
memory suggestion). Tool results come back as cards next to the reply, which is read aloud through Sarvam.
Sessions are an `HttpOnly` cookie issued by the backend. Speech-to-text, the language model, text-to-speech and
the hospital directory are providers chosen by environment variables.

Diagrams and details: [docs/architecture.md](docs/architecture.md).

## Repository layout

```
backend/
  app/
    api/         FastAPI routes and dependencies (session, rate limit, providers)
    core/        settings, database, sessions, rate limiter, logging, errors
    providers/   speech-to-text, language model, text-to-speech, hospital directory
    services/    conversations, agent tools, documents, journey, grievances, privacy
    safety/      emergency detector, input and upload checks
    prompts/     system and document-reader prompts
    data/        demo hospital directory
  evals/         safety scenarios run against a live backend
  tests/
e2e/             browser suite: Playwright flows, mock Sarvam and Claude servers, runner script
frontend/
  app/           Next.js App Router entry
  components/    tab panels, navigation, chat; cards/ for reply cards
  hooks/         voice chat and data hooks
  lib/           API client, voice capture and playback, translations, types
docs/
```

## Documentation

- [Runbook](RUNBOOK.md): run it from the zip or GitHub in a few steps, keys, quick checks
- [Architecture](docs/architecture.md): components, voice and tool flows, data model, errors, design decisions
- [API](docs/api.md): every endpoint, the session cookie, rate limits and the card types
- [Configuration](docs/configuration.md): environment variables
- [Languages](docs/languages.md): the 11 languages, language packs, how to add one, review status
- [Providers](docs/providers.md): Sarvam, Claude, Wispr and the hospital directory, and how to swap or add one
- [Safety and privacy](docs/safety.md): assistant and tool rules, emergency layer, documents, memory, known gaps
- [Running locally](docs/running-locally.md): Docker and no-Docker setup, tests, evals, troubleshooting
- [Security](SECURITY.md): reporting a vulnerability, data handled, what is and isn't protected
- [Contributing](CONTRIBUTING.md): setup, tests, style, pull request checklist
- [Changelog](CHANGELOG.md)

## Testing

```bash
make test                                   # backend pytest + frontend type check
make lint                                   # black --check backend
cd frontend && npx next build
make e2e-install && make e2e                # browser suite with a fake mic and mock vendors (no keys)
.venv/bin/python backend/evals/run_evals.py # safety evals against a running backend with real keys
```

## Limitations

- General scheme information only; it does not verify individual eligibility or hospital packages, and the
  hospital directory is fictional demo data.
- No user accounts: a session is a browser cookie. Use fictional patient information only.
- Recordings are limited to about 30 seconds each with Sarvam.
- Photo reading needs Gemini (or Claude); with only a Groq key, only PDFs can be read.
- Free Gemini and Groq keys have tight rate limits; very fast back-to-back questions can get "busy, try again".
- Rate limits are kept in memory in one backend process.
