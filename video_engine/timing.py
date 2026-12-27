"""Dependency-free frame timing helpers for video rendering."""
import math


def frame_times(duration: float, fps: float):
    """Yield frame index and timestamp without accumulated drift."""
    if not math.isfinite(duration) or not math.isfinite(fps) or duration < 0 or fps <= 0:
        raise ValueError('Expected finite duration >= 0 and fps > 0')
    for index in range(math.ceil(duration * fps)):
        yield index, index / fps


def smoothstep(t: float) -> float:
    """Clamped cubic easing for smooth motion transitions."""
    if not math.isfinite(t):
        raise ValueError('Expected finite progress')
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def interpolate(start: float, end: float, progress: float) -> float:
    return start + (end - start) * smoothstep(progress)
