"""Encode RGBA frames with FFmpeg; frozen Windows apps use bounded disk input."""
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

def _trace(message):
    if os.environ.get("KIMHO_SELF_TEST_LOG"):
        print(message,flush=True)

def encode_mp4(frames, destination, width, height, fps=30):
    if any(type(v) is not int or v <= 0 or v % 2 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid fps")
    destination = Path(destination)
    fd, tmp = tempfile.mkstemp(suffix=".mp4", dir=destination.parent)
    os.close(fd)
    raw = None
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    ffmpeg=os.environ.get("KIMHO_FFMPEG_EXE") or "ffmpeg"
    use_file=(sys.platform=="win32" and getattr(sys,"frozen",False)) or os.environ.get("KIMHO_FFMPEG_FILE_INPUT")=="1"
    frame_size=width*height*4
    count=0
    def checked_frames():
        for frame in frames:
            if not isinstance(frame,bytes) or len(frame)!=frame_size:
                raise ValueError("Invalid RGBA frame")
            yield frame
    try:
        args=[ffmpeg,"-nostdin","-loglevel","error","-y","-f","rawvideo",
              "-pixel_format","rgba","-video_size",f"{width}x{height}",
              "-framerate",str(fps)]
        tail=["-an","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",tmp]
        if use_file:
            # The Windows GUI process must not block feeding an inherited pipe.
            # Keep the spool bounded to prevent exhausting disk on large jobs.
            with tempfile.NamedTemporaryFile(suffix=".rgba",dir=destination.parent,delete=False) as spool:
                raw=spool.name
                _trace("Writing raw RGBA frames to disk")
                for frame in checked_frames():
                    if (count+1)*frame_size>1024**3:
                        raise ValueError("Windows raw video spool exceeds 1 GiB")
                    spool.write(frame)
                    count+=1
            if not count:raise RuntimeError("Empty video")
            _trace(f"Encoding {count} RGBA frames with explicit FFmpeg")
            result=subprocess.run(args+["-i",raw]+tail,stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=120,creationflags=flags)
            if result.returncode:
                raise RuntimeError(result.stderr.decode("utf-8",errors="replace")[-8192:])
        else:
            with tempfile.TemporaryFile() as errors, subprocess.Popen(
                args+["-i","pipe:0"]+tail,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
                stderr=errors,creationflags=flags
            ) as process:
                try:
                    for frame in checked_frames():
                        process.stdin.write(frame)
                        count+=1
                    process.stdin.close()
                    if process.wait()!=0 or not count:
                        errors.seek(0)
                        detail=errors.read(8192).decode("utf-8",errors="replace").strip()
                        raise RuntimeError(f"Encoding failed or empty video: {detail}")
                except BaseException:
                    if process.poll() is None:process.kill()
                    raise
        _trace("MP4 video encoding complete")
        os.replace(tmp,destination)
        return count
    finally:
        if raw and os.path.exists(raw):os.unlink(raw)
        if os.path.exists(tmp):os.unlink(tmp)
