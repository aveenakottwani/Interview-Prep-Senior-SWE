import threading


class InvalidStateError(RuntimeError):
    pass


class Future:
    """Way B: Condition + state. (Way A swaps the Condition for an Event plus a small Lock.)"""

    def __init__(self):
        self._cond = threading.Condition()
        self._done = False
        self._value = None
        self._exc = None
        self._callbacks = []

    def _complete(self, value, exc) -> None:
        with self._cond:
            if self._done:
                raise InvalidStateError("future already completed")
            self._value, self._exc, self._done = value, exc, True
            callbacks, self._callbacks = self._callbacks, []
            self._cond.notify_all()
        for fn in callbacks:  # outside the lock
            self._safe_call(fn)

    def set_result(self, value) -> None:
        self._complete(value, None)

    def set_exception(self, exc: BaseException) -> None:
        self._complete(None, exc)

    def _wait(self, timeout):
        with self._cond:
            if not self._cond.wait_for(lambda: self._done, timeout):
                raise TimeoutError("future not done")

    def result(self, timeout: float | None = None):
        self._wait(timeout)
        if self._exc is not None:
            raise self._exc
        return self._value

    def exception(self, timeout: float | None = None):
        self._wait(timeout)
        return self._exc

    def done(self) -> bool:
        with self._cond:
            return self._done

    def add_done_callback(self, fn) -> None:
        with self._cond:
            if not self._done:
                self._callbacks.append(fn)  # decided under the lock -> runs exactly once
                return
        self._safe_call(fn)

    def _safe_call(self, fn) -> None:
        try:
            fn(self)
        except Exception:
            pass  # a real implementation would log this
