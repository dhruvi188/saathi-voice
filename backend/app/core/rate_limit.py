import math
import time
from collections import deque
from collections.abc import Callable
from threading import Lock

MAX_TRACKED_KEYS = 10_000


class SlidingWindowLimiter:
    def __init__(
        self, limit: int, window_seconds: float, enabled: bool, clock: Callable[[], float] = time.monotonic
    ) -> None:
        if limit < 1:
            raise ValueError(
                "RATE_LIMIT_PER_MINUTE must be at least 1; set RATE_LIMIT_ENABLED=false to turn limits off"
            )
        self.limit = limit
        self.window_seconds = window_seconds
        self.enabled = enabled
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = Lock()

    def retry_after(self, key: str) -> int:
        if not self.enabled:
            return 0
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            self._expire(hits, now)
            if len(hits) >= self.limit:
                return max(1, math.ceil(hits[0] + self.window_seconds - now))
            hits.append(now)
            if len(self._hits) > MAX_TRACKED_KEYS:
                self._forget_idle(now)
        return 0

    def _expire(self, hits: deque[float], now: float) -> None:
        while hits and hits[0] <= now - self.window_seconds:
            hits.popleft()

    def _forget_idle(self, now: float) -> None:
        for key in [key for key, hits in self._hits.items() if not hits or hits[-1] <= now - self.window_seconds]:
            del self._hits[key]
