import time

import pytest

from Concurrency.BuildIt.tests.helpers import MaxTracker, join_all, load, start

m = load("q02_semaphore")


def test_negative_value_rejected():
    with pytest.raises(ValueError):
        m.Semaphore(-1)


def test_caps_concurrency():
    sem, tracker = m.Semaphore(3), MaxTracker()

    def work():
        with sem:
            with tracker:
                time.sleep(0.02)

    join_all([start(work)[0] for _ in range(20)])
    assert tracker.peak == 3


def test_non_blocking():
    sem = m.Semaphore(1)
    assert sem.acquire(blocking=False) is True
    assert sem.acquire(blocking=False) is False
    sem.release()
    assert sem.acquire(blocking=False) is True


def test_timeout():
    sem = m.Semaphore(0)
    t0 = time.monotonic()
    assert sem.acquire(timeout=0.2) is False
    assert 0.15 <= time.monotonic() - t0 < 1.0


def test_release_n_wakes_n_waiters():
    sem = m.Semaphore(0)
    waiters = [start(sem.acquire, True, 2) for _ in range(3)]
    time.sleep(0.05)
    sem.release(3)
    join_all([t for t, _ in waiters])
    assert all(box["result"] is True for _, box in waiters)


def test_release_rejects_bad_n():
    with pytest.raises(ValueError):
        m.Semaphore(1).release(0)


def test_bounded_semaphore_catches_double_release():
    sem = m.BoundedSemaphore(2)
    sem.acquire()
    sem.release()
    with pytest.raises(ValueError):
        sem.release()


def test_plain_semaphore_allows_growing():
    sem = m.Semaphore(1)
    sem.release()
    assert sem.acquire(blocking=False) and sem.acquire(blocking=False)
