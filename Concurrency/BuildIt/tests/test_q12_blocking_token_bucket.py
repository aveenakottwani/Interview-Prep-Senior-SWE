import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q12_blocking_token_bucket")


def test_starts_full_then_empty():
    b = m.TokenBucket(rate_per_sec=1, capacity=3)
    assert [b.try_acquire() for _ in range(4)] == [True, True, True, False]


def test_refills_over_time_and_caps_at_capacity():
    b = m.TokenBucket(rate_per_sec=20, capacity=2)
    assert b.try_acquire(2)
    time.sleep(0.3)                        # would be 6 tokens without the cap
    assert b.try_acquire(2)
    assert not b.try_acquire()


def test_acquire_blocks_about_the_right_time():
    b = m.TokenBucket(rate_per_sec=10, capacity=1)
    b.acquire()
    t0 = time.monotonic()
    assert b.acquire(timeout=2) is True
    assert 0.07 <= time.monotonic() - t0 < 0.3


def test_timeout_returns_false():
    b = m.TokenBucket(rate_per_sec=1, capacity=1)
    b.acquire()
    t0 = time.monotonic()
    assert b.acquire(timeout=0.1) is False
    assert time.monotonic() - t0 < 0.5


def test_too_many_tokens_rejected():
    with pytest.raises(ValueError):
        m.TokenBucket(rate_per_sec=10, capacity=3).acquire(4)


def test_concurrent_callers_respect_the_rate():
    b = m.TokenBucket(rate_per_sec=50, capacity=5)
    got, lock = [], threading.Lock()

    def worker():
        for _ in range(3):
            assert b.acquire(timeout=5)
            with lock:
                got.append(time.monotonic())

    t0 = time.monotonic()
    join_all([start(worker)[0] for _ in range(10)], timeout=10)
    elapsed = time.monotonic() - t0
    assert len(got) == 30
    # 30 tokens = 5 up front + 25 refilled at 50/s -> at least ~0.5 s
    assert 0.45 <= elapsed < 1.5
