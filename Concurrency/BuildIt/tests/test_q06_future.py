import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q06_future")


def test_many_readers_get_the_value():
    f = m.Future()
    readers = [start(f.result, 3) for _ in range(5)]
    time.sleep(0.05)
    assert not f.done()
    f.set_result(42)
    join_all([t for t, _ in readers])
    assert [box["result"] for _, box in readers] == [42] * 5
    assert f.done() and f.exception() is None


def test_result_reraises_exception():
    f = m.Future()
    f.set_exception(ValueError("bad"))
    with pytest.raises(ValueError, match="bad"):
        f.result()
    assert isinstance(f.exception(), ValueError)


def test_timeout():
    with pytest.raises(TimeoutError):
        m.Future().result(timeout=0.05)


def test_cannot_complete_twice():
    f = m.Future()
    f.set_result(1)
    with pytest.raises(m.InvalidStateError):
        f.set_result(2)
    with pytest.raises(m.InvalidStateError):
        f.set_exception(ValueError())
    assert f.result() == 1


def test_none_is_a_valid_result():
    f = m.Future()
    f.set_result(None)
    assert f.done() and f.result(timeout=0.1) is None


def test_callbacks_before_and_after_completion():
    f, seen = m.Future(), []
    f.add_done_callback(lambda fut: seen.append(("before", fut.result())))
    f.set_result("v")
    f.add_done_callback(lambda fut: seen.append(("after", fut.result())))
    assert seen == [("before", "v"), ("after", "v")]


def test_bad_callback_does_not_break_others():
    f, seen = m.Future(), []
    f.add_done_callback(lambda fut: 1 / 0)
    f.add_done_callback(lambda fut: seen.append(1))
    f.set_result(0)
    assert seen == [1]


def test_callback_may_call_back_into_future():
    f, seen = m.Future(), []
    f.add_done_callback(lambda fut: fut.add_done_callback(lambda g: seen.append(g.result())))
    t, _ = start(f.set_result, 7)
    join_all([t], timeout=1)   # deadlocks if callbacks run while holding a non-reentrant lock
    assert seen == [7]


def test_callback_runs_exactly_once_under_race():
    for _ in range(200):
        f, calls = m.Future(), []
        barrier = threading.Barrier(2)

        def add():
            barrier.wait()
            f.add_done_callback(lambda fut: calls.append(1))

        def complete():
            barrier.wait()
            f.set_result(1)

        join_all([start(add)[0], start(complete)[0]])
        assert calls == [1]
