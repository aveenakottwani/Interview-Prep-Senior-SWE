import threading
from collections import deque


class ConditionBoundedQueue:
    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._cap = capacity
        self._items = deque()
        lock = threading.Lock()
        self._not_full = threading.Condition(lock)
        self._not_empty = threading.Condition(lock)

    def put(self, item, timeout: float | None = None) -> None:
        with self._not_full:
            if not self._not_full.wait_for(lambda: len(self._items) < self._cap, timeout):
                raise TimeoutError("queue full")
            self._items.append(item)
            self._not_empty.notify()  # only consumers wait on this one

    def get(self, timeout: float | None = None):
        with self._not_empty:
            if not self._not_empty.wait_for(lambda: self._items, timeout):
                raise TimeoutError("queue empty")
            item = self._items.popleft()
            self._not_full.notify()
            return item

    def size(self) -> int:
        with self._not_full:
            return len(self._items)


class SemaphoreBoundedQueue:
    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._free = threading.Semaphore(capacity)
        self._filled = threading.Semaphore(0)
        self._lock = threading.Lock()  # protects the deque only; never held while blocking
        self._items = deque()

    def put(self, item, timeout: float | None = None) -> None:
        if not self._free.acquire(timeout=timeout):
            raise TimeoutError("queue full")
        with self._lock:
            self._items.append(item)
        self._filled.release()

    def get(self, timeout: float | None = None):
        if not self._filled.acquire(timeout=timeout):
            raise TimeoutError("queue empty")
        with self._lock:
            item = self._items.popleft()
        self._free.release()
        return item

    def size(self) -> int:
        with self._lock:
            return len(self._items)
