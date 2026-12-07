"""Shared test helpers.

By default the tests import YOUR stub files (Concurrency/BuildIt/qNN_*.py).
Run with BUILDIT=solutions to check them against the reference solutions instead.
"""
import importlib
import os
import threading
import time


def load(name):
    pkg = "Concurrency.BuildIt.solutions" if os.environ.get("BUILDIT") == "solutions" else "Concurrency.BuildIt"
    return importlib.import_module(f"{pkg}.{name}")


def start(fn, *args):
    """Run fn(*args) on a daemon thread. Returns (thread, box); box['result'] / box['error'] when done."""
    box = {}

    def target():
        try:
            box["result"] = fn(*args)
        except BaseException as e:  # noqa: BLE001 - surfaced to the test
            box["error"] = e

    t = threading.Thread(target=target, daemon=True)
    t.start()
    return t, box


def join_all(threads, timeout=5.0):
    """Join threads with an overall deadline; fail (not hang) if any is stuck."""
    deadline = time.monotonic() + timeout
    for t in threads:
        t.join(max(0.0, deadline - time.monotonic()))
    stuck = [t for t in threads if t.is_alive()]
    assert not stuck, f"{len(stuck)} thread(s) still blocked after {timeout}s (deadlock or missed notify?)"


class MaxTracker:
    """Records the peak number of threads inside a section at once."""

    def __init__(self):
        self._lock = threading.Lock()
        self.current = 0
        self.peak = 0

    def __enter__(self):
        with self._lock:
            self.current += 1
            self.peak = max(self.peak, self.current)

    def __exit__(self, *exc):
        with self._lock:
            self.current -= 1
