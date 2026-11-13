# Concurrency Primitive Practice: Which Tool Fits?

For each problem: **(1) name the primitive(s) before coding**, (2) explain why the others don't fit, (3) implement in Python with `threading`, (4) write a driver using `ThreadPoolExecutor` that proves it works (and ideally that it *fails* without the primitive).

Primitives in play: `Lock`, `RLock`, `Semaphore` / `BoundedSemaphore`, `Event`, `Condition`, `Barrier`, `queue.Queue`.

Answers are collapsed. Don't open them until you've committed to a choice.

---

## Warm-up (one primitive, clear signal)

### Q1. Database connection cap
A web server has 50 request-handling threads but the database allows only **5 simultaneous connections**. Any thread over the limit must block until a connection frees up.

<details><summary>Answer</summary>

**`BoundedSemaphore(5)`**: it counts available permits. Bounded catches an accidental double `release()`. A Lock only allows 1; Condition works but means hand-rolling a semaphore.
</details>

### Q2. Don't serve until warmed up
A service starts 20 worker threads immediately, but they must not process requests until the main thread finishes loading a config file and warming a cache. After that, they never wait again.

<details><summary>Answer</summary>

**`Event`**: a one-shot "it's ready" broadcast. Workers call `ready.wait()`, main calls `ready.set()`. Once set, `wait()` returns immediately forever. Barrier is wrong: main isn't a "peer" and you don't want rounds.
</details>

### Q3. Graceful shutdown of pollers
Background threads poll an API every 30 seconds in a loop. On shutdown, they must exit **promptly**, not after finishing a 30s sleep.

<details><summary>Answer</summary>

**`Event`** as a stop flag, using `stop.wait(timeout=30)` instead of `time.sleep(30)`. It's an interruptible sleep. Loop: `while not stop.wait(30): poll()`.
</details>

### Q4. Shared hit counter
100 threads each increment a shared `hits` counter 10,000 times. Final value must be exactly 1,000,000.

<details><summary>Answer</summary>

**`Lock`**: trap question. No waiting/signaling is needed, just mutual exclusion. Reaching for Semaphore/Condition here is over-engineering.
</details>

---

## Core (pick between two plausible tools)

### Q5. Multiplayer game rounds
A turn-based game has 4 player threads. Each round, every player submits a move; the round resolves only when **all 4** have submitted, then everyone proceeds to the next round. This repeats for 10 rounds.

<details><summary>Answer</summary>

**`Barrier(4, action=resolve_round)`**: N peers wait for each other, **repeatedly**. The `action` runs once per round (in one thread) to resolve the moves. Event doesn't reset itself cleanly between rounds; that's exactly the generation bug your `BarrierObject` solves.
</details>

### Q6. Main waits for workers to initialize (but workers don't wait for each other)
Main spawns 8 workers. Each does slow setup, signals "I'm ready", and **continues immediately** to other work. Main must block until all 8 have signaled. (Java calls this a `CountDownLatch`.) Python has no latch.

<details><summary>Answer</summary>

**`Condition` + counter** (or a `Semaphore(0)` that main acquires 8 times). A Barrier is wrong because it would make workers block for each other. Build it: `count_down()` decrements under the condition and `notify_all()` at 0; `wait()` loops `while count > 0: cond.wait()`.
</details>

### Q7. Bounded blocking queue
Implement `BoundedBuffer(capacity)` with `put(x)` (blocks when full) and `get()` (blocks when empty). Don't use `queue.Queue`.

<details><summary>Answer</summary>

**`Condition`**: ideally two (`not_full`, `not_empty`) sharing one `Lock`, each waited on in a `while` loop. Alternative: two Semaphores (`empty_slots=Semaphore(cap)`, `filled=Semaphore(0)`) plus a Lock for the deque. Be ready to explain why you need the `while` (spurious wakeups / another consumer stole the item).
</details>

### Q8. Pause / resume all workers
A crawler has 10 worker threads. An admin can call `pause()` and `resume()` at any time. Paused workers must block before their next fetch; resume releases them all.

<details><summary>Answer</summary>

**`Event`** where *set = running*. Workers call `running.wait()` at the top of each loop. `pause()` → `clear()`, `resume()` → `set()`. Unlike Q2, an Event *can* be cleared, and it fits because it's a level ("are we running?"), not a count.
</details>

### Q9. One-time result shared by many readers (a Future)
Implement `Future` with `set_result(v)` (called once by a producer) and `result(timeout=None)` that blocks any number of callers until the value exists.

<details><summary>Answer</summary>

**`Event` + a stored value** (set the value *before* `event.set()`). Condition also works but Event is the simpler, idiomatic fit for a one-shot state change. Extension: add `set_exception` and re-raise in `result()`.
</details>

---

## Ordering puzzles (LeetCode Concurrency set)

### Q10. Print in order (LC 1114)
Three threads call `first()`, `second()`, `third()` in random order. Output must always be `first second third`.

<details><summary>Answer</summary>

**Two `Event`s** (`first_done`, `second_done`). Semaphores initialized to 0 also work. Each is a one-time handoff, so Event reads most clearly.
</details>

### Q11. FooBar alternately (LC 1115)
Thread A prints `foo` n times, thread B prints `bar` n times. Output must be `foobarfoobar...`.

<details><summary>Answer</summary>

**Two `Semaphore`s**: `foo_sem=Semaphore(1)`, `bar_sem=Semaphore(0)`; each thread acquires its own and releases the other's. Event is risky here because you'd need to clear/set atomically. Semaphores handle repeated ping-pong naturally.
</details>

### Q12. Zero-Even-Odd (LC 1116)
Three threads: one prints `0`, one prints even numbers, one prints odd numbers. For n=5: `0102030405`.

<details><summary>Answer</summary>

**Three `Semaphore`s** (`zero=1`, `even=0`, `odd=0`). The zero thread decides which one to release next based on `i`. Alternatively, use one `Condition` with a shared `turn` variable and `wait_for(lambda: turn == ...)`.
</details>

### Q13. Building H2O (LC 1117)
Hydrogen and oxygen threads arrive randomly. Molecules must form in groups of exactly **2 H + 1 O**. No thread from the next molecule may bond before the current one is complete.

<details><summary>Answer</summary>

**`Semaphore(2)` for H + `Semaphore(1)` for O + `Barrier(3)`**. The semaphores admit exactly the right mix; the barrier holds the 3 until the molecule is complete, then each releases its own semaphore. This is the classic "combine primitives" question.
</details>

---

## Senior-level (design + edge cases)

### Q14. Per-user upload limit
Each user may have at most 3 concurrent uploads; different users are independent. Users are created dynamically.

<details><summary>Answer</summary>

**`dict[user_id → BoundedSemaphore(3)]`**, guarded by a `Lock` for get-or-create (use `setdefault` under the lock). Follow-ups: how do you garbage-collect idle users' semaphores safely? (Ref-count under the lock.)
</details>

### Q15. Delayed task scheduler
`schedule(task, run_at)` from any thread. A single dispatcher thread runs tasks at their time. If a new task is scheduled **earlier** than the one the dispatcher is sleeping on, it must wake up and re-plan.

<details><summary>Answer</summary>

**`Condition` + min-heap**. Dispatcher: `cond.wait(timeout=next_run - now)`; `schedule()` pushes to the heap and calls `notify()`. Event can't carry "re-check the heap" semantics cleanly, and `sleep` can't be interrupted.
</details>

### Q16. Single-lane bridge
Cars arrive from the North and South. At most 3 cars on the bridge at once, all in the **same direction**. Avoid starving one side.

<details><summary>Answer</summary>

**`Condition`** with state `(direction, on_bridge, waiting_north, waiting_south)` and a predicate in `wait_for`. A Semaphore(3) alone can't enforce "same direction". Starvation fix: after K cars in one direction, switch if the other side is waiting.
</details>

### Q17. Dining philosophers
5 philosophers, 5 forks (one between each pair). Each needs both adjacent forks to eat. Prevent deadlock.

<details><summary>Answer</summary>

**5 `Lock`s + either lock ordering** (always pick the lower-numbered fork first) **or a `Semaphore(4)` "waiter"** so at most 4 try at once. Be ready to name the four Coffman conditions and which one each fix breaks.
</details>

### Q18. Parallel phases with a merge step
Matrix computation: 4 threads each compute a strip of the grid for step *k*. Step *k+1* reads neighbors' strips, so nobody may start *k+1* until all finish *k*. After each step, exactly one thread checks for convergence and everyone stops if converged.

<details><summary>Answer</summary>

**`Barrier(4, action=check_convergence)`**, with the action setting a shared `done` flag (or an `Event`). Everyone reads the flag after `wait()` returns. Edge case: if one worker crashes, call `barrier.abort()` so the others get `BrokenBarrierError` instead of hanging forever.
</details>

---

<details><summary><b>Decision cheat sheet (read after finishing)</b></summary>

| Signal in the problem | Primitive |
|---|---|
| "only one at a time" on shared data | `Lock` |
| "at most N at a time" / pool / permits | `Semaphore` / `BoundedSemaphore` |
| "wait until X has happened" (one-shot or on/off flag), many waiters | `Event` |
| "N peers all wait for each other", repeating rounds/phases | `Barrier` |
| "wait until an arbitrary predicate on shared state is true" | `Condition` (+ `while` / `wait_for`) |
| producer/consumer handoff | `queue.Queue` (or Condition if asked to build it) |
| strict turn-taking between threads | `Semaphore` pairs, or `Condition` + `turn` var |
| interruptible sleep | `Event.wait(timeout)` or `Condition.wait(timeout)` |

**Rule of thumb:** Condition is the general tool; the others are shortcuts for common patterns. If none of the shortcuts fits exactly, use a Condition.
</details>
