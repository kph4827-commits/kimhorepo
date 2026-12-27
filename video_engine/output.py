"""Write raw frames atomically without retaining the whole sequence."""
import os
import tempfile
from pathlib import Path

def write_raw_frames(frames, destination):
    destination = Path(destination)
    count = 0
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            tmp = stream.name
            for frame in frames:
                if not isinstance(frame, bytes):
                    raise TypeError("Expected bytes")
                stream.write(frame)
                count += 1
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, destination)
        return count
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
