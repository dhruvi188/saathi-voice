import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./ayushman_saathi.db"
    storage_dir: Path = Path("./storage")
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:3000"])
    cookie_secure: bool = False
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 20
    max_request_bytes: int = 30 * 1024 * 1024
    stt_provider: str = "sarvam"
    wispr_api_key: str = ""
    wispr_api_url: str = "https://platform-api.wisprflow.ai/api/v1/dash/api"
    llm_provider: str = "gemini"
    anthropic_api_key: str = ""
    llm_model: str = "claude-opus-5-5"
    llm_effort: str = "low"
    llm_timeout_seconds: float = 30.0
    llm_fallbacks: tuple[str, ...] = ("groq",)
    gemini_api_key: str = ""
    gemini_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    gemini_model: str = "gemini-flash-lite-latest"
    gemini_reasoning: str = ""
    groq_api_key: str = ""
    groq_url: str = "https://api.groq.com/openai/v1/chat/completions"
    groq_model: str = "openai/gpt-oss-20b"
    groq_reasoning: str = ""
    hospital_directory: str = "demo"
    tts_provider: str = "sarvam"
    sarvam_api_key: str = ""
    sarvam_tts_url: str = "https://api.sarvam.ai/text-to-speech"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = ""
    sarvam_stt_url: str = "https://api.sarvam.ai/speech-to-text"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_stt_mode: str = "codemix"
    sarvam_llm_url: str = "https://api.sarvam.ai/v1/chat/completions"
    sarvam_llm_model: str = "sarvam-105b"
    sarvam_llm_reasoning: str = "low"


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@lru_cache
def get_settings() -> Settings:
    defaults = Settings()
    return Settings(
        database_url=os.getenv("DATABASE_URL", defaults.database_url),
        storage_dir=Path(os.getenv("STORAGE_DIR", str(defaults.storage_dir))),
        cors_origins=os.getenv("CORS_ORIGINS", ",".join(defaults.cors_origins)).split(","),
        cookie_secure=_flag("COOKIE_SECURE", defaults.cookie_secure),
        rate_limit_enabled=_flag("RATE_LIMIT_ENABLED", defaults.rate_limit_enabled),
        rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", defaults.rate_limit_per_minute)),
        max_request_bytes=int(os.getenv("MAX_REQUEST_BYTES", defaults.max_request_bytes)),
        stt_provider=os.getenv("STT_PROVIDER", defaults.stt_provider),
        wispr_api_key=os.getenv("WISPR_API_KEY", ""),
        wispr_api_url=os.getenv("WISPR_API_URL", defaults.wispr_api_url),
        llm_provider=os.getenv("LLM_PROVIDER", defaults.llm_provider),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", defaults.llm_model),
        llm_effort=os.getenv("LLM_EFFORT", defaults.llm_effort),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", defaults.llm_timeout_seconds)),
        llm_fallbacks=tuple(
            name.strip()
            for name in os.getenv("LLM_FALLBACKS", ",".join(defaults.llm_fallbacks)).split(",")
            if name.strip()
        ),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_url=os.getenv("GEMINI_URL", defaults.gemini_url),
        gemini_model=os.getenv("GEMINI_MODEL", defaults.gemini_model),
        gemini_reasoning=os.getenv("GEMINI_REASONING", defaults.gemini_reasoning),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_url=os.getenv("GROQ_URL", defaults.groq_url),
        groq_model=os.getenv("GROQ_MODEL", defaults.groq_model),
        groq_reasoning=os.getenv("GROQ_REASONING", defaults.groq_reasoning),
        hospital_directory=os.getenv("HOSPITAL_DIRECTORY", defaults.hospital_directory),
        tts_provider=os.getenv("TTS_PROVIDER", defaults.tts_provider),
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        sarvam_tts_url=os.getenv("SARVAM_TTS_URL", defaults.sarvam_tts_url),
        sarvam_tts_model=os.getenv("SARVAM_TTS_MODEL", defaults.sarvam_tts_model),
        sarvam_tts_speaker=os.getenv("SARVAM_TTS_SPEAKER", defaults.sarvam_tts_speaker),
        sarvam_stt_url=os.getenv("SARVAM_STT_URL", defaults.sarvam_stt_url),
        sarvam_stt_model=os.getenv("SARVAM_STT_MODEL", defaults.sarvam_stt_model),
        sarvam_stt_mode=os.getenv("SARVAM_STT_MODE", defaults.sarvam_stt_mode),
        sarvam_llm_url=os.getenv("SARVAM_LLM_URL", defaults.sarvam_llm_url),
        sarvam_llm_model=os.getenv("SARVAM_LLM_MODEL", defaults.sarvam_llm_model),
        sarvam_llm_reasoning=os.getenv("SARVAM_LLM_REASONING", defaults.sarvam_llm_reasoning),
    )
