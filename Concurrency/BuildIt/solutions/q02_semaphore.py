import threading


class Semaphore:
    def __init__(self, value: int = 1):
        if value < 0:
            raise ValueError("value must be >= 0")
        self._value = value
        self._cond = threading.Condition()

    def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        with self._cond:
            if not blocking:
                if self._value == 0:
                    return False
            elif not self._cond.wait_for(lambda: self._value > 0, timeout):
                return False
            self._value -= 1
            return True

    def release(self, n: int = 1) -> None:
        if n < 1:
            raise ValueError("n must be >= 1")
        with self._cond:
            self._check_release(n)
            self._value += n
            self._cond.notify(n)  # exactly n permits -> wake at most n waiters (no thundering herd)

    def _check_release(self, n: int) -> None:
        pass

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()


class BoundedSemaphore(Semaphore):
    def __init__(self, value: int = 1):
        super().__init__(value)
        self._initial = value

    def _check_release(self, n: int) -> None:  # called while holding the lock
        if self._value + n > self._initial:
            raise ValueError("released too many times")
