import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import load

m = load("q08_first_true")
FNS = [getattr(m, n) for n in ("first_true", "first_true_wait", "first_true_threads") if hasattr(m, n)]


@pytest.fixture(params=FNS, ids=lambda f: f.__name__)
def first_true(request):
    return request.param


def shot_factory(winners, slow=1.5, fast=0.05):
    calls, lock = [], threading.Lock()

    def shot(i):
        with lock:
            calls.append(i)
        if i in winners:
            time.sleep(fast)
            return True
        time.sleep(slow)
        return False

    return shot, calls


def test_returns_true_without_waiting_for_slow_calls(first_true):
    shot, _ = shot_factory(winners={2})
    t0 = time.monotonic()
    assert first_true(shot, [1, 2, 3, 4]) is True
    assert time.monotonic() - t0 < 0.8, "waited for the slow calls (did you use `with ThreadPoolExecutor`?)"


def test_all_false(first_true):
    shot, calls = shot_factory(winners=set(), slow=0.05)
    assert first_true(shot, range(10)) is False
    assert sorted(calls) == list(range(10))


def test_empty(first_true):
    assert first_true(lambda i: True, []) is False


def test_exceptions_count_as_false(first_true):
    def shot(i):
        if i == 0:
            raise ConnectionError("flaky")
        return i == 3

    assert first_true(shot, range(4)) is True
    assert first_true(lambda i: 1 / 0, range(3)) is False


def test_queued_calls_are_cancelled(first_true):
    shot, calls = shot_factory(winners={0}, slow=0.2, fast=0.0)
    assert first_true(shot, range(100), max_workers=2) is True
    time.sleep(0.5)
    assert len(calls) < 10, f"{len(calls)} calls started; queued work was not cancelled"
