"""Bounded parallel frame processing with ordered output."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor

def render_ordered(render, frames, workers=2, max_pending=4):
    """Yield rendered frames in input order; bound outstanding work."""
    if workers < 1 or max_pending < 1:
        raise ValueError("workers and max_pending must be positive")
    pending = deque()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        try:
            for frame in frames:
                pending.append(pool.submit(render, frame))
                if len(pending) >= max_pending:
                    yield pending.popleft().result()
            while pending:
                yield pending.popleft().result()
        finally:
            for future in pending:
                future.cancel()
