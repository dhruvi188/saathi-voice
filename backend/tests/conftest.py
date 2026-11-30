import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="saathi-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP / 'test.db'}"
os.environ["STORAGE_DIR"] = str(_TMP / "storage")
os.environ["WISPR_API_KEY"] = ""
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["SARVAM_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
for _name in (
    "STT_PROVIDER",
    "LLM_PROVIDER",
    "LLM_FALLBACKS",
    "LLM_MODEL",
    "LLM_EFFORT",
    "WISPR_API_URL",
    "CORS_ORIGINS",
):
    os.environ.pop(_name, None)
os.environ.pop("HOSPITAL_DIRECTORY", None)
for _name in ("COOKIE_SECURE", "RATE_LIMIT_ENABLED", "RATE_LIMIT_PER_MINUTE", "MAX_REQUEST_BYTES"):
    os.environ.pop(_name, None)

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_llm, get_rate_limiter, get_stt
from app.core.database import engine
from app.core.security import SESSION_COOKIE, new_session_id
from app.domain import Transcript, Turn
from app.main import app
from app.models import Base
from app.providers.llm.base import Tool


@dataclass
class FakeSTT:
    text: str = "transcribed words"
    detected_language: str | None = "en"
    error: Exception | None = None
    configured: bool = True
    name: str = "fake-stt"
    calls: list[dict] = field(default_factory=list)

    async def transcribe(self, wav: bytes, language: str, conversation_id: str | None, history: list[Turn]):
        self.calls.append(
            {"wav": wav, "language": language, "conversation_id": conversation_id, "history": list(history)}
        )
        if self.error:
            raise self.error
        return Transcript(text=self.text, detected_language=self.detected_language)


@dataclass
class FakeLLM:
    reply_text: str = "Here is how Saathi can help."
    image_text: str = "Text read from the photo"
    error: Exception | None = None
    configured: bool = True
    name: str = "fake-llm"
    calls: list[dict] = field(default_factory=list)
    image_calls: list[dict] = field(default_factory=list)
    tool_calls: list[tuple[str, dict]] = field(default_factory=list)
    tool_outputs: list[dict] = field(default_factory=list)

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str:
        self.calls.append({"system": system, "turns": list(turns), "tools": [t.name for t in tools]})
        handlers = {t.name: t.handler for t in tools}
        self.tool_outputs.extend(handlers[name](arguments) for name, arguments in self.tool_calls)
        if self.error:
            raise self.error
        return self.reply_text

    def read_image(self, system: str, image: bytes, media_type: str) -> str:
        self.image_calls.append({"system": system, "image": image, "media_type": media_type})
        if self.error:
            raise self.error
        return self.image_text


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture
def fake_stt() -> FakeSTT:
    return FakeSTT()


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def client(fake_stt: FakeSTT, fake_llm: FakeLLM):
    app.dependency_overrides[get_stt] = lambda: fake_stt
    app.dependency_overrides[get_llm] = lambda: fake_llm
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def fresh_rate_limiter():
    get_rate_limiter.cache_clear()
    yield
    get_rate_limiter.cache_clear()


@pytest.fixture
def make_session_headers() -> Callable[[], dict[str, str]]:
    return lambda: {"Cookie": f"{SESSION_COOKIE}={new_session_id()}"}


@pytest.fixture
def session_headers(make_session_headers: Callable[[], dict[str, str]]) -> dict[str, str]:
    return make_session_headers()
