import json
import sys
import threading
from contextlib import contextmanager


class ReadWriteLock:
    """Writer-preferring readers-writer lock with separate wait queues.

    One mutex guards the state; two Conditions share it:
      _can_read  - readers sleep here
      _can_write - writers sleep here
    Each release wakes only the group that can actually make progress.
    Non-reentrant, no upgrade or downgrade. Callers must pair acquire/release.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._can_read = threading.Condition(self._lock)
        self._can_write = threading.Condition(self._lock)
        self._readers = 0               # readers currently holding the lock
        self._writers_waiting = 0       # writers blocked in acquire_write
        self._writer_active = False     # a writer currently holds the lock

    def _wake_next(self):
        """Call with the mutex held, when the lock may have become free."""
        if self._writer_active or self._readers > 0:
            return                              # still held: nobody can proceed
        if self._writers_waiting > 0:
            self._can_write.notify()            # exactly one writer can enter
        else:
            self._can_read.notify_all()         # no writers: let every reader in

    def acquire_read(self):
        with self._lock:
            # New readers yield to an active OR waiting writer (no writer starvation)
            while self._writer_active or self._writers_waiting > 0:
                self._can_read.wait()
            self._readers += 1

    def release_read(self):
        with self._lock:
            if self._readers == 0:
                raise RuntimeError("release_read without a matching acquire_read")
            self._readers -= 1
            self._wake_next()                   # only does anything for the last reader

    def acquire_write(self):
        with self._lock:
            self._writers_waiting += 1          # from now on, new readers are blocked
            acquired = False
            try:
                while self._readers > 0 or self._writer_active:
                    self._can_write.wait()
                self._writer_active = True
                acquired = True
            finally:
                self._writers_waiting -= 1
                if not acquired:
                    # We may have consumed a notify() meant to let a writer in.
                    # Pass it on so the wakeup isn't lost.
                    self._wake_next()

    def release_write(self):
        with self._lock:
            if not self._writer_active:
                raise RuntimeError("release_write without a matching acquire_write")
            self._writer_active = False
            self._wake_next()

    @contextmanager
    def read(self):
        self.acquire_read()
        try:
            yield
        finally:
            self.release_read()

    @contextmanager
    def write(self):
        self.acquire_write()
        try:
            yield
        finally:
            self.release_write()


def run(writers: int, readers: int, iterations: int, initial: int) -> dict:
    lock = ReadWriteLock()
    shared = {"value": initial}
    read_counts = [0] * readers             # one slot per reader: no shared counter to race on

    def writer():
        for _ in range(iterations):
            with lock.write():
                shared["value"] += 1

    def reader(slot):
        done = 0
        for _ in range(iterations):
            with lock.read():
                _ = shared["value"]
            done += 1
        read_counts[slot] = done

    threads = [threading.Thread(target=writer) for _ in range(writers)]
    threads += [threading.Thread(target=reader, args=(i,)) for i in range(readers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    return {"value": shared["value"], "reads": sum(read_counts)}


def main():
    cfg = json.load(sys.stdin)
    result = run(cfg["writers"], cfg["readers"], cfg["iterations"], cfg["initial"])
    print(json.dumps(result))


if __name__ == "__main__":
    main()