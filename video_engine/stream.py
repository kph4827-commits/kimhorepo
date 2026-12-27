"""Real-time frame scheduling with optional late-frame skipping."""
import math
import time

def realtime_frames(renderer, duration, fps=30, drop_late=True, clock=time.monotonic, sleep=time.sleep):
    if not math.isfinite(duration) or not math.isfinite(fps) or duration < 0 or fps <= 0:
        raise ValueError("Invalid duration or fps")
    start = clock()
    count = math.ceil(duration * fps)
    index = 0
    while index < count:
        if drop_late:
            index = max(index, int(max(0, clock()-start)*fps))
            if index >= count:
                break
        deadline = start + index/fps
        delay = deadline-clock()
        if delay > 0:
            sleep(delay)
        yield index, index/fps, renderer(index,index/fps)
        index += 1
