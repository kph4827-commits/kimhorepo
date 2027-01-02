"""Repeatable local CPU encoder comparison on an identical frame stream."""
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite,log10
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from .encode import CPUEncodingProfile,encode_mp4
from .encoding_quality import RGBEncodingQuality,benchmark_rgb_quality

@dataclass(frozen=True)
class EncodingMeasurement:
    profile: CPUEncodingProfile
    frames: int
    output_bytes: int
    elapsed_seconds: float
    input_sha256: str
    rgb_quality: RGBEncodingQuality | None = None

    @property
    def frames_per_second(self):
        return self.frames/self.elapsed_seconds

def benchmark_encoding(frame_factory,profiles,*,width,height,fps,max_frames=300,measure_quality=False):
    """Measure wall time, size, and optional decoded RGB error. Temporary MP4s are removed.

    Each profile gets a newly generated, identical frame stream. A SHA-256
    comparison rejects a nondeterministic factory. Wall time includes generation.
    The frame limit bounds the work per profile and closure releases generators.
    """
    profiles=tuple(profiles)
    if type(measure_quality) is not bool:raise ValueError("Invalid quality option")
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
            quality=benchmark_rgb_quality(path,frame_factory,width=width,height=height,
                    expected_frames=n,input_sha256=identity[1]) if measure_quality else None
            results.append(EncodingMeasurement(profile,n,path.stat().st_size,elapsed,identity[1],quality))
            path.unlink()
    return tuple(results)

@dataclass(frozen=True)
class RepeatedRGBQuality:
    median_mae: float
    median_mse: float
    median_mse_psnr_db: float | None
    worst_frame_mae: float

@dataclass(frozen=True)
class RepeatedEncodingMeasurement:
    profile: CPUEncodingProfile
    frames: int
    repetitions: int
    median_seconds: float
    minimum_seconds: float
    maximum_seconds: float
    median_output_bytes: float
    input_sha256: str
    rgb_quality: RepeatedRGBQuality | None = None
    median_absolute_deviation_seconds: float | None = None

    @property
    def median_frames_per_second(self):
        return self.frames/self.median_seconds

def benchmark_repeated(frame_factory,profiles,*,width,height,fps,repetitions=3,max_frames=300,measure_quality=False):
    """Rotate profile order; verify inputs across all runs and report medians.

    Includes frame generation and process startup; not an isolated encoder
    throughput test. Avoid conclusions from one host or a single scene.
    """
    from statistics import median
    profiles=tuple(profiles)
    if type(measure_quality) is not bool:raise ValueError("Invalid quality option")
    if type(repetitions) is not int or not 2<=repetitions<=9:
        raise ValueError("Expected 2–9 repetitions")
    if not profiles or len(profiles)>12 or any(not isinstance(p,CPUEncodingProfile) for p in profiles):
        raise ValueError("Provide 1–12 CPU profiles")
    if len(set(profiles))!=len(profiles):raise ValueError("Duplicate profile")
    groups={p:[] for p in profiles}
    identity=None
    for i in range(repetitions):
        k=i%len(profiles)
        rotated=profiles[k:]+profiles[:k]
        options={"measure_quality":True} if measure_quality else {}
        runs=benchmark_encoding(frame_factory,rotated,width=width,height=height,fps=fps,max_frames=max_frames,**options)
        for result in runs:
            current=(result.frames,result.input_sha256)
            if identity is None:identity=current
            elif current!=identity:raise ValueError("Benchmark input changed between repetitions")
            groups[result.profile].append(result)
    reports=[]
    for profile,runs in groups.items():
        durations=[r.elapsed_seconds for r in runs]
        quality=None
        if measure_quality:
            scores=[r.rgb_quality for r in runs]
            if any(q is None for q in scores):raise RuntimeError("Missing quality measurement")
            mse=median(q.mse for q in scores)
            quality=RepeatedRGBQuality(median(q.mean_absolute_error for q in scores),mse,
                10*log10(255**2/mse) if mse else None,max(q.worst_frame_mae for q in scores))
        reports.append(RepeatedEncodingMeasurement(profile,identity[0],len(runs),median(durations),
            min(durations),max(durations),median(r.output_bytes for r in runs),identity[1],quality,median(abs(v-median(durations)) for v in durations)))
    return tuple(reports)
