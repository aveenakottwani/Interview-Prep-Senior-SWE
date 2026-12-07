"""
Q4. ReentrantLock from a plain Lock  (core, ~20 min)

Build an RLock using only threading.Lock / threading.Condition (no threading.RLock).

  acquire(blocking=True, timeout=None) -> bool
        If the calling thread already owns the lock, increment the hold count and return True
        immediately. Otherwise block until it is free (or timeout / non-blocking -> False).
  release()
        Decrement the hold count; the lock is free only when it reaches 0.
        Releasing a lock you do not own raises RuntimeError.
  Supports `with lock:`.

Ways to write it:
  A. Condition + owner (threading.get_ident()) + count
  B. Plain Lock as the "real" lock + owner/count fields. Which fields can you read without a
     lock, and why is `owner == me` safe to check unlocked? (Only I can set it to me.)
Follow-ups: When do you actually need reentrancy (recursive calls, callbacks into the same object)?
Why do many style guides prefer a plain Lock anyway?

Test: pytest Concurrency/BuildIt/tests/test_q04_reentrant_lock.py
"""
import threading


class ReentrantLock:
    def __init__(self):
        raise NotImplementedError

    def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        raise NotImplementedError

    def release(self) -> None:
        raise NotImplementedError

    def __enter__(self):
        raise NotImplementedError

    def __exit__(self, *exc):
        raise NotImplementedError
