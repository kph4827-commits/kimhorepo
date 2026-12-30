"""Bound ordered rendering by estimated raw and intermediate buffer sizes."""
from dataclasses import dataclass
import os

from .parallel import render_ordered
from .timing import frame_times


@dataclass(frozen=True)
class BufferPlan:
    workers: int
    pending: int
    frame_bytes: int
    scratch_per_worker: int
    estimated_bytes: int


def _available_cpu_count():
    """Prefer process-visible CPUs over system-wide counts on constrained hosts."""
    affinity = getattr(os, "sched_getaffinity", None)
    if affinity is not None:
        try:
            count = len(affinity(0))
        except (OSError, NotImplementedError):
            pass
        else:
            if count:
                return count
    count_cpus = getattr(os, "process_cpu_count", None) or os.cpu_count
    return count_cpus() or 1


def plan_buffers(width, height, memory_bytes, *, channels=4,
                 supersampling=1, scratch_buffers=2, cpu_limit=None):
    """Estimate buffers, not process RSS; account for supersampled scratch."""
    for label, value in (
        ("width", width), ("height", height), ("memory_bytes", memory_bytes),
        ("channels", channels), ("supersampling", supersampling),
    ):
        if type(value) is not int or value < 1:
            raise ValueError(f"{label} must be a positive integer")
    if type(scratch_buffers) is not int or scratch_buffers < 0:
        raise ValueError("scratch_buffers must be a nonnegative integer")
    if cpu_limit is not None and (type(cpu_limit) is not int or cpu_limit < 1):
        raise ValueError("cpu_limit must be positive")
    frame_bytes = width * height * channels
    scratch = frame_bytes * supersampling ** 2 * scratch_buffers
    available = _available_cpu_count()
    cap = min(available, cpu_limit or available)
    workers = min(cap, memory_bytes // (frame_bytes + scratch))
    if workers < 1:
        raise MemoryError("Budget cannot hold one output and its scratch buffers")
    pending = min(workers * 2, (memory_bytes - workers * scratch) // frame_bytes)
    return BufferPlan(workers, pending, frame_bytes, scratch,
                      pending * frame_bytes + workers * scratch)


def render_budgeted(renderer, duration, fps, width, height, memory_bytes, **options):
    """Renderer receives (index, timestamp) and returns immutable raw bytes."""
    plan = plan_buffers(width, height, memory_bytes, **options)

    def checked(item):
        frame = renderer(*item)
        if not isinstance(frame, bytes) or len(frame) != plan.frame_bytes:
            raise ValueError(f"Invalid frame {item[0]}")
        return frame

    yield from render_ordered(checked, frame_times(duration, fps),
                              workers=plan.workers, max_pending=plan.pending)


def auto_tile_rows(width,height,*,workspace_bytes=8*1024**2,max_rows=256):
    """Choose a stripe height from an estimated vignette-only workspace.

    Uses 32 bytes/pixel for float RGB, float64 gain and temporaries. This is
    not a bound on Pillow, NumPy allocator, other effects or process RSS.
    """
    for v in (width,height,workspace_bytes,max_rows):
        if type(v) is not int or v<1:raise ValueError("Positive integer options required")
    row_bytes=width*32
    if workspace_bytes<row_bytes:
        raise MemoryError("Tile workspace cannot hold one estimated stripe row")
    return min(height,max_rows,workspace_bytes//row_bytes)
