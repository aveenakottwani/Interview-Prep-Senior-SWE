"""
Q12. Thread-safe BLOCKING token bucket  (senior, ~30 min)
(Your Atlassian TokenBucketRateLimiter answers "allowed or not?". This one makes the caller wait.)

  TokenBucket(rate_per_sec, capacity)       starts FULL (capacity tokens). Refills continuously at
                                            rate_per_sec, never above capacity.
  try_acquire(tokens=1) -> bool             take tokens if available right now, never block.
  acquire(tokens=1, timeout=None) -> bool   block until `tokens` are available, then take them.
                                            False if the timeout runs out first.
                                            tokens > capacity -> ValueError (it could never succeed).

Use time.monotonic(). Refill lazily (compute tokens from elapsed time when someone asks).
No background refill thread.

Ways to write it:
  A. Lock only: in a loop, under the lock refill, then either take or compute the exact wait
     `(tokens - available) / rate`. Release the lock and time.sleep(min(wait, remaining timeout)).
  B. Condition: same math, but cond.wait(timeout=wait). Lets you add a close() that wakes sleepers.
  C. "Reserve the future": allow the token count to go negative. The caller computes its own
     wait time under the lock and sleeps outside it. FIFO-ish, one lock acquire per call.
     (This is how Guava's RateLimiter works.)
Follow-ups: Why NOT a background thread that adds 1 token every 1/rate seconds? Is your version
fair? Can a big request starve behind a stream of small ones? How would you share this limit
across 20 servers?

Test: pytest Concurrency/BuildIt/tests/test_q12_blocking_token_bucket.py
"""
import threading
import time


class TokenBucket:
    def __init__(self, rate_per_sec: float, capacity: int):
        raise NotImplementedError

    def try_acquire(self, tokens: int = 1) -> bool:
        raise NotImplementedError

    def acquire(self, tokens: int = 1, timeout: float | None = None) -> bool:
        raise NotImplementedError
