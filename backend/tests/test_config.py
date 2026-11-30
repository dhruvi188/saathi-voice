import pytest

from app.core.config import Settings
from app.providers.llm import build_llm
from app.providers.llm.anthropic import ClaudeLLM
from app.providers.stt import build_stt
from app.providers.stt.wispr import WisprFlowSTT
from app.providers.llm.chat_completions import ChatCompletionsLLM
from app.providers.llm.fallback import FallbackLLM
from app.providers.stt.sarvam import SarvamSTT
from app.providers.tts import build_tts
from app.providers.tts.browser import BrowserTTS
from app.providers.tts.sarvam import SarvamTTS


@pytest.mark.parametrize(
    "build, settings, match",
    [
        (build_stt, Settings(stt_provider="whisper"), "STT_PROVIDER 'whisper'"),
        (build_llm, Settings(llm_provider="openai"), "LLM_PROVIDER 'openai'"),
    ],
)
def test_unknown_provider_is_rejected(build, settings, match):
    with pytest.raises(ValueError, match=match):
        build(settings)


def test_default_providers_are_built_unconfigured_without_keys():
    stt = build_stt(Settings())
    llm = build_llm(Settings())

    tts = build_tts(Settings())

    assert isinstance(stt, SarvamSTT) and not stt.configured
    assert isinstance(llm, FallbackLLM) and not llm.configured and llm.name == "gemini"
    assert [provider.name for provider in llm._providers] == ["gemini", "groq"]
    assert isinstance(tts, SarvamTTS) and not tts.configured


def test_wispr_and_browser_providers_are_selectable():
    assert isinstance(build_stt(Settings(stt_provider="wispr")), WisprFlowSTT)
    assert isinstance(build_tts(Settings(tts_provider="browser")), BrowserTTS)
    assert isinstance(build_llm(Settings(llm_provider="sarvam", llm_fallbacks=())), ChatCompletionsLLM)


def test_unknown_tts_provider_raises():
    with pytest.raises(ValueError, match="TTS_PROVIDER"):
        build_tts(Settings(tts_provider="nope"))


def test_llm_fallbacks_follow_the_configured_order_without_duplicates():
    llm = build_llm(
        Settings(llm_provider="groq", llm_fallbacks=("gemini", "groq"), groq_api_key="g", gemini_api_key="m")
    )

    assert isinstance(llm, FallbackLLM)
    assert [p.name for p in llm._providers] == ["groq", "gemini"]
    assert llm.name == "groq"


def test_a_single_provider_is_not_wrapped():
    assert isinstance(build_llm(Settings(llm_fallbacks=())), ChatCompletionsLLM)
    assert isinstance(build_llm(Settings(llm_provider="anthropic", llm_fallbacks=())), ClaudeLLM)


def test_unknown_fallback_provider_raises():
    with pytest.raises(ValueError, match="'nope' in LLM_FALLBACKS"):
        build_llm(Settings(llm_fallbacks=("nope",)))


def test_llm_timeout_reaches_every_provider():
    llm = build_llm(Settings(llm_timeout_seconds=12.5, llm_fallbacks=("gemini", "groq", "sarvam")))

    assert all(provider._timeout == 12.5 for provider in llm._providers[1:])
