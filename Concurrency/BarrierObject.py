from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Condition


class BarrierObject:
    def __init__(self, limit: int):
        self.limit = limit
        self.counter = 0
        self.generation = 0
        self.condition = Condition()

    def wait(self):
        with self.condition:
            gen = self.generation
            self.counter += 1
            if self.counter == self.limit:
                # last arrival trips the barrier and starts a new round
                self.generation += 1
                self.counter = 0
                self.condition.notify_all()
            else:
                # wait until this round's generation has ended
                while gen == self.generation:
                    self.condition.wait()

barrierObject=BarrierObject(3)


def thread_worker(task_id:int):
    barrierObject.wait()
    task_id+=1
    return f"barrierObject released : {task_id}"


with ThreadPoolExecutor(max_workers=10) as executor:
    futures= {executor.submit(thread_worker,i):i for i in range(9)}


for future in as_completed(futures):
        task_id = futures[future]
        try:
            result = future.result() # Extracts the return value
            print(result)
        except Exception as e:
            print(f"Task {task_id} generated an exception: {e}")
