"""
Q11. Thread pool from scratch  (senior, ~35 min)

Build a minimal ThreadPoolExecutor. You may use queue.Queue (or your Q5 queue) and
concurrent.futures.Future as the result handle (just the container: call set_result /
set_exception on it yourself). Do NOT use ThreadPoolExecutor.

  SimpleThreadPool(n_workers)
  submit(fn, *args, **kwargs) -> Future   queue the call; a worker runs it.
                                          After shutdown() raise RuntimeError.
  shutdown(wait=True)                     stop accepting work. Tasks already submitted STILL run.
                                          Workers exit once the queue is drained. wait=True blocks
                                          until all workers have exited.
  Supports `with SimpleThreadPool(4) as pool:` (shutdown(wait=True) on exit).

Requirements: exactly n_workers threads run tasks; a task that raises must not kill its worker
(the exception goes into the Future).

Ways to write it:
  A. queue.Queue + one "poison pill" sentinel per worker on shutdown
  B. Your own deque + Condition, with a `shutting_down` flag that workers check when the queue is empty
Follow-ups: Race: submit() and shutdown() run at the same time. How do you make sure no task is
accepted but never run? How would you add cancel_futures=True? How does Java's
ThreadPoolExecutor decide when to add threads beyond corePoolSize?

Test: pytest Concurrency/BuildIt/tests/test_q11_thread_pool.py
"""
import queue
import threading
from concurrent.futures import Future


class SimpleThreadPool:
    def __init__(self, n_workers: int):
        raise NotImplementedError

    def submit(self, fn, *args, **kwargs) -> Future:
        raise NotImplementedError

    def shutdown(self, wait: bool = True) -> None:
        raise NotImplementedError

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.shutdown(wait=True)
