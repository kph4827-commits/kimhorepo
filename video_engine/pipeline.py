"""Streaming raw-frame rendering pipeline."""
from .timing import frame_times
from .resources import render_budget
from .parallel import render_ordered

def render_frames(renderer, duration, fps, width, height, memory_bytes, channels=4, cpu_limit=None):
    budget = render_budget(width, height, memory_bytes, channels, cpu_limit)
    def render_one(item):
        index, timestamp = item
        frame = renderer(index, timestamp)
        if not isinstance(frame, bytes) or len(frame) != budget["frame_bytes"]:
            raise ValueError(f"Invalid rendered frame {index}")
        return frame
    yield from render_ordered(render_one, frame_times(duration, fps),
                              workers=budget["workers"],
                              max_pending=budget["max_pending"])
