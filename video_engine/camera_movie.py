"""Export a keyframed camera track to MP4; optional source-frame diagnostics."""
from dataclasses import dataclass
from .camera_track import CameraTrack
from .encode import encode_mp4
from .pipeline import render_frames
from .temporal_quality import TemporalAccumulator,temporal_gate
from math import ceil,isfinite
from .timing import frame_times
from PIL import Image

@dataclass(frozen=True)
class CameraMovieResult:
    frames: int
    quality: dict | None
    gate: dict | None

def export_camera_movie(source,track,destination,*,width,height,fps,duration,
                        memory_bytes=128*1024**2,inspect=False,gate_options=None):
    """source may be a Pillow image or a pure (index,time)->image callable.

    Inspect accumulates diagnostics during the same render/encode pass.
    It reports source-frame diagnostics, not decoded codec quality.
    """
    if not isinstance(track,CameraTrack):
        raise TypeError("Expected CameraTrack")
    if any(type(v) is not int or v<=0 or v%2 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not callable(source) and not isinstance(source,Image.Image):
        raise TypeError("Expected image or source renderer")
    def frame(i,t):
        im=source(i,t) if callable(source) else source
        return track.render(im,width,height,t).convert("RGBA")
    report=gate=None
    if not all(isfinite(v) and v>0 for v in (fps,duration)):
        raise ValueError("Invalid timing")
    acc=TemporalAccumulator() if inspect else None
    if acc is not None:
        if ceil(fps*duration)<2:raise ValueError("Inspection requires two frames")
        # Validate gate options before publishing an output.
        temporal_gate({"frames":2,"candidate_cuts":0,"static_fraction":0.,
                       "longest_static_pairs":0},**(gate_options or {}))
    def render(i,t):
        im=frame(i,t)
        if acc is not None:acc.add(im)
        return im.tobytes()
    frames=render_frames(render,duration,fps,width,height,memory_bytes,cpu_limit=1)
    n=encode_mp4(frames,destination,width,height,fps)
    if acc is not None:
        report=acc.report()
        gate=temporal_gate(report,**(gate_options or {}))
    return CameraMovieResult(n,report,gate)
