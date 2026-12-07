import threading
import time

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q03_barrier_v2")


def test_reusable_across_rounds_with_unique_indices():
    barrier = m.Barrier(3)
    indices = []
    lock = threading.Lock()

    def worker():
        for _ in range(4):
            i = barrier.wait(timeout=3)
            with lock:
                indices.append(i)

    join_all([start(worker)[0] for _ in range(3)])
    assert sorted(indices) == sorted([0, 1, 2] * 4)


def test_nobody_passes_until_all_arrive():
    barrier = m.Barrier(3)
    passed = []
    threads = [start(lambda: (barrier.wait(3), passed.append(1)))[0] for _ in range(2)]
    time.sleep(0.1)
    assert passed == [] and barrier.n_waiting == 2
    barrier.wait(3)
    join_all(threads)
    assert len(passed) == 2


def test_action_runs_once_per_round_before_release():
    log = []
    lock = threading.Lock()

    def action():
        time.sleep(0.05)  # give released threads a chance to (wrongly) run first
        with lock:
            log.append("action")

    barrier = m.Barrier(3, action=action)

    def worker():
        barrier.wait(3)
        with lock:
            log.append("after")

    join_all([start(worker)[0] for _ in range(3)])
    assert log == ["action", "after", "after", "after"]


def test_timeout_breaks_barrier_for_everyone():
    barrier = m.Barrier(3)
    t1, box1 = start(barrier.wait, 3)          # long timeout
    time.sleep(0.05)
    t2, box2 = start(barrier.wait, 0.1)        # short timeout: trips the break
    join_all([t1, t2])
    assert isinstance(box1.get("error"), m.BrokenBarrierError)
    assert isinstance(box2.get("error"), m.BrokenBarrierError)
    assert barrier.broken
    t3, box3 = start(barrier.wait, 1)          # late arrivals fail fast
    join_all([t3], timeout=0.5)
    assert isinstance(box3.get("error"), m.BrokenBarrierError)


def test_constructor_default_timeout():
    barrier = m.Barrier(2, timeout=0.1)
    t, box = start(barrier.wait)
    join_all([t], timeout=2)
    assert isinstance(box.get("error"), m.BrokenBarrierError)


def test_abort_wakes_waiters():
    barrier = m.Barrier(4)
    waiters = [start(barrier.wait, 5) for _ in range(2)]
    time.sleep(0.05)
    barrier.abort()
    join_all([t for t, _ in waiters], timeout=1)
    assert all(isinstance(box.get("error"), m.BrokenBarrierError) for _, box in waiters)


def test_failing_action_breaks_barrier():
    def action():
        raise KeyError("boom")

    barrier = m.Barrier(2, action=action)
    waiters = [start(barrier.wait, 2) for _ in range(2)]
    join_all([t for t, _ in waiters])
    errors = sorted(type(box["error"]).__name__ for _, box in waiters)
    assert errors == ["BrokenBarrierError", "KeyError"]
    assert barrier.broken
