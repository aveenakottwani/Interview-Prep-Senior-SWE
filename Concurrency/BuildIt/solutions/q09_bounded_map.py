from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


def bounded_map(fn, items, max_in_flight: int):
    it = iter(items)
    with ThreadPoolExecutor(max_workers=max_in_flight) as ex:
        window = deque()
        for item in it:
            window.append(ex.submit(fn, item))
            if len(window) == max_in_flight:
                break
        while window:
            result = window.popleft().result()   # head-of-line: waits for the oldest
            nxt = next(it, _SENTINEL)
            if nxt is not _SENTINEL:
                window.append(ex.submit(fn, nxt))  # refill before yielding, keeps the pool busy
            yield result


def bounded_map_unordered(fn, items, max_in_flight: int):
    it = iter(items)
    with ThreadPoolExecutor(max_workers=max_in_flight) as ex:
        pending = set()
        for item in it:
            pending.add(ex.submit(fn, item))
            if len(pending) == max_in_flight:
                break
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for f in done:
                nxt = next(it, _SENTINEL)
                if nxt is not _SENTINEL:
                    pending.add(ex.submit(fn, nxt))
            for f in done:
                yield f.result()


_SENTINEL = object()
