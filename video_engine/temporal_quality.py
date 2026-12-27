"""Streaming frame-to-frame diagnostics with configurable cut candidates."""
from math import isfinite
import numpy as np


class TemporalAccumulator:
    """Incremental diagnostic; stores only the previous frame and counters."""
    def __init__(self,*,static_threshold=.003,cut_threshold=.32):
        if not all(isfinite(v) for v in (static_threshold,cut_threshold)) or not (
            0 <= static_threshold < cut_threshold <= 1
        ):
            raise ValueError("Invalid thresholds")
        self.static_threshold=static_threshold
        self.cut_threshold=cut_threshold
        self.previous=None
        self.count=self.static=self.cuts=self.run=self.longest=0
        self.motion_total=0.

    def add(self,frame):
        current=np.asarray(frame.convert("RGB"),dtype=np.int16)
        if current.size==0:
            raise ValueError("Empty frame")
        if self.previous is not None:
            if current.shape!=self.previous.shape:
                raise ValueError("Inconsistent frame size")
            change=float(np.abs(current-self.previous).mean()/255)
            if change>=self.cut_threshold:
                self.cuts+=1;self.run=0
            else:
                self.motion_total+=change
                if change<=self.static_threshold:
                    self.static+=1;self.run+=1
                    self.longest=max(self.longest,self.run)
                else:self.run=0
        self.previous=current
        self.count+=1

    def report(self):
        if self.count<2:raise ValueError("At least two frames required")
        pairs=self.count-1;noncuts=pairs-self.cuts
        return {"frames":self.count,"candidate_cuts":self.cuts,
                "static_pairs":self.static,"static_fraction":self.static/noncuts if noncuts else None,
                "longest_static_pairs":self.longest,
                "mean_noncut_change":self.motion_total/noncuts if noncuts else None}


def temporal_report(frames, *, static_threshold=.003, cut_threshold=.32):
    """Normalized RGB difference diagnostics, not perceptual quality."""
    acc=TemporalAccumulator(static_threshold=static_threshold,cut_threshold=cut_threshold)
    for frame in frames:acc.add(frame)
    return acc.report()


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
