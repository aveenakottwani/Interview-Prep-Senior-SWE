import threading


class ReentrantLock:
    """Way A: Condition + owner + count."""

    def __init__(self):
        self._cond = threading.Condition()
        self._owner = None
        self._count = 0

    def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        me = threading.get_ident()
        with self._cond:
            if self._owner == me:
                self._count += 1
                return True
            if not blocking:
                if self._owner is not None:
                    return False
            elif not self._cond.wait_for(lambda: self._owner is None, timeout):
                return False
            self._owner, self._count = me, 1
            return True

    def release(self) -> None:
        with self._cond:
            if self._owner != threading.get_ident():
                raise RuntimeError("cannot release un-acquired lock")
            self._count -= 1
            if self._count == 0:
                self._owner = None
                self._cond.notify()  # one thread can take it

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()


class ReentrantLockOnPlainLock:
    """Way B: the underlying Lock is held for the whole ownership period."""

    def __init__(self):
        self._lock = threading.Lock()
        self._owner = None
        self._count = 0

    def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        me = threading.get_ident()
        if self._owner == me:      # safe unlocked: only this thread can make it equal to me
            self._count += 1
            return True
        ok = self._lock.acquire(blocking, -1 if timeout is None else timeout) if blocking else self._lock.acquire(False)
        if ok:
            self._owner, self._count = me, 1
        return ok

    def release(self) -> None:
        if self._owner != threading.get_ident():
            raise RuntimeError("cannot release un-acquired lock")
        self._count -= 1
        if self._count == 0:
            self._owner = None
            self._lock.release()

    __enter__ = ReentrantLock.__enter__
    __exit__ = ReentrantLock.__exit__
