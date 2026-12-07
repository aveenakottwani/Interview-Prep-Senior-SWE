import heapq
import itertools
import threading
import time
from concurrent.futures import ThreadPoolExecutor


class DelayedExecutor:
    def __init__(self, workers: int = 4):
        self._cond = threading.Condition()
        self._heap = []                  # (run_at, seq, task_id)
        self._tasks = {}                 # task_id -> fn, only for tasks not yet started
        self._ids = itertools.count()
        self._stopped = False
        self._pool = ThreadPoolExecutor(max_workers=workers)
        self._dispatcher = threading.Thread(target=self._run, daemon=True)
        self._dispatcher.start()

    def submit(self, fn, delay_ms: int) -> int:
        if delay_ms < 0:
            raise ValueError("delay_ms must be >= 0")
        run_at = time.monotonic() + delay_ms / 1000
        with self._cond:
            if self._stopped:
                raise RuntimeError("executor is shut down")
            task_id = next(self._ids)    # unique, also the heap tie-breaker
            self._tasks[task_id] = fn
            heapq.heappush(self._heap, (run_at, task_id, task_id))
            self._cond.notify()          # the new task might be the earliest: re-plan
            return task_id

    def cancel(self, task_id: int) -> bool:
        with self._cond:
            return self._tasks.pop(task_id, None) is not None  # heap entry is skipped later

    def shutdown(self) -> None:
        with self._cond:
            self._stopped = True
            self._cond.notify()
        self._dispatcher.join()
        self._pool.shutdown(wait=True)

    def _run(self) -> None:
        while True:
            with self._cond:
                while True:
                    if self._stopped:
                        return
                    if not self._heap:
                        self._cond.wait()
                        continue
                    run_at, _, task_id = self._heap[0]
                    if task_id not in self._tasks:          # cancelled
                        heapq.heappop(self._heap)
                        continue
                    remaining = run_at - time.monotonic()
                    if remaining <= 0:
                        heapq.heappop(self._heap)
                        fn = self._tasks.pop(task_id)
                        break
                    self._cond.wait(remaining)              # woken early by submit()/shutdown()
            self._pool.submit(fn)                           # outside the lock; slow fn can't block us
