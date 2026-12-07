import time

import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q01_countdown_latch")
CLASSES = [getattr(m, n) for n in ("CountDownLatch", "CountDownLatchManualLoop") if hasattr(m, n)]


@pytest.fixture(params=CLASSES, ids=lambda c: c.__name__)
def Latch(request):
    return request.param


def test_negative_count_rejected(Latch):
    with pytest.raises(ValueError):
        Latch(-1)


def test_zero_count_does_not_block(Latch):
    assert Latch(0).wait(timeout=0.1) is True


def test_main_waits_for_all_workers(Latch):
    latch = Latch(5)
    done = []
    workers = []
    for i in range(5):
        def work(i=i):
            time.sleep(0.02 * i)
            done.append(i)
            latch.count_down()
        workers.append(start(work)[0])
    assert latch.wait(timeout=3) is True
    assert sorted(done) == list(range(5))
    join_all(workers)


def test_count_down_never_blocks_and_never_goes_negative(Latch):
    latch = Latch(1)
    t0 = time.monotonic()
    for _ in range(3):
        latch.count_down()
    assert time.monotonic() - t0 < 0.1
    assert latch.get_count() == 0


def test_timeout_returns_false(Latch):
    latch = Latch(2)
    latch.count_down()
    t0 = time.monotonic()
    assert latch.wait(timeout=0.2) is False
    assert 0.15 <= time.monotonic() - t0 < 1.0


def test_many_waiters_all_released(Latch):
    latch = Latch(1)
    waiters = [start(latch.wait, 3) for _ in range(10)]
    time.sleep(0.05)
    latch.count_down()
    join_all([t for t, _ in waiters])
    assert all(box["result"] is True for _, box in waiters)
