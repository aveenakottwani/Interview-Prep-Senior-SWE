"""
Q10. Delayed executor  (senior, ~40 min)
(Python version of Temporal/DelayedExecutor.java.)

  DelayedExecutor(workers=4)           starts its own dispatcher thread
  submit(fn, delay_ms) -> task_id      run fn() about delay_ms from now. delay_ms < 0 -> ValueError.
                                       Safe to call from many threads at once.
  cancel(task_id) -> bool              True if the task was cancelled before it started.
  shutdown()                           stop the dispatcher. Tasks not yet due are dropped and
                                       submit() afterwards raises RuntimeError.

Requirements the tests check:
  - Tasks run in DUE-TIME order, not submission order.
  - A new task that is due EARLIER than the one the dispatcher is sleeping on must still run on
    time (the dispatcher must wake up and re-plan, so no time.sleep(until_next)).
  - A slow task must not delay other tasks (run tasks on a worker pool, not the dispatcher thread).

Ways to write it:
  A. One dispatcher thread: min-heap of (run_at, seq, task_id) + Condition.
     Loop: wait(timeout=run_at - now); submit() pushes + notify(). Cancel = mark id cancelled
     (lazy deletion: skip it when popped).
  B. threading.Timer per task. Simple, but one OS thread per pending task. Why does that not
     scale to 100k scheduled tasks?
Follow-ups: Why the `seq` tie-breaker in the heap tuple? Why time.monotonic() and not time.time()?
How would you add fixed-rate repeating tasks?

Test: pytest Concurrency/BuildIt/tests/test_q10_delayed_executor.py
"""
import heapq
import itertools
import threading
import time
from concurrent.futures import ThreadPoolExecutor


class DelayedExecutor:
    def __init__(self, workers: int = 4):
        raise NotImplementedError

    def submit(self, fn, delay_ms: int) -> int:
        raise NotImplementedError

    def cancel(self, task_id: int) -> bool:
        raise NotImplementedError

    def shutdown(self) -> None:
        raise NotImplementedError
