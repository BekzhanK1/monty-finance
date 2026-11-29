"""In-process sliding-window rate limiter for paid per-user calls (LLM, vision).

State is in memory: it resets on restart and is per worker. That is enough for a household app;
move to Redis if the backend ever runs several workers.
"""

import time
from collections import defaultdict, deque
from collections.abc import Callable, Hashable
from threading import Lock


class RateLimiter:
    def __init__(self, *, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic):
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[Hashable, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: Hashable) -> bool:
        """Record a hit for `key` and say whether it fits in the window."""
        now = self._clock()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= self._window:
                hits.popleft()
            if len(hits) >= self._limit:
                return False
            hits.append(now)
            return True
