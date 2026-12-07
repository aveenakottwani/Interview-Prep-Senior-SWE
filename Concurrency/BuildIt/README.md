# Build It: Concurrency Implementation Drills

`../PracticeQuestions.md` asks *which* primitive fits a problem. This folder makes you **build** the
primitive or pattern, the way you built `BarrierObject.py`, and checks it with tests that hunt for
deadlocks, lost wakeups and races.

## How to practice

1. Open a `qNN_*.py` file. The docstring is the interview prompt: spec, "Ways to write it", follow-ups.
2. Set a timer for the time shown next to the question. Fill in the stub.
3. Run its tests (the repo's `pytest.ini` already puts the repo root on the path):
   ```bash
   pytest Concurrency/BuildIt/tests/test_q03_barrier_v2.py
   ```
   Tests use timeouts, so a deadlock shows up as a failure instead of hanging pytest.
4. Solve it **a second way** from the "Ways" list. Some test files check extra classes when you add
   them (e.g. `CountDownLatchManualLoop` in Q1, `ReentrantLockOnPlainLock` in Q4,
   `first_true_wait` / `first_true_threads` in Q8).
5. Answer the follow-ups out loud. That's what separates a senior answer from a working one.
6. Only then compare with `solutions/`. To check the reference solutions themselves:
   `BUILDIT=solutions pytest Concurrency/BuildIt/tests`

## Questions

| # | File | Builds | Primitives you'll use | Level |
|---|------|--------|------------------------|-------|
| 1 | `q01_countdown_latch.py` | Java's `CountDownLatch` | Condition | warm-up |
| 2 | `q02_semaphore.py` | `Semaphore` + `BoundedSemaphore` | Condition, `notify(n)` | warm-up |
| 3 | `q03_barrier_v2.py` | Your barrier + action, timeout, abort, `BrokenBarrierError` | Condition + generation | core |
| 4 | `q04_reentrant_lock.py` | `RLock` | Condition or Lock + owner/count | core |
| 5 | `q05_bounded_blocking_queue.py` | Blocking queue, **two ways** | 2 Conditions / 2 Semaphores + Lock | core |
| 6 | `q06_future.py` | `Future` with callbacks | Event or Condition | core |
| 7 | `q07_round_robin.py` | N-thread strict turn order, **two ways** | Condition + turn / Semaphore ring | puzzle |
| 8 | `q08_first_true.py` | "Volley shot": return on first True, cancel the rest | `as_completed`, `wait(FIRST_COMPLETED)`, Event | executor |
| 9 | `q09_bounded_map.py` | Lazy map with ≤ k in flight, ordered + unordered | ThreadPoolExecutor, deque, `wait` | executor |
| 10 | `q10_delayed_executor.py` | Delayed task scheduler with cancel | heap + Condition + pool | senior |
| 11 | `q11_thread_pool.py` | `ThreadPoolExecutor` from scratch | Queue + poison pills | senior |
| 12 | `q12_blocking_token_bucket.py` | Rate limiter that makes callers wait | Lock + monotonic math | senior |

Q8 and Q10 are the Python versions of `Temporal/Volleyshot.java` and `Temporal/DelayedExecutor.java`.

## Bugs these tests are designed to catch

- `if` instead of `while` around `wait()` (spurious wakeup / stolen item)
- `notify()` where `notify_all()` is required, or the reverse (thundering herd)
- Forgetting to recompute the remaining timeout after a wakeup
- Calling user code (callbacks, actions, tasks) while holding your lock
- `with ThreadPoolExecutor()` blocking an "early return" (Q8)
- `time.sleep()` where the thread must be woken early (Q10)
- Sleeping while holding a lock (Q12)
- Checking "is it shut down?" and "enqueue" non-atomically (Q11)
