from dataclasses import dataclass, field

import pytest

from app.core.errors import (
    InvalidInputError,
    ModelRefusedError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
    UnsupportedFeatureError,
)
from app.domain import Turn
from app.providers.llm.base import Tool
from app.providers.llm.fallback import FallbackLLM

MISSING = "AI key not set. Add A_KEY or B_KEY to .env so Saathi can answer."
TURNS = [Turn("user", "hello")]


@dataclass
class Model:
    name: str
    configured: bool = True
    reply_text: str = "ok"
    error: Exception | None = None
    call_tool: str | None = None
    image_error: Exception | None = None
    calls: int = 0
    seen_tools: list[str] = field(default_factory=list)

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str:
        self.calls += 1
        self.seen_tools = [t.name for t in tools]
        if self.call_tool:
            next(t for t in tools if t.name == self.call_tool).handler({})
        if self.error:
            raise self.error
        return f"{self.name}:{self.reply_text}"

    def read_image(self, system: str, image: bytes, media_type: str) -> str:
        self.calls += 1
        if self.image_error:
            raise self.image_error
        return f"{self.name}:text"


def tool(executions: list[str]) -> Tool:
    return Tool("add_journey_task", "add", {"type": "object"}, lambda args: executions.append("ran") or {"ok": True})


@pytest.mark.parametrize(
    "error",
    [ProviderUnavailableError("x"), ProviderBusyError("x"), ProviderAuthError("x"), NotConfiguredError("x")],
    ids=lambda e: type(e).__name__,
)
def test_retryable_failure_moves_to_the_next_provider(error):
    first, second = Model("a", error=error), Model("b")

    assert FallbackLLM([first, second], MISSING).reply("s", TURNS, []) == "b:ok"
    assert first.calls == second.calls == 1


def test_unconfigured_providers_are_skipped_and_name_reports_the_first_configured():
    first, second = Model("a", configured=False), Model("b")
    llm = FallbackLLM([first, second], MISSING)

    assert llm.name == "b" and llm.configured
    assert llm.reply("s", TURNS, []) == "b:ok"
    assert first.calls == 0


def test_nothing_configured_names_every_key():
    llm = FallbackLLM([Model("a", configured=False), Model("b", configured=False)], MISSING)

    assert not llm.configured and llm.name == "a"
    with pytest.raises(NotConfiguredError, match="A_KEY or B_KEY"):
        llm.reply("s", TURNS, [])


@pytest.mark.parametrize("error", [ModelRefusedError("no"), InvalidInputError("bad")], ids=["refusal", "invalid"])
def test_refusals_and_bad_input_are_not_retried_on_another_model(error):
    first, second = Model("a", error=error), Model("b")

    with pytest.raises(type(error)):
        FallbackLLM([first, second], MISSING).reply("s", TURNS, [])
    assert second.calls == 0


def test_no_fallback_once_a_tool_has_run_so_actions_are_not_repeated():
    executions: list[str] = []
    first = Model("a", call_tool="add_journey_task", error=ProviderUnavailableError("down"))
    second = Model("b")

    with pytest.raises(ProviderUnavailableError):
        FallbackLLM([first, second], MISSING).reply("s", TURNS, [tool(executions)])
    assert executions == ["ran"]
    assert second.calls == 0


def test_tools_reach_the_provider_and_still_work():
    executions: list[str] = []
    model = Model("a", call_tool="add_journey_task")

    assert FallbackLLM([model, Model("b")], MISSING).reply("s", TURNS, [tool(executions)]) == "a:ok"
    assert model.seen_tools == ["add_journey_task"] and executions == ["ran"]


def test_photo_reading_moves_past_a_provider_without_vision():
    first = Model("a", image_error=UnsupportedFeatureError("no photos"))

    assert FallbackLLM([first, Model("b")], MISSING).read_image("s", b"img", "image/png") == "b:text"


def test_photo_reading_reports_the_last_error_when_nobody_can_read_it():
    llm = FallbackLLM([Model("a", image_error=UnsupportedFeatureError("no photos"))], MISSING)

    with pytest.raises(UnsupportedFeatureError):
        llm.read_image("s", b"img", "image/png")


def test_photo_reading_reports_a_busy_provider_rather_than_one_without_vision():
    busy = Model("a", image_error=ProviderBusyError("busy"))
    blind = Model("b", image_error=UnsupportedFeatureError("no photos"))

    with pytest.raises(ProviderBusyError):
        FallbackLLM([busy, blind], MISSING).read_image("s", b"img", "image/png")


def test_fallback_is_allowed_after_only_read_only_tools_ran():
    looked_up: list[str] = []
    search = Tool(
        "search_hospitals", "find", {"type": "object"}, lambda args: looked_up.append("x") or {}, read_only=True
    )
    first = Model("a", call_tool="search_hospitals", error=ProviderBusyError("rate limited"))
    second = Model("b")

    assert FallbackLLM([first, second], MISSING).reply("s", TURNS, [search]) == "b:ok"
    assert looked_up == ["x"] and second.calls == 1


def test_read_only_flag_survives_the_tracking_wrapper():
    seen: list[Tool] = []

    class Spy(Model):
        def reply(self, system, turns, tools):
            seen.extend(tools)
            return "ok"

    search = Tool("search_hospitals", "find", {"type": "object"}, lambda args: {}, read_only=True)
    FallbackLLM([Spy("a"), Model("b")], MISSING).reply("s", TURNS, [search])

    assert seen[0].read_only is True
