"""
Q8. "Volley shot": return as soon as ANY call returns True  (executor pattern, ~25 min)
(Python version of Temporal/VolleyShot.java.)

  first_true(fn, items, max_workers=16) -> bool
        Call fn(item) for every item concurrently (fn is blocking, IO-bound, 0.1-10 s).
        Return True THE MOMENT any call returns True. Do not wait for the slow ones.
        Return False only after every call returned False. An exception counts as False.
        Calls that have not started yet must be cancelled once the answer is known.

THE TRAP: `with ThreadPoolExecutor() as ex:` calls shutdown(wait=True) on exit, which blocks
until every running call finishes, so the "early return" waits anyway. The tests time this.

Ways to write it (try all three, keep the one you'd use in an interview):
  A. ex.submit + as_completed, then ex.shutdown(wait=False, cancel_futures=True)
  B. concurrent.futures.wait(pending, return_when=FIRST_COMPLETED) in a loop
  C. Plain threads + a shared Event (`found`) + a counter of finished calls under a Lock;
     the main thread waits on a Condition for (found or finished == len(items))
Follow-ups: You can't kill a running Python thread. What does "cancel" actually mean for a call
that has already started? How would you pick max_workers for an IO-bound call (1e3 items, 1-10 s each)?

Test: pytest Concurrency/BuildIt/tests/test_q08_first_true.py
"""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait


def first_true(fn, items, max_workers: int = 16) -> bool:
    raise NotImplementedError
