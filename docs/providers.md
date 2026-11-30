# Providers

The backend depends on four outside capabilities: speech-to-text (STT), a language model (LLM), text-to-speech
(TTS) and a hospital directory. Routes and services depend only on the protocols in `providers/*/base.py`. A
registry turns an environment variable into an instance, so changing vendor is a configuration change plus, for
a new vendor, one new module.

| Capability | Setting | Default | Alternatives | Key |
|---|---|---|---|---|
| Speech-to-text | `STT_PROVIDER` | `sarvam` (Saaras v4) | `wispr` (Wispr Flow) | `SARVAM_API_KEY` / `WISPR_API_KEY` |
| Language model | `LLM_PROVIDER` + `LLM_FALLBACKS` | `gemini`, then `groq` | `anthropic`, `sarvam` | `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` / `GROQ_API_KEY` / `SARVAM_API_KEY` |
| Text-to-speech | `TTS_PROVIDER` | `sarvam` (Bulbul v3) | `browser` (device voice only) | `SARVAM_API_KEY` |
| Hospital directory | `HOSPITAL_DIRECTORY` | `demo` (fictional sample data) | — | none |

With one `SARVAM_API_KEY` the app listens and speaks in all 11 supported languages ([languages.md](languages.md)); with `GEMINI_API_KEY`
and `GROQ_API_KEY` (both free) it answers with Gemini and falls back to Groq.

## How it fits together

```mermaid
flowchart LR
    ENV["STT_PROVIDER / LLM_PROVIDER<br/>TTS_PROVIDER / HOSPITAL_DIRECTORY"] --> REG["build_* registries<br/>providers/*/__init__.py"]
    REG --> STT["SarvamSTT | WisprFlowSTT"]
    REG --> LLM["FallbackLLM: ClaudeLLM, then ChatCompletionsLLM<br/>(Gemini, Groq, Sarvam)"]
    REG --> TTS["SarvamTTS | BrowserTTS"]
    REG --> HOS["DemoHospitalDirectory"]
    DEPS["api/deps.py<br/>get_stt / get_llm / get_tts / get_hospitals (cached)"] --> REG
    ROUTES["routes and services"] -->|Depends| DEPS
    STT & LLM & TTS -->|raise| ERR["core/errors.py<br/>SaathiError subclasses"]
    ERR --> MAIN["main.py handler<br/>status + user-safe detail"]
```

- The `get_*` dependencies build each provider once per process (`lru_cache`) from `Settings`.
- Each provider exposes `name` and `configured`. `GET /api/v1/voice/status` returns them for STT, LLM and TTS so
  the UI can show which features are available.
- Providers never let vendor exceptions escape. They translate them into the classes in `app/core/errors.py`,
  which carry the HTTP status and a message safe to show the user. Sarvam's three adapters share one mapping
  (`app/providers/http_errors.py`, also used by Gemini and Groq): 401/403, an invalid-key code or an "API key" message → `ProviderAuthError`; 429, 402 or a quota
  code → `ProviderBusyError`; 400/413/422 → `InvalidInputError`; anything else → `ProviderUnavailableError`.

## Speech-to-text

```python
class SpeechToText(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    async def transcribe(
        self, wav: bytes, language: str, conversation_id: str | None, history: list[Turn]
    ) -> Transcript: ...
```

`wav` is 16 kHz mono 16-bit WAV produced by the browser; `language` is a supported language code; `history` holds the
conversation's user and assistant turns (documents excluded) for providers that use context. Both adapters send
recognition hints from `app/providers/stt/vocabulary.py`: the scheme terms (Ayushman Bharat, PM-JAY, Ayushman
Mitra, 14555, …), then the selected language's treatment words, native script first, up to Sarvam's limit of 50.
In a live test the Hindi hints turned a misheard "उठने" (getting up) back into "घुटने" (knee).

### Sarvam Saaras (`sarvam`, default)

`app/providers/stt/sarvam.py`:

- `POST https://api.sarvam.ai/speech-to-text`, header `api-subscription-key`, `multipart/form-data` with
  `file`, `model` (`SARVAM_STT_MODEL`, default `saaras:v4`), `mode` (`SARVAM_STT_MODE`, default `codemix`),
  `language_code` (the pack's code, such as `ta-IN` or `od-IN`) and `keyterms` (JSON array of the recognition hints).
- `codemix` keeps English words in Latin script and Indian-language words in their own script, which suits
  users who mix languages ("ઘૂંટણનું operation"). `transcribe` writes everything in the native script.
- Sarvam's synchronous API accepts at most 30 seconds of audio. The adapter rejects longer WAVs before calling
  Sarvam, and the frontend stops recording at 28 seconds.
- Response field `transcript` becomes `Transcript.text`; `language_code` becomes `detected_language`.

### Wispr Flow (`wispr`)

`app/providers/stt/wispr.py`:

- `POST https://platform-api.wisprflow.ai/api/v1/dash/api`, `Authorization: Bearer <WISPR_API_KEY>`, JSON body
  `{audio: <base64 WAV>, language: [code], properties: {}, context: {app, dictionary_context, conversation}}`.
  `conversation` carries the last 6 turns when a conversation exists.
- Limits: 25 MB and 6 minutes per request. API access is approval-gated (platform.wisprflow.ai > API Keys).

## Language model

```python
@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict
    handler: Callable[[dict], dict]


class LanguageModel(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str: ...

    def read_image(self, system: str, image: bytes, media_type: str) -> str: ...
```

- `reply` runs the whole tool loop inside the provider: the model may call any `Tool`, the provider executes
  its `handler` locally, sends the result back and repeats (at most 5 model calls), then returns the final
  text. The tools themselves (`app/services/agent_tools.py`) are provider-neutral: hospital search, adding a
  journey task, preparing a grievance draft and suggesting a memory. A handler that raises
  `InvalidInputError` is returned to the model as a tool error instead of failing the request.
- `read_image` transcribes a photographed document with `prompts/document_reader.md`.
- A refusal raises `ModelRefusedError`; the conversation service replaces it with a fixed safe reply.

### Anthropic Claude (`anthropic`, optional)

`app/providers/llm/anthropic.py` uses the official `anthropic` SDK: model `LLM_MODEL` (default
`claude-opus-5-5`), `output_config.effort` from `LLM_EFFORT` (default `low`), tools with `strict: true`
schemas, and the server-side refusal fallback (`betas=["server-side-fallback-2026-07-01"]`,
`fallbacks="default"`). During a tool loop the assistant content is sent back unchanged (it includes thinking
blocks) and all tool results go back in one user message. Photos are sent as base64 image blocks.
Errors: `AuthenticationError` → `ProviderAuthError`; `BadRequestError` → `InvalidInputError`;
`RateLimitError` → `ProviderBusyError`; other API or connection errors → `ProviderUnavailableError`.

### Gemini, Groq and Sarvam-105B (`gemini`, `groq`, `sarvam`)

`app/providers/llm/chat_completions.py` is one adapter for any OpenAI-style chat-completions API; each vendor is a
`ChatEndpoint` (name, key variable, auth header, vision support, schema keywords to drop):

| Provider | URL | Auth | Default model | Photos |
|---|---|---|---|---|
| `gemini` | `generativelanguage.googleapis.com/v1beta/openai/chat/completions` | `Authorization: Bearer` | `gemini-flash-lite-latest` | yes |
| `groq` | `api.groq.com/openai/v1/chat/completions` | `Authorization: Bearer` | `openai/gpt-oss-20b` | no |
| `sarvam` | `api.sarvam.ai/v1/chat/completions` | `api-subscription-key` | `sarvam-105b` | no |

- Tools go out as `{"type": "function", "function": {name, description, parameters}}` with `tool_choice: "auto"`;
  calls come back in `message.tool_calls` with JSON-string arguments and results go back as `role: "tool"`
  messages, for at most 5 model calls. Invalid JSON arguments or an unknown tool become a tool error the model can
  recover from. Gemini's schemas drop `additionalProperties`, which its function declarations do not accept.
- `reasoning_effort` is sent only when set (`SARVAM_LLM_REASONING` defaults to `low`; Gemini and Groq to unset).
- `finish_reason: "content_filter"` raises `ModelRefusedError`.
- Photos go to Gemini as an inline `image_url` data URL. Groq and Sarvam raise `UnsupportedFeatureError`.

### Failover (`app/providers/llm/fallback.py`)

When more than one provider is listed (`LLM_PROVIDER` then `LLM_FALLBACKS`, default `gemini`
then `groq`), `build_llm` returns a `FallbackLLM`:

- Providers without a key are skipped; `GET /api/v1/voice/status` reports the first configured one as
  `ai_provider`. With none configured the error names every key.
- A provider that raises `ProviderUnavailableError`, `ProviderBusyError`, `ProviderAuthError` or
  `NotConfiguredError` hands the request to the next one, and the switch is logged.
- It does not fall over once a tool that changes something has run in that request (`add_journey_task`,
  `prepare_grievance`), so a task or complaint draft is never created twice. Read-only tools (`search_hospitals`,
  `suggest_memory`, marked `read_only=True`) may run again on the next provider; duplicate cards are dropped before
  the reply is stored. In a live test this let a Gemini rate limit after a hospital search finish on Groq instead
  of failing.
- Each AI call waits at most `LLM_TIMEOUT_SECONDS` (default 30) before it counts as failed.
- It never retries a `ModelRefusedError` on another model, or an `InvalidInputError` that would fail the same way.
- Photo reading also moves past providers that cannot read images.

## Text-to-speech

```python
class TextToSpeech(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    async def synthesize(self, text: str, language: str) -> bytes: ...
```

`POST /api/v1/voice/speak` returns the WAV bytes. When `configured` is false (no key, or `TTS_PROVIDER=browser`)
the frontend reads replies with the browser's `speechSynthesis` instead, and it falls back to the browser voice
whenever a server call fails. Many devices have no Gujarati browser voice, which is the main reason for the
server provider.

### Sarvam Bulbul (`sarvam`, default)

`app/providers/tts/sarvam.py`: `POST https://api.sarvam.ai/text-to-speech`, header `api-subscription-key`, JSON
`{text, language_code, model, pace: 0.95, speaker?}` with `model` from `SARVAM_TTS_MODEL` (default `bulbul:v3`)
and an optional `SARVAM_TTS_SPEAKER` (the model default when empty). The response `audios[0]` is base64 WAV.
Text is capped at 1,500 characters per request (Sarvam allows 2,500).

## Hospital directory

`app/providers/hospitals/` defines `HospitalDirectory.search(city, treatment, limit)`. The only implementation,
`demo`, loads fictional hospitals from `app/data/demo_hospitals.json`; every response carries a `data_label`
saying it is sample data to be confirmed on hospitals.pmjay.gov.in or with the hospital's Ayushman Mitra.
Treatment words from every language pack map to specialties (for example "knee operation", "घुटना" and
"ઘૂંટણ" → orthopaedics), and each result reports whether that treatment is `verified`, `unavailable` or
`needs_confirmation` at that hospital. A real directory (an official dataset or partner API) plugs in as another
implementation without touching routes or tools.

## Adding a provider

Example: a third STT vendor, `acme`.

1. **Write the adapter** in `backend/app/providers/stt/acme.py`: `name = "acme"`, a `configured` property,
   and `async transcribe(...)` returning a `Transcript`. Accept an optional `transport` (or client) argument so
   tests can inject a fake.
2. **Translate failures.** Not configured → `NotConfiguredError` naming the env var; auth → `ProviderAuthError`;
   rejected audio → `InvalidInputError`; rate limits → `ProviderBusyError`; network errors and 5xx →
   `ProviderUnavailableError`. Messages must be safe to show a user, say what to do next, and never include the
   vendor's raw error text.
3. **Add settings** (`acme_api_key`, …) to `Settings` in `app/core/config.py` and read them in `get_settings()`.
4. **Register it** in `PROVIDERS` in `app/providers/stt/__init__.py`.
5. **Pass the variables through Docker** (`docker-compose.yml`) and add them to `.env.example`.
6. **Test it** under `backend/tests/providers/` with a fake transport: success, missing key, auth failure,
   rejected input, network error.
7. **Document it** here and in [configuration.md](configuration.md).
8. **Switch** with `STT_PROVIDER=acme` and restart; `GET /api/v1/voice/status` reports `"voice_provider": "acme"`.

LLM, TTS and hospital-directory providers follow the same steps against their own protocol and registry. An
LLM provider must run the tool loop and implement `read_image`; if the vendor cannot read images, raise
`InvalidInputError` telling the user to upload a PDF instead.

## When a vendor gets expensive or goes down

- **Swap vendors** with one setting and a restart: `STT_PROVIDER=wispr`, `LLM_PROVIDER=gemini`,
  `TTS_PROVIDER=browser`. No route, service or frontend change is needed.
- **Reduce LLM cost without swapping:** a smaller `LLM_MODEL`, `LLM_EFFORT=low`, or `SARVAM_LLM_REASONING=`
  (reasoning off).
- **Turn a feature off** by clearing its key. The app keeps running: without a voice key users type; without an
  AI key chat says "AI key not set" while PDFs, memory, journey, hospital search and the benefits guide still
  work; without a TTS key replies are read by the browser.
- **During an outage** the AI fails over automatically to the next provider with a key (see Failover above).
  Voice has no automatic failover: Sarvam failures become 502 or 503 with a message asking the user to retry or
  type, and replies fall back to the browser voice. The emergency card (108 / 112) does not depend on any
  provider.
