"""Runtime H.264 encoder probes; listed hardware names alone prove nothing."""
from dataclasses import dataclass
from functools import lru_cache
import subprocess

_ENCODERS=("h264_nvenc","h264_qsv","libx264")

@dataclass(frozen=True)
class EncoderProbe:
    name: str
    available: bool
    reason: str

@lru_cache(maxsize=12)
def probe_encoder(name,timeout=8):
    if name not in _ENCODERS:raise ValueError("Unsupported encoder")
    if timeout<=0:raise ValueError("Invalid probe timeout")
    args=["ffmpeg","-nostdin","-v","error","-f","rawvideo","-pixel_format","rgba",
          "-video_size","64x64","-framerate","1","-i","pipe:0","-frames:v","1",
          "-an","-c:v",name,"-pix_fmt","yuv420p","-f","null","-"]
    try:
        p=subprocess.run(args,input=bytes([40,80,100,255])*4096,
                         stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired) as exc:
        return EncoderProbe(name,False,type(exc).__name__)
    msg=p.stderr.decode("utf-8",errors="replace").strip()
    return EncoderProbe(name,p.returncode==0,"ok" if p.returncode==0 else (msg[-600:] or "probe failed"))

def choose_encoder(backend="auto"):
    """Auto tries hardware probes in order, then CPU before consuming frames.

    A successful tiny probe does not guarantee that a real job's dimensions,
    hardware resources or driver remain supported. No retry of one-shot inputs.
    """
    names=_ENCODERS if backend=="auto" else (backend,)
    for name in names:
        report=probe_encoder(name)
        if report.available:return name
    raise RuntimeError(f"No working requested H.264 encoder: {backend}")
