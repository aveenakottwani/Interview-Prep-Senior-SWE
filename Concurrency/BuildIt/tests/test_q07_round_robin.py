import pytest

from Concurrency.BuildIt.tests.helpers import join_all, load, start

m = load("q07_round_robin")


@pytest.fixture(params=["ConditionRoundRobin", "SemaphoreRoundRobin"])
def RR(request):
    return getattr(m, request.param)


@pytest.mark.parametrize("n,rounds", [(1, 5), (2, 50), (3, 30), (7, 20)])
def test_strict_order_regardless_of_start_order(RR, n, rounds):
    rr, out = RR(n), []

    def worker(i):
        for _ in range(rounds):
            rr.take_turn(i, lambda: out.append(i))

    join_all([start(worker, i)[0] for i in reversed(range(n))], timeout=10)
    assert out == list(range(n)) * rounds


def test_exception_still_passes_the_turn(RR):
    rr, out = RR(2), []

    def bad():
        raise ValueError("boom")

    t0, box0 = start(rr.take_turn, 0, bad)
    t1, box1 = start(rr.take_turn, 1, lambda: out.append(1))
    join_all([t0, t1], timeout=2)
    assert isinstance(box0.get("error"), ValueError)
    assert out == [1]
