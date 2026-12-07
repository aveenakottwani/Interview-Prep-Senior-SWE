import threading


class ConditionRoundRobin:
    def __init__(self, n: int):
        self._n = n
        self._turn = 0
        self._cond = threading.Condition()

    def take_turn(self, worker_id: int, fn) -> None:
        with self._cond:
            self._cond.wait_for(lambda: self._turn == worker_id)
            try:
                fn()
            finally:
                self._turn = (worker_id + 1) % self._n
                self._cond.notify_all()


class SemaphoreRoundRobin:
    def __init__(self, n: int):
        self._n = n
        self._sems = [threading.Semaphore(1 if i == 0 else 0) for i in range(n)]

    def take_turn(self, worker_id: int, fn) -> None:
        self._sems[worker_id].acquire()
        try:
            fn()
        finally:
            self._sems[(worker_id + 1) % self._n].release()
