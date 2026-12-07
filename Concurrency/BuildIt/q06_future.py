"""
Q6. Future / Promise  (core, ~25 min)

Build a one-shot result container (like concurrent.futures.Future) without using concurrent.futures.

  set_result(value)            complete it. Completing twice raises InvalidStateError.
  set_exception(exc)           complete it with an error. Same rule.
  result(timeout=None)         block until done; return the value or RAISE the stored exception.
                               raise TimeoutError if not done in time.
  exception(timeout=None)      block until done; return the stored exception or None.
  done() -> bool
  add_done_callback(fn)        call fn(future) once it completes. If it is already done, call it
                               right away in the caller's thread. Exceptions from callbacks are
                               swallowed (they must not break set_result or other callbacks).

Ways to write it:
  A. threading.Event + stored value/exception (write the value BEFORE event.set())
  B. Condition + state enum (PENDING / FINISHED)
Follow-ups:
  - Why must callbacks run OUTSIDE the lock? (A callback might call result() or add_done_callback.)
  - Race: add_done_callback runs at the same moment as set_result. Make sure the callback runs exactly once.
  - Add cancel(): only possible while PENDING.

Test: pytest Concurrency/BuildIt/tests/test_q06_future.py
"""
import threading


class InvalidStateError(RuntimeError):
    pass


class Future:
    def __init__(self):
        raise NotImplementedError

    def set_result(self, value) -> None:
        raise NotImplementedError

    def set_exception(self, exc: BaseException) -> None:
        raise NotImplementedError

    def result(self, timeout: float | None = None):
        raise NotImplementedError

    def exception(self, timeout: float | None = None):
        raise NotImplementedError

    def done(self) -> bool:
        raise NotImplementedError

    def add_done_callback(self, fn) -> None:
        raise NotImplementedError
