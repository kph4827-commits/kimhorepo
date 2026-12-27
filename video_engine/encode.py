"""Stream RGBA frames to an installed FFmpeg executable."""
import math
import os
import subprocess
import tempfile
from pathlib import Path
from .encoder_backend import choose_encoder

def encode_mp4(frames, destination, width, height, fps=30, *, backend=None):
    if any(type(v) is not int or v <= 0 or v % 2 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid fps")
    encoder=choose_encoder(backend) if backend is not None else "libx264"
    destination = Path(destination)
    fd, tmp = tempfile.mkstemp(suffix=".mp4", dir=destination.parent)
    os.close(fd)
    try:
        args = ["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo",
                "-pixel_format","rgba","-video_size",f"{width}x{height}",
                "-framerate",str(fps),"-i","pipe:0","-an","-c:v",encoder,
                "-pix_fmt","yuv420p","-movflags","+faststart",tmp]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as process:
            try:
                count = 0
                for frame in frames:
                    if not isinstance(frame,bytes) or len(frame) != width*height*4:
                        raise ValueError("Invalid RGBA frame")
                    process.stdin.write(frame)
                    count += 1
                process.stdin.close()
                if process.wait() != 0 or not count:
                    raise RuntimeError("Encoding failed or empty video")
            except BaseException:
                if process.poll() is None:
                    process.kill()
                raise
        os.replace(tmp,destination)
        return count
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
