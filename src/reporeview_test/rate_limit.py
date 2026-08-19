"""Rate-limit decisions and retry backoff calculations."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
from typing import Protocol


class MillisecondTimer(Protocol):
    def call_later_ms(
        self, delay_ms: float, callback: Callable[[], None]
    ) -> None: ...


def schedule_retry(
    timer: MillisecondTimer,
    policy: BackoffPolicy,
    *,
    attempt: int,
    callback: Callable[[], None],
) -> float:
    """Schedule a callback using the policy delay and return that delay."""

    delay = policy.delay_for(attempt)
    timer.call_later_ms(delay, callback)
    return delay


@dataclass(frozen=True, slots=True)
class BackoffPolicy:
    base_delay: float = 0.5
    maximum_delay: float = 30.0
    multiplier: float = 2.0

    def __post_init__(self) -> None:
        values = (self.base_delay, self.maximum_delay, self.multiplier)
        if not all(isfinite(value) for value in values):
            raise ValueError("backoff values must be finite")
        if self.base_delay <= 0 or self.maximum_delay <= 0:
            raise ValueError("delays must be positive")
        if self.multiplier < 1:
            raise ValueError("multiplier must be at least 1")
        if self.maximum_delay < self.base_delay:
            raise ValueError("maximum delay must not be below base delay")

    def delay_for(self, attempt: int) -> float:
        if not isinstance(attempt, int) or isinstance(attempt, bool):
            raise TypeError("attempt must be an integer")
        if attempt < 1:
            raise ValueError("attempt must be at least 1")
        return min(self.maximum_delay, self.base_delay * self.multiplier ** (attempt - 1))


class SlidingWindowRateLimiter:
    """Limits events per key over a fixed-duration sliding window."""

    def __init__(self, *, limit: int, window_seconds: float) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise TypeError("limit must be an integer")
        if limit <= 0 or window_seconds <= 0:
            raise ValueError("limit and window must be positive")
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = {}

    def allow(self, key: str, *, now: float) -> bool:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key must not be empty")
        events = self._events.setdefault(key.strip().casefold(), deque())
        threshold = now - self.window_seconds
        while events and events[0] <= threshold:
            events.popleft()
        if len(events) >= self.limit:
            return False
        events.append(now)
        return True

    def retry_after(self, key: str, *, now: float) -> float:
        events = self._events.get(key.strip().casefold(), deque())
        if len(events) < self.limit:
            return 0.0
        return max(0.0, events[0] + self.window_seconds - now)
