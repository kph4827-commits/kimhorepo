"""Multi-scene encoding benchmark reports built on verified repeated runs."""
from dataclasses import dataclass
from math import log10
from .encoding_benchmark import benchmark_repeated

@dataclass(frozen=True)
class BenchmarkScene:
    name: str
    frame_factory: object
    width: int
    height: int
    fps: float

@dataclass(frozen=True)
class SceneBenchmark:
    name: str
    measurements: tuple
    width: int | None = None
    height: int | None = None
    fps: float | None = None

@dataclass(frozen=True)
class ProfileSummary:
    profile: object
    scenes: int
    frames: int
    summed_median_seconds: float
    summed_median_bytes: float
    pixel_weighted_median_mse: float
    aggregate_psnr_db: float | None

def benchmark_scene_suite(scenes,profiles,*,repetitions=3,max_frames=300):
    """Compare profiles across a bounded collection of caller-provided scenes.

    Sum medians, not simultaneous throughput. Pixel-weighted MSE combines
    per-scene median MSE values; it is not perceptual quality.
    """
    scenes=tuple(scenes);profiles=tuple(profiles)
    if not 1<=len(scenes)<=12 or any(not isinstance(s,BenchmarkScene) or not isinstance(s.name,str) or not s.name.strip() for s in scenes):
        raise ValueError("Provide 1–12 named benchmark scenes")
    if len({s.name for s in scenes})!=len(scenes):raise ValueError("Duplicate scene name")
    rows=[]
    for scene in scenes:
        measurements=benchmark_repeated(scene.frame_factory,profiles,width=scene.width,height=scene.height,
             fps=scene.fps,repetitions=repetitions,max_frames=max_frames,measure_quality=True)
        rows.append(SceneBenchmark(scene.name,measurements,scene.width,scene.height,scene.fps))
    summary=[]
    for i,p in enumerate(profiles):
        n=0;seconds=size=square=0.;pixels=0
        for scene,row in zip(scenes,rows):
            r=row.measurements[i]
            if r.profile!=p or r.rgb_quality is None:raise RuntimeError("Incomplete profile result")
            weight=r.frames*scene.width*scene.height
            n+=r.frames;seconds+=r.median_seconds;size+=r.median_output_bytes
            square+=r.rgb_quality.median_mse*weight;pixels+=weight
        mse=square/pixels
        summary.append(ProfileSummary(p,len(rows),n,seconds,size,mse,10*log10(255**2/mse) if mse else None))
    return tuple(rows),tuple(summary)
