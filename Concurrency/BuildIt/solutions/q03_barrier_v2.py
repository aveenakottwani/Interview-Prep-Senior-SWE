import threading


class BrokenBarrierError(RuntimeError):
    pass


class Barrier:
    def __init__(self, parties: int, action=None, timeout: float | None = None):
        if parties < 1:
            raise ValueError("parties must be >= 1")
        self._parties = parties
        self._action = action
        self._default_timeout = timeout
        self._cond = threading.Condition()
        self._count = 0          # arrivals in the current round
        self._generation = 0     # bumps each time a round completes
        self._broken = False

    def wait(self, timeout: float | None = None) -> int:
        if timeout is None:
            timeout = self._default_timeout
        with self._cond:
            if self._broken:
                raise BrokenBarrierError
            gen = self._generation
            index = self._count
            self._count += 1

            if self._count == self._parties:
                # Last arrival: run the action before releasing anyone.
                try:
                    if self._action:
                        self._action()
                except BaseException:
                    self._break()
                    raise
                self._generation += 1
                self._count = 0
                self._cond.notify_all()
                return index

            self._cond.wait_for(lambda: gen != self._generation or self._broken, timeout)
            if gen != self._generation:   # our round completed (even if broken later)
                return index
            if not self._broken:          # we timed out: break it for everyone
                self._break()
            raise BrokenBarrierError

    def _break(self) -> None:  # caller holds the lock
        self._broken = True
        self._count = 0
        self._cond.notify_all()

    def abort(self) -> None:
        with self._cond:
            self._break()

    @property
    def broken(self) -> bool:
        with self._cond:
            return self._broken

    @property
    def n_waiting(self) -> int:
        with self._cond:
            return 0 if self._broken else self._count
