import threading
import time


class TokenBucket:
    """Way A: Lock + compute-exact-wait + sleep outside the lock."""

    def __init__(self, rate_per_sec: float, capacity: int):
        if rate_per_sec <= 0 or capacity < 1:
            raise ValueError("rate must be > 0 and capacity >= 1")
        self._rate = rate_per_sec
        self._cap = capacity
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self) -> None:  # caller holds the lock
        now = time.monotonic()
        self._tokens = min(self._cap, self._tokens + (now - self._last) * self._rate)
        self._last = now

    def _check(self, tokens: int) -> None:
        if tokens < 1 or tokens > self._cap:
            raise ValueError("tokens must be in [1, capacity]")

    def try_acquire(self, tokens: int = 1) -> bool:
        self._check(tokens)
        with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False

    def acquire(self, tokens: int = 1, timeout: float | None = None) -> bool:
        self._check(tokens)
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
                wait = (tokens - self._tokens) / self._rate
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                wait = min(wait, remaining)
            time.sleep(wait)  # never sleep while holding the lock
