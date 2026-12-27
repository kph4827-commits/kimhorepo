"""Inspect actual locally encoded video frames with FFmpeg, without retaining video."""
import json
import subprocess
from contextlib import closing
from pathlib import Path
from PIL import Image
from .temporal_quality import TemporalAccumulator

def inspect_mp4(path,*,static_threshold=.003,cut_threshold=.32,max_pixels=3840*2160):
    """Decode first video stream and compute the same diagnostics post-codec."""
    path=Path(path).resolve(strict=True)
    if type(max_pixels) is not int or max_pixels<1:raise ValueError("Invalid pixel limit")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
      "-show_entries","stream=width,height,codec_name","-of","json",str(path)]))
    streams=meta.get("streams",[])
    if not streams:raise ValueError("No video stream")
    w,h=streams[0]["width"],streams[0]["height"]
    if w<1 or h<1 or w*h>max_pixels:raise ValueError("Decoded frame exceeds configured pixel limit")
    expected=w*h*3
    acc=TemporalAccumulator(static_threshold=static_threshold,cut_threshold=cut_threshold)
    args=["ffmpeg","-nostdin","-v","error","-noautorotate","-i",str(path),"-map","0:v:0",
          "-vsync","0","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            while True:
                data=proc.stdout.read(expected)
                if not data:break
                if len(data)!=expected:raise RuntimeError("Partial decoded frame")
                acc.add(Image.frombytes("RGB",(w,h),data))
            if proc.wait()!=0:raise RuntimeError("Video decode failed")
        except BaseException:
            if proc.poll() is None:proc.kill()
            raise
    return {"width":w,"height":h,"codec":streams[0]["codec_name"],"quality":acc.report()}
