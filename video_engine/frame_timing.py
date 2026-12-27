"""Streaming decoded presentation timestamp cadence diagnostics."""
from math import isfinite
from pathlib import Path
import subprocess
from contextlib import closing

def timing_report(timestamps,*,expected_fps,tolerance_ms=1.,expected_frames=None,max_frames=100000):
    """Check CFR timing relative to the first PTS (not audio synchronization).

    Report gap and cumulative drift errors. A nonzero initial timestamp is
    reported but not treated as a defect; VFR is intentionally flagged if
    the caller requested a CFR target.
    """
    if not isfinite(expected_fps) or expected_fps<=0 or not isfinite(tolerance_ms) or tolerance_ms<0:
        raise ValueError("Invalid timing thresholds")
    if type(max_frames) is not int or max_frames<1:raise ValueError("Invalid frame limit")
    if expected_frames is not None and (type(expected_frames) is not int or not 1<=expected_frames<=max_frames):
        raise ValueError("Invalid expected frame count")
    period=1/expected_fps
    count=0;first=previous=None;nonincreasing=bad_gaps=bad_drift=0;max_gap_error=max_drift=0.
    for pts in timestamps:
        if count>=max_frames:raise ValueError("Frame timing limit exceeded")
        if not isfinite(pts):raise ValueError("Missing or invalid frame timestamp")
        if first is None:first=pts
        else:
            delta=pts-previous
            if delta<=0:nonincreasing+=1
            gap_error=abs(delta-period)*1000
            max_gap_error=max(max_gap_error,gap_error)
            if gap_error>tolerance_ms:bad_gaps+=1
        drift=abs(pts-first-count*period)*1000
        max_drift=max(max_drift,drift)
        if drift>tolerance_ms:bad_drift+=1
        previous=pts;count+=1
    if not count:raise ValueError("No frame timestamps")
    reasons=[]
    if nonincreasing:reasons.append("nonincreasing_pts")
    if bad_gaps:reasons.append("irregular_frame_gap")
    if bad_drift:reasons.append("cumulative_drift")
    if expected_frames is not None and count!=expected_frames:reasons.append("frame_count_mismatch")
    return {"frames":count,"first_pts_seconds":first,"last_pts_seconds":previous,
            "nonincreasing":nonincreasing,"bad_gaps":bad_gaps,"bad_drift_frames":bad_drift,
            "max_gap_error_ms":max_gap_error,"max_drift_ms":max_drift,
            "passed":not reasons,"reasons":tuple(reasons)}

def _video_pts(path):
    args=["ffprobe","-v","error","-select_streams","v:0","-show_frames",
          "-show_entries","frame=best_effort_timestamp_time","-of","csv=p=0",str(path)]
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True) as proc:
        try:
            for line in proc.stdout:
                if not line.strip():continue
                field=line.split(",",1)[0].strip()
                try:yield float(field)
                except ValueError as exc:raise ValueError("Missing video PTS") from exc
            if proc.wait()!=0:raise RuntimeError("ffprobe failed")
        except BaseException:
            if proc.poll() is None:proc.kill()
            raise

def inspect_frame_timing(path,**settings):
    path=Path(path).resolve(strict=True)
    with closing(_video_pts(path)) as stamps:
        return timing_report(stamps,**settings)
