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

def vfr_timing_report(timestamps,*,min_gap_ms=1.,max_gap_ms=250.,expected_frames=None,max_frames=100000):
    """VFR-specific policy: monotonic PTS and interval bounds, no CFR drift.

    Thresholds are caller-calibrated for the intended content, not universal.
    A one-frame video has no measurable gaps.
    """
    if not all(isfinite(v) for v in (min_gap_ms,max_gap_ms)) or not 0<min_gap_ms<=max_gap_ms:
        raise ValueError("Invalid VFR gap bounds")
    if type(max_frames) is not int or max_frames<1:raise ValueError("Invalid frame limit")
    if expected_frames is not None and (type(expected_frames) is not int or not 1<=expected_frames<=max_frames):
        raise ValueError("Invalid expected frame count")
    first=previous=None;count=reverse=short=long=0;smallest=largest=None
    for pts in timestamps:
        if count>=max_frames:raise ValueError("Frame timing limit exceeded")
        if not isfinite(pts):raise ValueError("Missing or invalid frame timestamp")
        if first is None:first=pts
        else:
            gap=(pts-previous)*1000
            if gap<=0:reverse+=1
            else:
                smallest=gap if smallest is None else min(smallest,gap)
                largest=gap if largest is None else max(largest,gap)
                if gap<min_gap_ms-1e-6:short+=1
                if gap>max_gap_ms+1e-6:long+=1
        previous=pts;count+=1
    if not count:raise ValueError("No frame timestamps")
    reasons=[]
    if reverse:reasons.append("nonincreasing_pts")
    if short:reasons.append("short_frame_gap")
    if long:reasons.append("long_frame_gap")
    if expected_frames is not None and count!=expected_frames:reasons.append("frame_count_mismatch")
    return {"mode":"vfr","frames":count,"first_pts_seconds":first,"last_pts_seconds":previous,
            "min_gap_ms":smallest,"max_gap_ms":largest,"nonincreasing":reverse,
            "short_gaps":short,"long_gaps":long,"passed":not reasons,"reasons":tuple(reasons)}

def inspect_vfr_timing(path,**settings):
    path=Path(path).resolve(strict=True)
    with closing(_video_pts(path)) as stamps:return vfr_timing_report(stamps,**settings)
