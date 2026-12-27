"""Mux local audio with video without re-encoding video."""
import subprocess
from pathlib import Path
import tempfile
import os

def mux_audio(video,audio,destination):
    destination=Path(destination)
    fd,tmp=tempfile.mkstemp(suffix=".mp4",dir=destination.parent)
    os.close(fd)
    try:
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-af","apad","-shortest","-movflags","+faststart",tmp],check=True,timeout=600)
        os.replace(tmp,destination)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
