# Runbook

How to get Ayushman Saathi running on your machine. Details and troubleshooting beyond this page are in
[docs/running-locally.md](docs/running-locally.md); every setting is in [docs/configuration.md](docs/configuration.md).

## 1. Get the code

From the zip: unzip it and open a terminal in the `ayushman-saathi` folder.

From GitHub:

```bash
git clone <repository URL> ayushman-saathi
cd ayushman-saathi
```

## 2. Start it with Docker (recommended)

You need Docker Desktop (or Docker Engine with Compose v2) running.

```bash
docker compose up --build
```

The first build takes a few minutes. Open **http://localhost:3000** in Chrome, Edge or Safari, allow the
microphone, and pick a language at the top. The app works without any keys: voice and AI answers show
"key not set", and everything else (hospital search, documents, journey, memory, emergency card) works.

Stop with `Ctrl+C` (or `docker compose down` if you started it with `-d`). Data is kept between runs;
`docker compose down --volumes` deletes it.

## 3. Turn on voice and AI answers

```bash
cp .env.example .env
```

Fill in `.env`, then run `docker compose up --build` again.

| Key | What it turns on | Where to get it |
|---|---|---|
| `SARVAM_API_KEY` | Speaking and listening in all 11 languages | dashboard.sarvam.ai |
| `GEMINI_API_KEY` and `GROQ_API_KEY` (either works alone) | Saathi's answers; Gemini also reads photos of documents. Both are free. | aistudio.google.com, console.groq.com |

Saathi answers with Gemini and switches to Groq when Gemini is busy or down. Free keys have tight rate limits, so
leave a few seconds between questions in a live demo.

Never commit `.env` or send it to anyone; `.gitignore` already keeps it out of Git.

## 4. Try it

1. **Talk to Saathi**: tap the mic, say in your language "My father needs a knee operation in Ahmedabad,
   which hospitals can we go to?", correct the transcript if needed, and listen to the reply.
2. **Emergency**: type "My mother is unconscious". The 108 / 112 card appears even with no AI key.
3. **Documents**: upload a PDF (a discharge summary or prescription) and tap "Explain this to me".
4. **Find hospitals**: search a city and a treatment, for example Chennai and கண்புரை (cataract).
5. **My journey**, **Get help** and **Privacy & memory**: add a task, look at the complaint draft flow, and
   download or delete your data.

Use made-up patient details only.

## Without Docker

Needs Python 3.12 (3.11 works) and Node.js 20 or newer.

```bash
make install                      # or: make install PYTHON=python3.11
make dev-backend                  # terminal 1: API on http://localhost:8000
make dev-frontend                 # terminal 2: app on http://localhost:3000
```

## Checks

```bash
make test                         # backend tests and frontend type check
make e2e-install && make e2e      # browser suite with a fake microphone and mock AI (no keys needed)
make evals                        # safety scenarios against a running backend with real keys
```

## If something goes wrong

| Problem | Fix |
|---|---|
| "Cannot connect to the Docker daemon" | Start Docker Desktop and wait until it says it is running. |
| Port 3000 or 8000 already in use | Stop the other app using it, then run `docker compose up --build` again. |
| "Key not set" after editing `.env` | Run `docker compose up --build` again so the containers pick up the keys. |
| Microphone does nothing | Allow the microphone for localhost in the browser's site settings. Recordings stop at 28 seconds. |
| Errors about missing database columns | Data from an older version: run `docker compose down --volumes` and start again. |
