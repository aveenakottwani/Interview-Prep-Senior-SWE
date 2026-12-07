import time

import pytest

from Concurrency.BuildIt.tests.helpers import MaxTracker, join_all, load, start

m = load("q04_reentrant_lock")
CLASSES = [getattr(m, n) for n in ("ReentrantLock", "ReentrantLockOnPlainLock") if hasattr(m, n)]


@pytest.fixture(params=CLASSES, ids=lambda c: c.__name__)
def RLock(request):
    return request.param


def test_same_thread_can_nest(RLock):
    lock = RLock()

    def nested():
        with lock:
            with lock:
                with lock:
                    return "ok"

    t, box = start(nested)
    join_all([t], timeout=1)
    assert box.get("result") == "ok"


def test_other_thread_waits_until_fully_released(RLock):
    lock = RLock()
    lock.acquire()
    lock.acquire()
    t, box = start(lock.acquire, True, 3)
    time.sleep(0.05)
    assert t.is_alive()
    lock.release()
    time.sleep(0.05)
    assert t.is_alive(), "lock was handed over while still held once"
    lock.release()
    join_all([t])
    assert box.get("result") is True


def test_release_by_non_owner_raises(RLock):
    lock = RLock()
    lock.acquire()
    t, box = start(lock.release)
    join_all([t])
    assert isinstance(box.get("error"), RuntimeError)


def test_release_unheld_raises(RLock):
    lock = RLock()
    with pytest.raises(RuntimeError):
        lock.release()


def test_timeout_and_non_blocking(RLock):
    lock = RLock()
    lock.acquire()
    t, box = start(lock.acquire, True, 0.1)
    join_all([t])
    assert box.get("result") is False
    t, box = start(lock.acquire, False)
    join_all([t])
    assert box.get("result") is False


def test_mutual_exclusion(RLock):
    lock, tracker = RLock(), MaxTracker()

    def work():
        for _ in range(50):
            with lock:
                with tracker:
                    pass

    join_all([start(work)[0] for _ in range(8)])
    assert tracker.peak == 1
