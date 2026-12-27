"""Inspect or compare actual locally encoded video frames using FFmpeg."""
import json
import subprocess
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
from math import log10
import numpy as np
from PIL import Image
from .temporal_quality import TemporalAccumulator
from .structural_quality import block_luma_ssim
from .frame_timing import inspect_frame_timing,inspect_vfr_timing,inspect_timestamp_alignment
from .av_alignment import inspect_av_alignment

def _metadata(path,max_pixels):
    path=Path(path).resolve(strict=True)
    if type(max_pixels) is not int or max_pixels<1:raise ValueError("Invalid pixel limit")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
      "-show_entries","stream=width,height,codec_name","-of","json",str(path)]))
    streams=meta.get("streams",[])
    if not streams:raise ValueError("No video stream")
    w,h=streams[0]["width"],streams[0]["height"]
    if w<1 or h<1 or w*h>max_pixels:raise ValueError("Decoded frame exceeds configured pixel limit")
    return path,w,h,streams[0]["codec_name"]

def _decode_rgb(path,w,h):
    expected=w*h*3
    args=["ffmpeg","-nostdin","-v","error","-noautorotate","-i",str(path),"-map","0:v:0",
          "-vsync","0","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            while True:
                data=proc.stdout.read(expected)
                if not data:break
                if len(data)!=expected:raise RuntimeError("Partial decoded frame")
                yield Image.frombytes("RGB",(w,h),data)
            if proc.wait()!=0:raise RuntimeError("Video decode failed")
        except BaseException:
            if proc.poll() is None:proc.kill()
            raise

def inspect_mp4(path,*,static_threshold=.003,cut_threshold=.32,max_pixels=3840*2160,expected_fps=None,tolerance_ms=1.,av_tolerance_ms=None,require_audio=True,vfr_gap_limits=None,reference_timestamps=None,relative_timestamps=True):
    if expected_fps is not None and vfr_gap_limits is not None:raise ValueError("Choose CFR or VFR timing policy")
    path,w,h,codec=_metadata(path,max_pixels)
    acc=TemporalAccumulator(static_threshold=static_threshold,cut_threshold=cut_threshold)
    with closing(_decode_rgb(path,w,h)) as frames:
        for frame in frames:acc.add(frame)
    result={"width":w,"height":h,"codec":codec,"quality":acc.report()}
    if expected_fps is not None:
        result["timing"]=inspect_frame_timing(path,expected_fps=expected_fps,tolerance_ms=tolerance_ms,
                                               expected_frames=result["quality"]["frames"])
    if vfr_gap_limits is not None:
        lo,hi=vfr_gap_limits
        result["timing"]=inspect_vfr_timing(path,min_gap_ms=lo,max_gap_ms=hi,expected_frames=result["quality"]["frames"])
    if reference_timestamps is not None:
        result["timestamp_alignment"]=inspect_timestamp_alignment(path,reference_timestamps,tolerance_ms=tolerance_ms,relative=relative_timestamps)
    if av_tolerance_ms is not None:
        result["av_alignment"]=inspect_av_alignment(path,tolerance_ms=av_tolerance_ms,require_audio=require_audio)
    return result

def compare_mp4(path,reference_frames,*,max_pixels=3840*2160,structural=False,block=8):
    """Compare decoded RGB to exact, ordered reference images. One frame at a time.

    MSE/MAE and aggregate PSNR measure pixel error, not perceived quality.
    Reference frame count and dimensions must match the decoded stream.
    """
    path,w,h,codec=_metadata(path,max_pixels)
    count=0;squared=absolute=similarity=0.
    worst_mae=-1.;worst_mae_frame=0;worst_ssim=1.;worst_ssim_frame=0
    missing=object()
    with closing(_decode_rgb(path,w,h)) as decoded:
        for ref,actual in zip_longest(reference_frames,decoded,fillvalue=missing):
            if ref is missing or actual is missing:raise ValueError("Reference/decoded frame count mismatch")
            if ref.size!=(w,h):raise ValueError("Reference size mismatch")
            error=np.asarray(ref.convert("RGB"),dtype=np.float32)-np.asarray(actual,dtype=np.float32)
            squared+=float(np.square(error).sum(dtype=np.float64))
            frame_abs=float(np.abs(error).sum(dtype=np.float64))
            absolute+=frame_abs
            frame_mae=frame_abs/(w*h*3)
            if frame_mae>worst_mae:
                worst_mae,worst_mae_frame=frame_mae,count
            if structural:
                score=block_luma_ssim(ref,actual,block)
                similarity+=score
                if score<worst_ssim:worst_ssim,worst_ssim_frame=score,count
            count+=1
    if count<1:raise ValueError("No frames")
    values=count*w*h*3;mse=squared/values
    result={"width":w,"height":h,"codec":codec,"frames":count,"mse":mse,"mae":absolute/values,
            "psnr_db":10*log10(255**2/mse) if mse else None,"exact":mse==0}
    result.update(worst_frame_mae=worst_mae,worst_mae_frame=worst_mae_frame)
    if structural:
        result.update(block_luma_ssim=similarity/count,worst_frame_block_ssim=worst_ssim,
                      worst_ssim_frame=worst_ssim_frame)
    return result
