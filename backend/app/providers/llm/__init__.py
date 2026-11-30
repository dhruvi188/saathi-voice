from collections.abc import Callable

from app.core.config import Settings
from app.providers.llm.anthropic import ClaudeLLM
from app.providers.llm.base import LanguageModel
from app.providers.llm.chat_completions import GEMINI, GROQ, SARVAM, ChatCompletionsLLM
from app.providers.llm.fallback import FallbackLLM

PROVIDERS: dict[str, Callable[[Settings], LanguageModel]] = {
    "anthropic": lambda s: ClaudeLLM(
        api_key=s.anthropic_api_key, model=s.llm_model, effort=s.llm_effort, timeout=s.llm_timeout_seconds
    ),
    "gemini": lambda s: ChatCompletionsLLM(
        GEMINI, s.gemini_api_key, s.gemini_url, s.gemini_model, s.gemini_reasoning, s.llm_timeout_seconds
    ),
    "groq": lambda s: ChatCompletionsLLM(
        GROQ, s.groq_api_key, s.groq_url, s.groq_model, s.groq_reasoning, s.llm_timeout_seconds
    ),
    "sarvam": lambda s: ChatCompletionsLLM(
        SARVAM, s.sarvam_api_key, s.sarvam_llm_url, s.sarvam_llm_model, s.sarvam_llm_reasoning, s.llm_timeout_seconds
    ),
}
KEY_NAMES = {
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
    "sarvam": "SARVAM_API_KEY",
}


def build_llm(settings: Settings) -> LanguageModel:
    names = [settings.llm_provider, *(n for n in settings.llm_fallbacks if n != settings.llm_provider)]
    choices = ", ".join(PROVIDERS)
    if settings.llm_provider not in PROVIDERS:
        raise ValueError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'. Choose one of: {choices}")
    unknown = [n for n in names if n not in PROVIDERS]
    if unknown:
        raise ValueError(f"Unknown provider '{unknown[0]}' in LLM_FALLBACKS. Choose from: {choices}")
    providers = [PROVIDERS[name](settings) for name in names]
    if len(providers) == 1:
        return providers[0]
    keys = " or ".join(dict.fromkeys(KEY_NAMES[name] for name in names))
    return FallbackLLM(providers, f"AI key not set. Add {keys} to .env so Saathi can answer.")
