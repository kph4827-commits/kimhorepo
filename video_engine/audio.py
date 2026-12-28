"""Mux local audio with video without re-encoding video."""
import subprocess
from pathlib import Path
import tempfile
import os
from math import isfinite

def mux_audio(video,audio,destination,*,duration_seconds=None):
    """Mux with legacy shortest policy or an explicit known video duration.

    Explicit duration avoids low-rate AAC tail loss when shortest terminates
    too early. Caller must supply the actual encoded video duration.
    """
    if duration_seconds is not None and (not isfinite(duration_seconds) or duration_seconds<=0):raise ValueError("Invalid mux duration")
    duration_args=["-shortest"] if duration_seconds is None else ["-t",format(duration_seconds,".12g")]
    destination=Path(destination)
    fd,tmp=tempfile.mkstemp(suffix=".mp4",dir=destination.parent)
    os.close(fd)
    try:
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-af","apad",*duration_args,"-movflags","+faststart",tmp],check=True,timeout=600)
        os.replace(tmp,destination)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
