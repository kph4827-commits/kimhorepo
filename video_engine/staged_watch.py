"""Cooperative background monitor for a private render staging directory."""
from pathlib import Path
from math import isfinite
from threading import Event,Thread

class StagedOutputWatch:
    """Poll local MP4 sizes and report a latched error at cooperative checks.

    Cannot kill a blocked FFmpeg process, or guarantee a hard disk quota.
    The owner must check before publishing and close the private directory.
    """
    def __init__(self,directory,max_bytes,interval=.1):
        if type(max_bytes) is not int or max_bytes<1 or not isfinite(interval) or not .01<=interval<=60:
            raise ValueError("Invalid staging watchdog settings")
        self.directory=Path(directory);self.max_bytes=max_bytes;self.interval=interval
        self._stop=Event();self._failed=Event();self._error=None
        self._thread=Thread(target=self._run,daemon=True,name="staged-output-watch")
    def _sample(self):
        total=0
        for path in self.directory.glob("*.mp4"):
            try:total+=path.stat().st_size
            except FileNotFoundError:pass
        if total>self.max_bytes:raise ValueError("Background staged output limit exceeded")
    def _run(self):
        while not self._stop.wait(self.interval):
            try:self._sample()
            except Exception as exc:
                self._error=exc;self._failed.set();return
    def check(self):
        if self._failed.is_set():raise self._error
        self._sample()
    def __enter__(self):
        self.check();self._thread.start();return self
    def __exit__(self,exc_type,exc,tb):
        self._stop.set();self._thread.join()
