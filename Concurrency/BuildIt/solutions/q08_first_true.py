import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait


def _safe(fn, item) -> bool:
    try:
        return bool(fn(item))
    except Exception:
        return False


def first_true(fn, items, max_workers: int = 16) -> bool:
    """Way A: as_completed. No `with` block, because its exit would wait for the slow calls."""
    items = list(items)
    if not items:
        return False
    ex = ThreadPoolExecutor(max_workers=min(max_workers, len(items)))
    try:
        futures = [ex.submit(_safe, fn, item) for item in items]
        return any(f.result() for f in as_completed(futures))  # any() stops at the first True
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def first_true_wait(fn, items, max_workers: int = 16) -> bool:
    """Way B: wait(FIRST_COMPLETED) loop."""
    items = list(items)
    if not items:
        return False
    ex = ThreadPoolExecutor(max_workers=min(max_workers, len(items)))
    try:
        pending = {ex.submit(_safe, fn, item) for item in items}
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            if any(f.result() for f in done):
                return True
        return False
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def first_true_threads(fn, items, max_workers: int = 16) -> bool:
    """Way C: raw threads pulling from a shared iterator; a Condition signals the answer."""
    items = list(items)
    cond = threading.Condition()
    state = {"found": False, "finished": 0}
    it = iter(items)

    def worker():
        while True:
            with cond:
                if state["found"]:
                    return              # "cancel": stop picking up new work
                item = next(it, _SENTINEL)
            if item is _SENTINEL:
                return
            ok = _safe(fn, item)
            with cond:
                state["finished"] += 1
                state["found"] = state["found"] or ok
                cond.notify()

    for _ in range(min(max_workers, len(items))):
        threading.Thread(target=worker, daemon=True).start()
    with cond:
        cond.wait_for(lambda: state["found"] or state["finished"] == len(items))
        return state["found"]


_SENTINEL = object()
