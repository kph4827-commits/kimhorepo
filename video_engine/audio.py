"""Mux local audio with video without re-encoding video."""
import subprocess
from pathlib import Path
import tempfile
import os

def mux_audio(video,audio,destination,duration=None):
    destination=Path(destination)
    fd,tmp=tempfile.mkstemp(suffix=".mp4",dir=destination.parent)
    os.close(fd)
    try:
        ffmpeg=os.environ.get("KIMHO_FFMPEG_EXE") or "ffmpeg"
        args=[ffmpeg,"-nostdin","-v","error","-y","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-af","apad","-shortest"]
        if duration is not None:args.extend(["-t",str(duration)])
        args.extend(["-movflags","+faststart",tmp])
        if os.environ.get("KIMHO_SELF_TEST_LOG"):print("Muxing MP4 audio",flush=True)
        result=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=120 if os.environ.get("KIMHO_FFMPEG_EXE") else 600,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode:raise RuntimeError(result.stderr.decode("utf-8",errors="replace")[-8192:])
        os.replace(tmp,destination)
        if os.environ.get("KIMHO_SELF_TEST_LOG"):print("MP4 audio mux complete",flush=True)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
