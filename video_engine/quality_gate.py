"""Measure temporal changes without retaining a whole animation."""
import numpy as np

def inspect_frames(frames):
    previous = None
    count = static = 0
    total = 0.0
    if frames is None:raise ValueError("Missing frames")
    for index,frame in enumerate(frames,1):
        if isinstance(getattr(frame,"size",None),tuple) and 0 in frame.size:
            raise ValueError(f"Empty frame at position {index}")
        if not callable(getattr(frame, "convert", None)):
            raise ValueError(f"Invalid frame format at position {index}")
        # Pillow objects have size, not shape. Signed arithmetic prevents uint8 wrap.
        pixels = np.asarray(frame.convert("RGB"), dtype=np.int16)
        if not pixels.size:
            raise ValueError("Empty frame")
        if previous is not None:
            if pixels.shape != previous.shape:
                raise ValueError("Inconsistent frame size")
            delta = float(np.abs(pixels - previous).mean())
            total += delta
            static += int(delta == 0)
        previous = pixels
        count += 1
    if count < 2:
        raise ValueError("At least two frames required")
    return {"frames": count, "mean_change": total / (count - 1),
            "static_fraction": static / (count - 1)}
