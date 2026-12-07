import time
import concurrent.futures
import threading
from contextlib import contextmanager


class ReadWriteLock:
    def __init__(self):
        # Base lock used to protect internal state variables
        self._monitor = threading.Lock()
        # Condition variable for thread signaling
        self._condition = threading.Condition(self._monitor)

        self._readers_count = 0
        self._writers_waiting = 0
        self._writer_active = False

    # --- Read Lock Methods ---

    def acquire_read(self):
        """Acquire a read lock. Blocks if a writer is active or waiting."""
        with self._monitor:
            # Prevent writer starvation by waiting if a writer is active OR waiting
            while self._writer_active or self._writers_waiting > 0:
                self._condition.wait()
            self._readers_count += 1

    def release_read(self):
        """Release a read lock."""
        with self._monitor:
            if self._readers_count == 0:
                raise RuntimeError("Cannot release a read lock that wasn't acquired.")
            self._readers_count -= 1
            # If no more readers are active, wake up a waiting writer
            if self._readers_count == 0:
                self._condition.notify_all()

    # --- Write Lock Methods ---

    def acquire_write(self):
        """Acquire an exclusive write lock. Blocks if any read or write lock is active."""
        with self._monitor:
            self._writers_waiting += 1
            try:
                # Wait until there are no active readers and no active writer
                while self._readers_count > 0 or self._writer_active:
                    self._condition.wait()
            finally:
                self._writers_waiting -= 1
            self._writer_active = True

    def release_write(self):
        """Release the exclusive write lock."""
        with self._monitor:
            if not self._writer_active:
                raise RuntimeError("Cannot release a write lock that wasn't acquired.")
            self._writer_active = False
            # Wake up waiting readers or writers
            self._condition.notify_all()

    # --- Context Managers for Idiomatic Python Usage ---

    @contextmanager
    def read_lock(self):
        """Context manager wrapper for reading."""
        self.acquire_read()
        try:
            yield
        finally:
            self.release_read()

    @contextmanager
    def write_lock(self):
        """Context manager wrapper for writing."""
        self.acquire_write()
        try:
            yield
        finally:
            self.release_write()


# Share this lock across your threads
rw_lock = ReadWriteLock()
shared_data = {"counter": 0}

def reader_worker(thread_id):
    with rw_lock.read_lock():
        # Multiple threads can execute this block concurrently
        print(f"[Thread {thread_id}] Reading data: {shared_data['counter']}")
        time.sleep(0.1)

def writer_worker(thread_id):
    with rw_lock.write_lock():
        # Only ONE thread can execute this block at a time
        print(f"[Thread {thread_id}] Writing data...")
        shared_data["counter"] += 1
        time.sleep(0.2)
        print(f"[Thread {thread_id}] Writing finished. New counter: {shared_data['counter']}")

# Run a concurrent simulation
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
    # Schedule mixed read and write operations
    futures = [
        executor.submit(reader_worker, 1),
        executor.submit(reader_worker, 2),
        executor.submit(writer_worker, 3),
        executor.submit(reader_worker, 4),
        executor.submit(writer_worker, 5),
    ]
