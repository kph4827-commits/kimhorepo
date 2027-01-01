"""Container-level stream boundary diagnostics, not speech/visual synchronization."""
import json
import subprocess
from math import isfinite
from pathlib import Path

def _boundary(stream):
    try:
        start=float(stream["start_time"])
        duration=float(stream["duration"])
    except (KeyError,TypeError,ValueError):
        return None
    if not isfinite(start) or not isfinite(duration) or duration<=0:return None
    return start,start+duration,duration

def av_alignment_report(streams,*,tolerance_ms=80.,require_audio=True):
    """Compare first video/audio stream start, end and duration.

    Missing timestamps are reported as unmeasurable, never guessed. Positive
    offset means audio is later or longer than video. This does not validate
    content-level synchronization, encoder priming or individual dialogue cues.
    """
    if not isfinite(tolerance_ms) or tolerance_ms<0:raise ValueError("Invalid tolerance")
    if type(require_audio) is not bool:raise ValueError("Invalid audio requirement")
    streams=tuple(streams)
    video=next((s for s in streams if s.get("codec_type")=="video"),None)
    audio=next((s for s in streams if s.get("codec_type")=="audio"),None)
    if video is None:raise ValueError("No video stream")
    vb=_boundary(video)
    ab=_boundary(audio) if audio is not None else None
    reasons=[]
    if vb is None:reasons.append("video_boundary_unknown")
    if audio is None and require_audio:reasons.append("audio_missing")
    elif audio is not None and ab is None:reasons.append("audio_boundary_unknown")
    start=end=duration=None
    if vb is not None and ab is not None:
        start,end,duration=((a-v)*1000 for v,a in zip(vb,ab))
        if abs(start)>tolerance_ms:reasons.append("start_offset")
        if abs(end)>tolerance_ms:reasons.append("end_offset")
        if abs(duration)>tolerance_ms:reasons.append("duration_difference")
    return {"audio_present":audio is not None,"measurable":vb is not None and ab is not None,
            "video_duration_seconds":None if vb is None else vb[2],
            "audio_duration_seconds":None if ab is None else ab[2],
            "start_offset_ms":start,"end_offset_ms":end,"duration_difference_ms":duration,
            "passed":not reasons,"reasons":tuple(reasons)}

def inspect_av_alignment(path,**settings):
    path=Path(path).resolve(strict=True)
    args=["ffprobe","-v","error","-show_entries","stream=codec_type,start_time,duration",
          "-of","json",str(path)]
    meta=json.loads(subprocess.check_output(args,timeout=30))
    return av_alignment_report(meta.get("streams",()),**settings)
