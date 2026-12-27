"""Streaming frame-to-frame diagnostics with configurable cut candidates."""
from math import isfinite
import numpy as np


def temporal_report(frames, *, static_threshold=.003, cut_threshold=.32):
    """Thresholds are normalized mean RGB differences, not perceptual scores.

    Retains one previous image plus the current image, and constant-size counters.
    A large difference indicates a candidate cut, not a verified shot boundary.
    """
    if not all(isfinite(v) for v in (static_threshold,cut_threshold)) or not (
        0 <= static_threshold < cut_threshold <= 1
    ):
        raise ValueError("Invalid thresholds")
    previous=None
    count=static=cuts=run=longest=0
    motion_total=0.
    for frame in frames:
        current=np.asarray(frame.convert("RGB"),dtype=np.int16)
        if current.size == 0:
            raise ValueError("Empty frame")
        if previous is not None:
            if current.shape!=previous.shape:
                raise ValueError("Inconsistent frame size")
            change=float(np.abs(current-previous).mean()/255)
            if change >= cut_threshold:
                cuts+=1
                run=0
            else:
                motion_total+=change
                if change<=static_threshold:
                    static+=1
                    run+=1
                    longest=max(longest,run)
                else:
                    run=0
        previous=current
        count+=1
    if count<2:
        raise ValueError("At least two frames required")
    pairs=count-1
    noncuts=pairs-cuts
    return {"frames":count,"candidate_cuts":cuts,
            "static_pairs":static,"static_fraction":static/noncuts if noncuts else None,
            "longest_static_pairs":longest,
            "mean_noncut_change":motion_total/noncuts if noncuts else None}


def temporal_gate(report, *, max_static_fraction=.85, max_static_pairs=12,
                  max_cut_fraction=.5):
    """Evaluate user-calibrated thresholds; returns reasons rather than a score."""
    if not isinstance(max_static_pairs,int) or isinstance(max_static_pairs,bool) or max_static_pairs<0:
        raise ValueError("Invalid static pair limit")
    if not all(isfinite(v) and 0<=v<=1 for v in (max_static_fraction,max_cut_fraction)):
        raise ValueError("Invalid fraction limits")
    pairs=report["frames"]-1
    if pairs<1:
        raise ValueError("At least two frames required")
    reasons=[]
    if report["candidate_cuts"]/pairs>max_cut_fraction:
        reasons.append("cut_candidates")
    if report["longest_static_pairs"]>max_static_pairs:
        reasons.append("long_static_run")
    value=report["static_fraction"]
    if value is not None and value>max_static_fraction:
        reasons.append("high_static_fraction")
    return {"passed":not reasons,"reasons":tuple(reasons)}
