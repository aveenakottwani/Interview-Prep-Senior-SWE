import threading
import time
from collections import Counter

import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q05_bounded_blocking_queue")


@pytest.fixture(params=["ConditionBoundedQueue", "SemaphoreBoundedQueue"])
def Q(request):
    return getattr(m, request.param)


def test_bad_capacity(Q):
    with pytest.raises(ValueError):
        Q(0)


def test_fifo(Q):
    q = Q(3)
    for i in range(3):
        q.put(i)
    assert q.size() == 3
    assert [q.get(), q.get(), q.get()] == [0, 1, 2]


def test_put_blocks_when_full(Q):
    q = Q(1)
    q.put("a")
    t, box = start(q.put, "b", 3)
    time.sleep(0.05)
    assert t.is_alive()
    assert q.get() == "a"
    join_all([t])
    assert q.get(timeout=1) == "b"


def test_get_blocks_when_empty(Q):
    q = Q(1)
    t, box = start(q.get, 3)
    time.sleep(0.05)
    assert t.is_alive()
    q.put("x")
    join_all([t])
    assert box.get("result") == "x"


def test_timeouts(Q):
    q = Q(1)
    with pytest.raises(TimeoutError):
        q.get(timeout=0.05)
    q.put(1)
    with pytest.raises(TimeoutError):
        q.put(2, timeout=0.05)
    assert q.size() == 1


def test_many_producers_many_consumers(Q):
    q = Q(5)
    received, lock = [], threading.Lock()
    N, P, C = 500, 4, 4

    def producer(p):
        for i in range(N):
            q.put((p, i), timeout=5)

    def consumer():
        for _ in range(N * P // C):
            item = q.get(timeout=5)
            assert q.size() <= 5
            with lock:
                received.append(item)

    threads = [start(producer, p)[0] for p in range(P)] + [start(consumer)[0] for _ in range(C)]
    join_all(threads, timeout=20)
    assert Counter(received) == Counter((p, i) for p in range(P) for i in range(N))
