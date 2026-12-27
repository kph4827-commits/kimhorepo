"""Repeatable local CPU encoder comparison on an identical frame stream."""
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from .encode import CPUEncodingProfile,encode_mp4

@dataclass(frozen=True)
class EncodingMeasurement:
    profile: CPUEncodingProfile
    frames: int
    output_bytes: int
    elapsed_seconds: float
    input_sha256: str

    @property
    def frames_per_second(self):
        return self.frames/self.elapsed_seconds

def benchmark_encoding(frame_factory,profiles,*,width,height,fps,max_frames=300):
    """Measure wall time and size, not visual quality. Temporary MP4s are removed.

    Each profile gets a newly generated, identical frame stream. A SHA-256
    comparison rejects a nondeterministic factory. Wall time includes generation.
    The frame limit bounds the work per profile and closure releases generators.
    """
    profiles=tuple(profiles)
    if not callable(frame_factory):raise TypeError("Expected frame factory")
    if not profiles or len(profiles)>12 or any(not isinstance(p,CPUEncodingProfile) for p in profiles):
        raise ValueError("Provide 1–12 CPU profiles")
    if len(set(profiles))!=len(profiles):raise ValueError("Duplicate profile")
    if any(type(x) is not int or x<=0 or x%2 for x in (width,height)) or not isfinite(fps) or fps<=0:
        raise ValueError("Invalid video dimensions or FPS")
    if type(max_frames) is not int or max_frames<1:raise ValueError("Invalid frame limit")
    expected=None;results=[]
    with TemporaryDirectory() as d:
        for i,profile in enumerate(profiles):
            digest=sha256();count=0
            def checked():
                nonlocal count
                stream=frame_factory()
                try:
                    for frame in stream:
                        if count>=max_frames:raise ValueError("Benchmark frame limit exceeded")
                        if not isinstance(frame,bytes) or len(frame)!=width*height*4:
                            raise ValueError("Invalid RGBA frame")
                        digest.update(frame);count+=1
                        yield frame
                finally:
                    close=getattr(stream,"close",None)
                    if callable(close):close()
            path=Path(d)/f"profile-{i}.mp4"
            start=perf_counter()
            frames=checked()
            try:n=encode_mp4(frames,path,width,height,fps,cpu_profile=profile)
            finally:frames.close()
            elapsed=max(perf_counter()-start,1e-9)
            identity=(count,digest.hexdigest())
            if n!=count or count<1:raise RuntimeError("Unexpected encoded frame count")
            if expected is None:expected=identity
            elif identity!=expected:raise ValueError("Benchmark input changed between profiles")
            results.append(EncodingMeasurement(profile,n,path.stat().st_size,elapsed,identity[1]))
            path.unlink()
    return tuple(results)
