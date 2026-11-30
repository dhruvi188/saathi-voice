# Contributing

Thanks for helping improve Ayushman Saathi. Use fictional patient information only, in code, tests and
screenshots.

## Setup

Requirements: Python 3.12, Node.js 22 (20 works locally), Docker with Compose v2.

```bash
make install          # .venv with backend dev dependencies, frontend node_modules
make dev-backend      # FastAPI on :8000 with reload
make dev-frontend     # Next.js on :3000, proxies /api/v1 to :8000
```

Or run everything in containers with `make up` (`docker compose up --build`); `make down` stops it and
`make reset` also deletes the data volumes. No `.env` is needed; copy `.env.example` to `.env` to add keys.
Details: [docs/running-locally.md](docs/running-locally.md) and [docs/configuration.md](docs/configuration.md).

Optional: install the git hooks once with `pip install pre-commit && pre-commit install`. They run black,
whitespace and YAML checks, and block committed private keys.

## Tests

```bash
make test             # backend pytest + frontend type check
make lint             # black --check backend
make audit            # npm audit of production dependencies
cd frontend && npx next build
make e2e              # browser suite with a fake microphone and mock vendors (run make e2e-install once)
```

To check assistant behaviour against a real model, run the safety evals against a running backend with keys
set: `.venv/bin/python backend/evals/run_evals.py` (see [docs/running-locally.md](docs/running-locally.md#safety-evals)).

Backend tests run against a temporary SQLite database with fake speech and language providers
(`backend/tests/conftest.py`); they make no network calls. Get a session through the `session_headers`
fixture (or `make_session_headers` when a test needs two sessions) rather than writing cookie or header names
into tests.

## Style

- Python: black with line length 120 (`make format`), absolute imports, type hints on parameters and returns,
  no comments or docstrings except text FastAPI or pydantic shows at runtime.
- Catch the narrowest exception you can, and only where you can handle it. Errors shown to users carry no raw
  exception text and say what to do next.
- Settings come from environment variables through `app/core/config.py` only; every setting has a default
  that lets the app start without a `.env`.
- Assistant behaviour lives in `backend/app/prompts/*.md`; providers sit behind the protocols in
  `backend/app/providers/`.
- Frontend: TypeScript strict, components in `frontend/components`, API calls through `frontend/lib/api.ts`.

## Pull request checklist

- [ ] One concern per pull request, with a description of what changed and why.
- [ ] Tests added or updated; `make test`, `make lint` and `npx next build` pass.
- [ ] `docker compose up --build` still starts the app on http://localhost:3000 with no `.env`.
- [ ] No keys, real patient data, recordings or documents committed.
- [ ] Logs added only at real decision points, and never with message text, transcripts, documents, cookies
      or keys.
- [ ] Docs updated where behaviour, settings or API changed (`docs/`, `README.md`, `.env.example`), and an
      entry added to `CHANGELOG.md`.
- [ ] New dependencies are pinned, justified in the description, and pass `pip-audit` / `npm audit`.
