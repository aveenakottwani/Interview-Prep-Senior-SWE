"""
Q1. CountDownLatch  (warm-up, ~15 min)

Python has no latch. Build Java's CountDownLatch using only threading.Lock / threading.Condition.

  CountDownLatch(count)        count >= 0, else ValueError
  count_down()                 decrement; never goes below 0; NEVER blocks the caller
  get_count() -> int
  wait(timeout=None) -> bool   block until count hits 0. True if it did, False on timeout.
                               If count is already 0, return True immediately.

Unlike your BarrierObject, the threads calling count_down() do not wait for each other.
Only wait() blocks. The latch is one-shot (it does not reset).

Ways to write it:
  A. Condition + int counter, wait_for(lambda: count == 0, timeout)
  B. Condition + manual `while` loop with a deadline (practice computing remaining timeout)
Follow-ups: Why notify_all and not notify? What would a resettable version need (hint: generation)?

Test: pytest Concurrency/BuildIt/tests/test_q01_countdown_latch.py
"""
import threading


class CountDownLatch:
    def __init__(self, count: int):
        raise NotImplementedError

    def count_down(self) -> None:
        raise NotImplementedError

    def get_count(self) -> int:
        raise NotImplementedError

    def wait(self, timeout: float | None = None) -> bool:
        raise NotImplementedError
