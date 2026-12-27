"""Stream RGBA frames to an installed FFmpeg executable."""
import math
import os
import subprocess
import tempfile
from pathlib import Path
from .encoder_backend import choose_encoder

class EncoderFailure(RuntimeError):
    """Encoder process failed after setup; source errors remain distinct."""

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
                    try:process.stdin.write(frame)
                    except BrokenPipeError as exc:raise EncoderFailure("Encoder pipe closed") from exc
                    count += 1
                try:process.stdin.close()
                except BrokenPipeError as exc:raise EncoderFailure("Encoder pipe closed") from exc
                if process.wait()!=0:raise EncoderFailure("Encoding process failed")
                if not count:raise ValueError("Empty video")
            except BaseException:
                if process.poll() is None:
                    process.kill()
                raise
        os.replace(tmp,destination)
        return count
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def encode_replayable(frame_factory,destination,width,height,fps=30,*,backend="auto"):
    """Retry a runtime hardware encoder failure once on CPU with fresh frames.

    Caller must supply a deterministic factory producing an independent stream.
    Invalid inputs and renderer exceptions are not retried. The output remains
    atomic per attempt. Explicit backend selections do not silently fall back.
    """
    if not callable(frame_factory):raise TypeError("Expected fresh frame factory")
    chosen=choose_encoder(backend)
    def attempt(name):
        frames=frame_factory()
        try:return encode_mp4(frames,destination,width,height,fps,backend=name)
        finally:
            close=getattr(frames,"close",None)
            if callable(close):close()
    try:
        return attempt(chosen)
    except EncoderFailure:
        if backend!="auto" or chosen=="libx264":raise
        return attempt("libx264")
