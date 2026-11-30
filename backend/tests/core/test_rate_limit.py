import pytest

from app.api.deps import RATE_LIMITED, get_rate_limiter
from app.core.rate_limit import SlidingWindowLimiter
from app.main import app


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def limit_to():
    def apply(limit: int) -> None:
        limiter = SlidingWindowLimiter(limit, window_seconds=60, enabled=True)
        app.dependency_overrides[get_rate_limiter] = lambda: limiter

    return apply


EXPENSIVE = [
    ("post", "/api/v1/conversations/missing/messages", {"json": {"message": "hi"}}),
    ("post", "/api/v1/voice/transcribe", {"files": {"audio": ("clip.wav", b"RIFF", "audio/wav")}}),
    ("post", "/api/v1/voice/speak", {"json": {"text": "hello", "language": "en"}}),
    ("post", "/api/v1/documents", {"files": {"file": ("a.pdf", b"%PDF-", "application/pdf")}}),
]


@pytest.mark.parametrize("method, path, body", EXPENSIVE)
def test_expensive_endpoints_return_429_with_retry_after(client, session_headers, limit_to, method, path, body):
    limit_to(1)
    client.request(method, path, headers=session_headers, **body)

    response = client.request(method, path, headers=session_headers, **body)

    assert response.status_code == 429
    assert response.json() == {"detail": RATE_LIMITED}
    assert 1 <= int(response.headers["retry-after"]) <= 60


def test_limit_is_per_session(client, session_headers, make_session_headers, limit_to, fake_llm):
    limit_to(2)
    conversation_id = client.post("/api/v1/conversations", json={}, headers=session_headers).json()["id"]
    path = f"/api/v1/conversations/{conversation_id}/messages"

    statuses = [client.post(path, json={"message": "hi"}, headers=session_headers).status_code for _ in range(3)]

    assert statuses == [200, 200, 429]
    assert len(fake_llm.calls) == 2
    other = client.post(
        "/api/v1/conversations/missing/messages", json={"message": "hi"}, headers=make_session_headers()
    )
    assert other.status_code == 404


def test_dropping_the_cookie_does_not_reset_the_limit(client, limit_to):
    limit_to(1)
    client.post("/api/v1/conversations/missing/messages", json={"message": "hi"})
    client.cookies.clear()

    response = client.post("/api/v1/conversations/missing/messages", json={"message": "hi"})

    assert response.status_code == 429


def test_cheap_endpoints_are_not_limited(client, session_headers, limit_to):
    limit_to(1)

    statuses = {client.get("/api/v1/memory", headers=session_headers).status_code for _ in range(3)}

    assert statuses == {200}


def test_window_slides_and_reports_seconds_until_the_oldest_hit_expires():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(2, window_seconds=60, enabled=True, clock=clock)

    assert limiter.retry_after("k") == 0
    clock.now += 10
    assert limiter.retry_after("k") == 0
    clock.now += 10
    assert limiter.retry_after("k") == 40
    assert limiter.retry_after("other") == 0
    clock.now += 40
    assert limiter.retry_after("k") == 0


def test_disabled_limiter_never_blocks():
    limiter = SlidingWindowLimiter(1, window_seconds=60, enabled=False)

    assert [limiter.retry_after("k") for _ in range(5)] == [0] * 5


def test_limit_below_one_is_rejected():
    with pytest.raises(ValueError, match="RATE_LIMIT_PER_MINUTE"):
        SlidingWindowLimiter(0, window_seconds=60, enabled=True)
