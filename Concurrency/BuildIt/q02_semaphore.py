"""
Q2. Semaphore and BoundedSemaphore from scratch  (warm-up, ~20 min)

Build these using only threading.Lock / threading.Condition (no threading.Semaphore).

  Semaphore(value=1)                                value >= 0, else ValueError
  acquire(blocking=True, timeout=None) -> bool      take one permit.
        blocking=False: never wait; True if a permit was free, else False.
        timeout: give up after `timeout` seconds and return False.
  release(n=1)                                      return n permits (n >= 1, else ValueError) and wake up to n waiters.
  Supports `with sem:` (acquire on enter, release on exit).

  BoundedSemaphore(value=1)                         same, but release() that would push the count above the
                                                    initial value raises ValueError (catches double-release bugs).

Ways to write it:
  A. Condition + counter, notify(n) in release
  B. Condition + counter, but notify_all and let waiters re-check. Why is A better? When is B required?
Follow-ups: Is your semaphore FIFO-fair? (No. What would it take?) Why must waiters use `while`, not `if`?

Test: pytest Concurrency/BuildIt/tests/test_q02_semaphore.py
"""
import threading


class Semaphore:
    def __init__(self, value: int = 1):
        raise NotImplementedError

    def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        raise NotImplementedError

    def release(self, n: int = 1) -> None:
        raise NotImplementedError

    def __enter__(self):
        raise NotImplementedError

    def __exit__(self, *exc):
        raise NotImplementedError


class BoundedSemaphore(Semaphore):
    pass
