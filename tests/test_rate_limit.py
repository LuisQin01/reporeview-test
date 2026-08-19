from collections.abc import Callable

import pytest

from reporeview_test.rate_limit import (
    BackoffPolicy,
    SlidingWindowRateLimiter,
    schedule_retry,
)


class RecordingTimer:
    def __init__(self) -> None:
        self.calls: list[tuple[float, Callable[[], None]]] = []

    def call_later_ms(
        self, delay_ms: float, callback: Callable[[], None]
    ) -> None:
        self.calls.append((delay_ms, callback))


def test_backoff_is_exponential_and_capped() -> None:
    policy = BackoffPolicy(base_delay=0.5, maximum_delay=4, multiplier=2)

    assert [policy.delay_for(attempt) for attempt in range(1, 6)] == [
        0.5,
        1.0,
        2.0,
        4.0,
        4.0,
    ]


def test_rate_limiter_uses_sliding_window() -> None:
    limiter = SlidingWindowRateLimiter(limit=2, window_seconds=10)

    assert limiter.allow("tenant-a:user-1", now=0)
    assert limiter.allow("tenant-a:user-1", now=1)
    assert not limiter.allow("tenant-a:user-1", now=2)
    assert limiter.retry_after("tenant-a:user-1", now=2) == 8
    assert limiter.allow("tenant-a:user-1", now=10)


def test_rate_limits_are_independent_per_key() -> None:
    limiter = SlidingWindowRateLimiter(limit=1, window_seconds=10)

    assert limiter.allow("one", now=0)
    assert limiter.allow("two", now=0)


def test_retry_callback_is_scheduled_with_policy_delay() -> None:
    timer = RecordingTimer()
    callback = lambda: None

    delay = schedule_retry(
        timer,
        BackoffPolicy(base_delay=2, maximum_delay=10),
        attempt=2,
        callback=callback,
    )

    assert delay == 4
    assert timer.calls == [(4, callback)]


@pytest.mark.parametrize("attempt", [0, -1])
def test_backoff_rejects_invalid_attempt(attempt: int) -> None:
    with pytest.raises(ValueError):
        BackoffPolicy().delay_for(attempt)
