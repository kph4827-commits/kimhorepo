"""Export a keyframed camera track to MP4; optional source-frame diagnostics."""
from dataclasses import dataclass
from .camera_track import CameraTrack
from .encode import encode_mp4
from .pipeline import render_frames
from .temporal_quality import temporal_report,temporal_gate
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

    Inspect uses a second render pass before encoding to avoid retaining all
    frames. It reports input render diagnostics, not decoded codec quality.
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
    if inspect:
        report=temporal_report(frame(i,t) for i,t in frame_times(duration,fps))
        gate=temporal_gate(report,**(gate_options or {}))
    frames=render_frames(lambda i,t:frame(i,t).tobytes(),duration,fps,width,height,memory_bytes,cpu_limit=1)
    n=encode_mp4(frames,destination,width,height,fps)
    return CameraMovieResult(n,report,gate)
