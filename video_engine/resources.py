"""Conservative resource planning for parallel video processing."""
import os

def render_budget(width, height, memory_bytes, channels=4, cpu_limit=None):
    values = (width, height, memory_bytes, channels)
    if any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("Dimensions and memory budget must be positive integers")
    if cpu_limit is not None and (type(cpu_limit) is not int or cpu_limit < 1):
        raise ValueError("cpu_limit must be a positive integer")
    frame_bytes = width * height * channels
    slots = memory_bytes // frame_bytes
    if slots < 1:
        raise MemoryError("Budget cannot hold one raw frame")
    cpus = os.cpu_count() or 1
    workers = min(cpus, cpu_limit or cpus, slots)
    return {"workers": workers, "max_pending": min(slots, workers * 2),
            "frame_bytes": frame_bytes}
