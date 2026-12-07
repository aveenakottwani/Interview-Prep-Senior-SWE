import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q10_delayed_executor")


@pytest.fixture
def ex():
    e = m.DelayedExecutor()
    yield e
    try:
        e.shutdown()
    except Exception:
        pass


def recorder():
    log, lock, t0 = [], threading.Lock(), time.monotonic()

    def mark(name):
        def fn():
            with lock:
                log.append((name, time.monotonic() - t0))
        return fn

    return log, mark


def wait_for(cond, timeout=3.0):
    deadline = time.monotonic() + timeout
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert cond(), "timed out waiting for tasks"


def test_runs_after_delay(ex):
    log, mark = recorder()
    ex.submit(mark("a"), 150)
    wait_for(lambda: log)
    assert 0.13 <= log[0][1] < 0.5


def test_due_time_order_not_submission_order(ex):
    log, mark = recorder()
    ex.submit(mark("slow"), 300)
    ex.submit(mark("fast"), 100)
    ex.submit(mark("now"), 0)
    wait_for(lambda: len(log) == 3)
    assert [name for name, _ in log] == ["now", "fast", "slow"]


def test_earlier_task_wakes_sleeping_dispatcher(ex):
    log, mark = recorder()
    ex.submit(mark("late"), 2000)
    time.sleep(0.05)                       # dispatcher is now sleeping until t=2s
    ex.submit(mark("early"), 50)
    wait_for(lambda: log, timeout=1.0)
    assert log[0][0] == "early" and log[0][1] < 0.4


def test_slow_task_does_not_delay_others(ex):
    log, mark = recorder()
    ex.submit(lambda: time.sleep(0.6), 0)
    ex.submit(mark("b"), 50)
    wait_for(lambda: log)
    assert log[0][1] < 0.4


def test_cancel(ex):
    log, mark = recorder()
    tid = ex.submit(mark("x"), 100)
    ex.submit(mark("y"), 150)
    assert ex.cancel(tid) is True
    assert ex.cancel(tid) is False
    wait_for(lambda: log)
    time.sleep(0.1)
    assert [name for name, _ in log] == ["y"]


def test_concurrent_submits(ex):
    log, mark = recorder()

    def submitter(k):
        for i in range(25):
            ex.submit(mark((k, i)), i % 5 * 10)

    join_all([start(submitter, k)[0] for k in range(8)])
    wait_for(lambda: len(log) == 200)


def test_validation_and_shutdown(ex):
    with pytest.raises(ValueError):
        ex.submit(lambda: None, -1)
    log, mark = recorder()
    ex.submit(mark("never"), 300)
    ex.shutdown()
    with pytest.raises(RuntimeError):
        ex.submit(lambda: None, 0)
    time.sleep(0.4)
    assert log == []
