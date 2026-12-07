"""
Q9. Bounded-concurrency map over a huge or infinite stream  (executor pattern, ~30 min)

executor.map(fn, items) submits EVERYTHING up front: 10M items -> 10M futures in memory, and an
infinite generator never returns. Write generators that keep at most `max_in_flight` calls
submitted-but-not-yet-yielded at any time and pull from `items` lazily.

  bounded_map(fn, items, max_in_flight) -> iterator
        yields fn(item) results IN INPUT ORDER. Exceptions from fn propagate to the consumer
        when that result is reached.
  bounded_map_unordered(fn, items, max_in_flight) -> iterator
        yields results AS THEY COMPLETE (faster when call times vary a lot).

Ways to write it:
  ordered   : deque of futures; prime it with max_in_flight submits, then repeatedly
              popleft().result(), yield it, submit the next item.
  unordered : set of futures + concurrent.futures.wait(..., return_when=FIRST_COMPLETED).
  Alternative for both: a Semaphore(max_in_flight) acquired before submit and released in a
  done-callback (also the classic way to bound `executor.submit` in general).
Follow-ups: What is head-of-line blocking in the ordered version? How does this map to
asyncio (asyncio.Semaphore + asyncio.as_completed)?

Test: pytest Concurrency/BuildIt/tests/test_q09_bounded_map.py
"""
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


def bounded_map(fn, items, max_in_flight: int):
    raise NotImplementedError


def bounded_map_unordered(fn, items, max_in_flight: int):
    raise NotImplementedError
