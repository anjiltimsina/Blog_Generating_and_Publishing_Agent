from app.core.ratelimit import RateLimiter


def test_blocks_after_the_limit_and_recovers_when_the_window_passes():
    now = [0.0]
    limiter = RateLimiter(clock=lambda: now[0])

    assert all(limiter.allow("k", 3, 60) for _ in range(3))
    assert not limiter.allow("k", 3, 60)
    assert limiter.allow("other-key", 3, 60)  # keys are independent

    now[0] = 61
    assert limiter.allow("k", 3, 60)  # window passed