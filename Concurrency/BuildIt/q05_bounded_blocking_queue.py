"""
Q5. Bounded blocking queue, TWO ways  (core, ~30 min)

Implement the same interface twice, without queue.Queue:

  put(item, timeout=None)   block while full. On timeout raise TimeoutError.
  get(timeout=None) -> item block while empty. On timeout raise TimeoutError. FIFO order.
  size() -> int
  capacity >= 1, else ValueError

  ConditionBoundedQueue  : one Lock shared by two Conditions, `not_full` and `not_empty`
  SemaphoreBoundedQueue  : Semaphore(capacity) for free slots + Semaphore(0) for filled slots
                           + a Lock just for the deque

Both classes are run against the same tests (multi-producer / multi-consumer included).

Follow-ups:
  - Why two Conditions instead of one? (With one, put's notify can wake another producer.)
  - With one Condition, which call must become notify_all, and why?
  - In the Semaphore version, why must you never hold the deque Lock while acquiring a semaphore?
  - How would you add close() so blocked consumers wake up and stop?

Test: pytest Concurrency/BuildIt/tests/test_q05_bounded_blocking_queue.py
"""
import threading
from collections import deque


class ConditionBoundedQueue:
    def __init__(self, capacity: int):
        raise NotImplementedError

    def put(self, item, timeout: float | None = None) -> None:
        raise NotImplementedError

    def get(self, timeout: float | None = None):
        raise NotImplementedError

    def size(self) -> int:
        raise NotImplementedError


class SemaphoreBoundedQueue:
    def __init__(self, capacity: int):
        raise NotImplementedError

    def put(self, item, timeout: float | None = None) -> None:
        raise NotImplementedError

    def get(self, timeout: float | None = None):
        raise NotImplementedError

    def size(self) -> int:
        raise NotImplementedError
