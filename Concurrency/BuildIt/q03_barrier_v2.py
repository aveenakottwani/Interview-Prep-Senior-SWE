"""
Q3. Barrier v2: action, timeout, abort  (core, ~30 min)

You already built BarrierObject (generation counter). Now make it match threading.Barrier's
contract, the follow-up interviewers ask next: "what happens if a thread never arrives?"

  Barrier(parties, action=None, timeout=None)
  wait(timeout=None) -> int
        Block until `parties` threads have called wait(). Returns a unique arrival index
        0..parties-1 within the round. Reusable across rounds (cyclic).
        - action: if given, called exactly once per round by the LAST arriving thread,
          BEFORE anyone is released. If action raises, the barrier breaks and the last
          thread re-raises that exception.
        - timeout (per call, falling back to the constructor default): if it expires, the
          barrier breaks and the timed-out thread raises BrokenBarrierError.
  abort()          break the barrier; all current and future waiters raise BrokenBarrierError.
  broken -> bool   (property)
  n_waiting -> int (property) threads currently blocked in wait()

Once broken, the barrier stays broken (no reset needed for this question).

Ways to write it:
  A. Condition + count + generation (your BarrierObject) + a `broken` flag
  B. Two Semaphores "turnstile" design (Allen Downey, Little Book of Semaphores). Harder; try it after A.
Follow-ups: Why does a broken barrier have to wake everyone? Why can't a waiter just check `count`
after waking up (what happens if the next round has already started)?

Test: pytest Concurrency/BuildIt/tests/test_q03_barrier_v2.py
"""
import threading


class BrokenBarrierError(RuntimeError):
    pass


class Barrier:
    def __init__(self, parties: int, action=None, timeout: float | None = None):
        raise NotImplementedError

    def wait(self, timeout: float | None = None) -> int:
        raise NotImplementedError

    def abort(self) -> None:
        raise NotImplementedError

    @property
    def broken(self) -> bool:
        raise NotImplementedError

    @property
    def n_waiting(self) -> int:
        raise NotImplementedError
