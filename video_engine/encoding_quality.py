"""Bounded RGB reconstruction error for benchmark videos generated locally."""
from dataclasses import dataclass
from hashlib import sha256
from math import log10
import subprocess
import numpy as np

@dataclass(frozen=True)
class RGBEncodingQuality:
    frames: int
    mean_absolute_error: float
    mse: float
    psnr_db: float | None
    worst_frame_mae: float

def benchmark_rgb_quality(path,frame_factory,*,width,height,expected_frames,input_sha256):
    """Read original RGBA and decoded RGB one frame at a time.

    Requires identical replay digest and frame count. PSNR=None denotes exact
    RGB reconstruction. Chroma subsampling/color conversion contribute to
    error; these pixel metrics are not a perceptual quality score.
    """
    expected=width*height*3
    stream=frame_factory();digest=sha256()
    n=0;absolute=squared=worst=0.
    args=["ffmpeg","-nostdin","-v","error","-noautorotate","-i",str(path),"-map","0:v:0",
          "-vsync","0","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    try:
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
            try:
                for raw in stream:
                    if n>=expected_frames:raise ValueError("Quality replay has extra frames")
                    if not isinstance(raw,bytes) or len(raw)!=width*height*4:raise ValueError("Invalid RGBA replay")
                    decoded=proc.stdout.read(expected)
                    if len(decoded)!=expected:raise ValueError("Decoded video has too few frames")
                    digest.update(raw);n+=1
                    ref=np.frombuffer(raw,dtype=np.uint8).reshape(-1,4)[:,:3].astype(np.float32)
                    actual=np.frombuffer(decoded,dtype=np.uint8).reshape(-1,3)
                    error=ref-actual
                    a=float(np.abs(error).sum(dtype=np.float64));absolute+=a
                    squared+=float(np.square(error).sum(dtype=np.float64))
                    worst=max(worst,a/expected)
                if proc.stdout.read(1):raise ValueError("Decoded video has extra frames")
                if proc.wait()!=0:raise RuntimeError("Video decode failed")
            except BaseException:
                if proc.poll() is None:proc.kill()
                raise
    finally:
        close=getattr(stream,"close",None)
        if callable(close):close()
    if n!=expected_frames or not n or digest.hexdigest()!=input_sha256:
        raise ValueError("Quality replay input changed")
    count=n*expected;mse=squared/count
    return RGBEncodingQuality(n,absolute/count,mse,10*log10(255**2/mse) if mse else None,worst)
