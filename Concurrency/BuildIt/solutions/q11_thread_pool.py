import queue
import threading
from concurrent.futures import Future

_STOP = object()


class SimpleThreadPool:
    """Way A: queue.Queue + poison pills."""

    def __init__(self, n_workers: int):
        if n_workers < 1:
            raise ValueError("n_workers must be >= 1")
        self._q = queue.Queue()
        self._lock = threading.Lock()   # makes "check shut down + enqueue" atomic vs shutdown()
        self._shutdown = False
        self._workers = [threading.Thread(target=self._work, daemon=True) for _ in range(n_workers)]
        for t in self._workers:
            t.start()

    def submit(self, fn, *args, **kwargs) -> Future:
        fut = Future()
        with self._lock:
            if self._shutdown:
                raise RuntimeError("cannot submit after shutdown")
            self._q.put((fut, fn, args, kwargs))
        return fut

    def shutdown(self, wait: bool = True) -> None:
        with self._lock:
            if not self._shutdown:
                self._shutdown = True
                for _ in self._workers:  # FIFO: pills land behind every accepted task
                    self._q.put(_STOP)
        if wait:
            for t in self._workers:
                t.join()

    def _work(self) -> None:
        while True:
            job = self._q.get()
            if job is _STOP:
                return
            fut, fn, args, kwargs = job
            if not fut.set_running_or_notify_cancel():
                continue                 # caller cancelled it while queued
            try:
                fut.set_result(fn(*args, **kwargs))
            except BaseException as e:   # keep the worker alive
                fut.set_exception(e)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.shutdown(wait=True)
