"""
Q7. N-thread round robin  (ordering puzzle, ~20 min). A generalization of LC 1115 / 1116.

N worker threads, ids 0..N-1, each call take_turn(my_id, fn) `rounds` times, started in ANY order.
fn must run in strict order: 0, 1, ..., N-1, 0, 1, ... (worker 0 goes first).

  RoundRobin(n)
  take_turn(worker_id, fn) -> None   block until it is worker_id's turn, run fn(), pass the turn to
                                     (worker_id + 1) % n. If fn raises, still pass the turn, then re-raise.

Implement it two ways (same tests run against both):
  ConditionRoundRobin : one Condition + `turn` int, wait_for(turn == my_id), notify_all
  SemaphoreRoundRobin : a ring of n Semaphores; sems[0] starts at 1, others at 0;
                        acquire your own, release the next one

Follow-ups:
  - With N=100, why is the Condition version slow? (notify_all wakes 99 threads so 1 can proceed.)
    Fix: one Condition per worker that shares a single Lock, or the semaphore ring.
  - Why is `try/finally` around fn important here? (An exception would stall everyone.)

Test: pytest Concurrency/BuildIt/tests/test_q07_round_robin.py
"""
import threading


class ConditionRoundRobin:
    def __init__(self, n: int):
        raise NotImplementedError

    def take_turn(self, worker_id: int, fn) -> None:
        raise NotImplementedError


class SemaphoreRoundRobin:
    def __init__(self, n: int):
        raise NotImplementedError

    def take_turn(self, worker_id: int, fn) -> None:
        raise NotImplementedError
