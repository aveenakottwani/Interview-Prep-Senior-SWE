import itertools
import random
import threading
import time

import pytest

from Concurrency.BuildIt.tests.helpers import MaxTracker, load

m = load("q09_bounded_map")


def tracked(tracker, delay_fn=lambda x: 0.01):
    def fn(x):
        with tracker:
            time.sleep(delay_fn(x))
        return x * x
    return fn


def test_ordered_results_in_input_order():
    fn = tracked(MaxTracker(), lambda x: random.uniform(0, 0.02))
    assert list(m.bounded_map(fn, range(30), 4)) == [x * x for x in range(30)]


def test_unordered_returns_every_result():
    fn = tracked(MaxTracker(), lambda x: random.uniform(0, 0.02))
    assert sorted(m.bounded_map_unordered(fn, range(30), 4)) == [x * x for x in range(30)]


@pytest.mark.parametrize("name", ["bounded_map", "bounded_map_unordered"])
def test_never_more_than_max_in_flight(name):
    tracker = MaxTracker()
    list(getattr(m, name)(tracked(tracker), range(40), 3))
    assert tracker.peak == 3


@pytest.mark.parametrize("name", ["bounded_map", "bounded_map_unordered"])
def test_lazy_on_infinite_input(name):
    pulled, lock = [0], threading.Lock()

    def source():
        for i in itertools.count():
            with lock:
                pulled[0] += 1
            yield i

    gen = getattr(m, name)(lambda x: x, source(), 5)
    first = list(itertools.islice(gen, 10))
    gen.close()
    assert len(first) == 10
    # in flight (<= 5) + finished-but-not-yet-yielded (<= 5) on top of what was consumed
    assert pulled[0] <= 10 + 2 * 5, f"pulled {pulled[0]} items to produce 10 results"


@pytest.mark.parametrize("name", ["bounded_map", "bounded_map_unordered"])
def test_exception_propagates(name):
    def fn(x):
        if x == 3:
            raise ValueError("bad item")
        return x

    with pytest.raises(ValueError):
        list(getattr(m, name)(fn, range(6), 2))


def test_unordered_is_faster_with_one_slow_item():
    fn = lambda x: time.sleep(0.5 if x == 0 else 0.01) or x  # noqa: E731
    t0 = time.monotonic()
    gen = m.bounded_map_unordered(fn, range(20), 4)
    first_five = list(itertools.islice(gen, 5))
    elapsed = time.monotonic() - t0
    list(gen)
    assert 0 not in first_five and elapsed < 0.4
