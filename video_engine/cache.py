"""Bounded LRU cache for immutable encoded video frames."""
from collections import OrderedDict
from threading import RLock

class FrameCache:
    def __init__(self, max_bytes: int):
        if not isinstance(max_bytes, int) or max_bytes < 0:
            raise ValueError("max_bytes must be a nonnegative integer")
        self.max_bytes = max_bytes
        self._size = 0
        self._frames = OrderedDict()
        self._lock = RLock()

    @property
    def size_bytes(self):
        with self._lock:
            return self._size

    def get(self, key):
        with self._lock:
            if key not in self._frames:
                return None
            self._frames.move_to_end(key)
            return self._frames[key]

    def put(self, key, frame: bytes):
        if not isinstance(frame, bytes):
            raise TypeError("frame must be immutable bytes")
        with self._lock:
            if key in self._frames:
                self._size -= len(self._frames.pop(key))
            if not frame or len(frame) > self.max_bytes:
                return False
            while self._size + len(frame) > self.max_bytes:
                _, old = self._frames.popitem(last=False)
                self._size -= len(old)
            self._frames[key] = frame
            self._size += len(frame)
            return True

    def clear(self):
        with self._lock:
            self._frames.clear()
            self._size = 0
