import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import MaxTracker, join_all, load, start

m = load("q11_thread_pool")


def test_results_and_kwargs():
    with m.SimpleThreadPool(3) as pool:
        futs = [pool.submit(pow, i, 2) for i in range(10)]
        kw = pool.submit(lambda a, b=0: a + b, 1, b=2)
        assert [f.result(timeout=2) for f in futs] == [i * i for i in range(10)]
        assert kw.result(timeout=2) == 3


def test_exactly_n_workers_run_concurrently():
    tracker = MaxTracker()

    def work():
        with tracker:
            time.sleep(0.05)

    with m.SimpleThreadPool(4) as pool:
        futs = [pool.submit(work) for _ in range(16)]
        for f in futs:
            f.result(timeout=3)
    assert tracker.peak == 4


def test_exception_goes_to_future_and_worker_survives():
    with m.SimpleThreadPool(1) as pool:
        bad = pool.submit(lambda: 1 / 0)
        good = pool.submit(lambda: "still alive")
        with pytest.raises(ZeroDivisionError):
            bad.result(timeout=2)
        assert good.result(timeout=2) == "still alive"


def test_shutdown_runs_queued_tasks_then_rejects():
    done = []
    pool = m.SimpleThreadPool(2)
    for i in range(10):
        pool.submit(lambda i=i: (time.sleep(0.01), done.append(i)))
    pool.shutdown(wait=True)
    assert sorted(done) == list(range(10))
    with pytest.raises(RuntimeError):
        pool.submit(lambda: None)


def test_shutdown_no_wait_returns_immediately():
    gate = threading.Event()
    pool = m.SimpleThreadPool(1)
    fut = pool.submit(gate.wait, 3)
    t0 = time.monotonic()
    pool.shutdown(wait=False)
    assert time.monotonic() - t0 < 0.2
    gate.set()
    assert fut.result(timeout=2) is True


def test_submit_racing_shutdown_never_loses_a_task():
    for _ in range(20):
        pool = m.SimpleThreadPool(2)
        accepted = []

        def submitter():
            for i in range(200):
                try:
                    accepted.append(pool.submit(lambda: 1))
                except RuntimeError:
                    return

        t, _ = start(submitter)
        time.sleep(0.001)
        pool.shutdown(wait=True)
        join_all([t])
        assert all(f.result(timeout=2) == 1 for f in accepted)
