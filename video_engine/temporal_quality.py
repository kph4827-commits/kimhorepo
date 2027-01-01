"""Streaming frame-to-frame diagnostics with configurable cut candidates."""
from math import isfinite
import numpy as np


def rgb_difference(current,previous,*,out=None):
    """Exact uint8 RGB subtraction in signed storage, absolute in-place."""
    if out is not None and (out.dtype!=np.int16 or out.shape!=current.shape):raise ValueError("Invalid difference buffer")
    difference=np.subtract(current,previous,dtype=np.int16,out=out)
    np.abs(difference,out=difference)
    return difference

class TemporalAccumulator:
    """Incremental diagnostic; stores only the previous frame and counters."""
    def __init__(self,*,static_threshold=.003,cut_threshold=.32,reuse_difference_buffer=False,static_span_limit=None):
        if not all(isfinite(v) for v in (static_threshold,cut_threshold)) or not (
            0 <= static_threshold < cut_threshold <= 1
        ):
            raise ValueError("Invalid thresholds")
        self.static_threshold=static_threshold
        self.cut_threshold=cut_threshold
        if type(reuse_difference_buffer) is not bool:raise ValueError("Invalid difference reuse setting")
        self._reuse_difference=reuse_difference_buffer;self._difference=None
        self.previous=None;self.last_change=None
        self.count=self.static=self.cuts=self.run=self.longest=0
        self.motion_total=0.
        self._longest_span=None
        if static_span_limit is not None and (type(static_span_limit) is not int or not 1<=static_span_limit<=256):raise ValueError("Invalid static span limit")
        self._span_limit=static_span_limit;self._finished_spans=[];self._finished_span_count=0

    def _finish_static_run(self):
        if self._span_limit is not None and self.run:
            self._finished_span_count+=1
            if len(self._finished_spans)<self._span_limit:
                self._finished_spans.append((self.count-1-self.run,self.count-1))
        self.run=0

    def add(self,frame):
        current=np.asarray(frame if frame.mode=="RGB" else frame.convert("RGB"),dtype=np.uint8)
        if current.size==0:
            raise ValueError("Empty frame")
        difference=None
        if self.previous is not None:
            if current.shape!=self.previous.shape:
                raise ValueError("Inconsistent frame size")
            if self._reuse_difference and self._difference is None:self._difference=np.empty(current.shape,dtype=np.int16)
            # Opt-in callers consume the returned buffer before the next add.
            difference=rgb_difference(current,self.previous,out=self._difference)
            change=float(difference.mean()/255);self.last_change=change
            if change>=self.cut_threshold:
                self.cuts+=1;self._finish_static_run()
            else:
                self.motion_total+=change
                if change<=self.static_threshold:
                    self.static+=1;self.run+=1
                    if self.run>self.longest:
                        self.longest=self.run
                        self._longest_span=(self.count-self.run,self.count)
                else:self._finish_static_run()
        self.previous=current
        self.count+=1
        return difference

    def report(self,*,include_static_span=False):
        if type(include_static_span) is not bool:raise ValueError("Invalid static span setting")
        if self.count<2:raise ValueError("At least two frames required")
        pairs=self.count-1;noncuts=pairs-self.cuts
        result={"frames":self.count,"candidate_cuts":self.cuts,
                "static_pairs":self.static,"static_fraction":self.static/noncuts if noncuts else None,
                "longest_static_pairs":self.longest,
                "mean_noncut_change":self.motion_total/noncuts if noncuts else None}
        if include_static_span:result["longest_static_span"]=self._longest_span
        if self._span_limit is not None:
            spans=list(self._finished_spans);count=self._finished_span_count
            if self.run:
                count+=1
                if len(spans)<self._span_limit:spans.append((self.count-1-self.run,self.count-1))
            result.update(static_spans=spans,static_span_count=count,static_spans_truncated=count>len(spans))
        return result


def temporal_report(frames, *, static_threshold=.003, cut_threshold=.32, include_static_span=False,static_span_limit=None):
    """Normalized RGB diagnostics; optional inclusive zero-based static span (earliest tie)."""
    acc=TemporalAccumulator(static_threshold=static_threshold,cut_threshold=cut_threshold,reuse_difference_buffer=True,static_span_limit=static_span_limit)
    for frame in frames:acc.add(frame)
    return acc.report(include_static_span=include_static_span)


def temporal_gate(report, *, max_static_fraction=.85, max_static_pairs=12,
                  max_cut_fraction=.5,max_mean_noncut_change=None):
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
    if max_mean_noncut_change is not None:
        if type(max_mean_noncut_change) not in (int,float) or not isfinite(max_mean_noncut_change) or not 0<=max_mean_noncut_change<=1:raise ValueError("Invalid mean motion limit")
        mean=report["mean_noncut_change"]
        if mean is None:reasons.append("missing_noncut_motion")
        elif mean>max_mean_noncut_change:reasons.append("high_mean_noncut_motion")
    return {"passed":not reasons,"reasons":tuple(reasons)}

class LuminanceAccumulator:
    """Incremental global luminance diagnostics for shared decode pipelines."""
    def __init__(self,*,dark_threshold=.025,flicker_threshold=.18,include_highlights=False,highlight_fraction_limit=None,include_dark_span=False,dark_span_limit=None):
        if any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in (dark_threshold,flicker_threshold)) or flicker_threshold==0:
            raise ValueError("Invalid luminance threshold")
        if type(include_highlights) is not bool:raise ValueError("Invalid highlight measurement setting")
        if highlight_fraction_limit is not None and (not include_highlights or type(highlight_fraction_limit) not in (int,float) or not isfinite(highlight_fraction_limit) or not 0<=highlight_fraction_limit<=1):raise ValueError("Invalid highlight fraction limit")
        self.highlight_fraction_limit=highlight_fraction_limit;self.highlight_run=self.longest_highlight_run=self.highlight_frames=0
        self.longest_highlight_span=None
        if type(include_dark_span) is not bool:raise ValueError("Invalid dark span setting")
        self.include_dark_span=include_dark_span;self.longest_dark_span=None
        if dark_span_limit is not None and (type(dark_span_limit) is not int or not 1<=dark_span_limit<=256):
            raise ValueError("Invalid dark span limit")
        self.dark_span_limit=dark_span_limit;self.dark_spans=[];self.dark_span_count=0
        self.dark_threshold=dark_threshold;self.flicker_threshold=flicker_threshold
        self.include_highlights=include_highlights;self.peak_highlight_fraction=0.;self.peak_highlight_frame=0
        self.count=self.dark=self.longest=self.run=self.flicker=0
        self.previous=self.prior_delta=self.shape=None
        self._weighted=self._scratch=None

    def add(self,frame):
        self.add_rgb(np.asarray(frame if frame.mode=="RGB" else frame.convert("RGB"),dtype=np.uint8))

    def add_rgb(self,rgb):
        """Consume an already decoded uint8 RGB frame without recasting all channels."""
        if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or not rgb.size or (self.shape is not None and rgb.shape!=self.shape):raise ValueError("Inconsistent RGB frame")
        self.shape=rgb.shape
        if self._weighted is None:
            self._weighted=np.empty(rgb.shape[:2],dtype=np.float32)
            self._scratch=np.empty_like(self._weighted)
        weighted,scratch=self._weighted,self._scratch
        np.multiply(rgb[:,:,0],np.float32(.2126),out=weighted,dtype=np.float32)
        for channel,weight in ((1,.7152),(2,.0722)):
            np.multiply(rgb[:,:,channel],np.float32(weight),out=scratch,dtype=np.float32)
            np.add(weighted,scratch,out=weighted)
        level=float(weighted.mean()/255)
        if self.include_highlights:
            # Reuse float scratch as a 0/1 mask; no extra image or decode.
            np.greater_equal(weighted,np.float32(250),out=scratch,casting="unsafe")
            fraction=float(np.count_nonzero(scratch)/scratch.size)
            if fraction>self.peak_highlight_fraction:
                self.peak_highlight_fraction=fraction;self.peak_highlight_frame=self.count
            if self.highlight_fraction_limit is not None:
                if fraction>self.highlight_fraction_limit:
                    self.highlight_frames+=1;self.highlight_run+=1
                    if self.highlight_run>self.longest_highlight_run:
                        self.longest_highlight_run=self.highlight_run;self.longest_highlight_span=(self.count+1-self.highlight_run,self.count+1)
                else:self.highlight_run=0
        self.count+=1
        if level<=self.dark_threshold:
            self.dark+=1;self.run+=1
            if self.run>self.longest:
                self.longest=self.run
                if self.include_dark_span:self.longest_dark_span=(self.count-self.run,self.count)
        else:
            if self.run and self.dark_span_limit is not None:
                self.dark_span_count+=1
                if len(self.dark_spans)<self.dark_span_limit:
                    self.dark_spans.append((self.count-1-self.run,self.count-1))
            self.run=0
        if self.previous is not None:
            delta=level-self.previous
            if self.prior_delta is not None and delta*self.prior_delta<0 and min(abs(delta),abs(self.prior_delta))>=self.flicker_threshold:self.flicker+=1
            self.prior_delta=delta
        self.previous=level

    def report(self):
        if not self.count:raise ValueError("At least one frame required")
        result={"frames":self.count,"dark_frames":self.dark,"longest_dark_run":self.longest,
                "alternating_brightness_candidates":self.flicker,"dark_fraction":self.dark/self.count}
        if self.include_dark_span:result["longest_dark_span"]=self.longest_dark_span
        if self.dark_span_limit is not None:
            spans=list(self.dark_spans);count=self.dark_span_count+bool(self.run)
            if self.run and len(spans)<self.dark_span_limit:spans.append((self.count-self.run,self.count))
            result.update(dark_spans=spans,dark_span_count=count,dark_spans_truncated=count>len(spans))
        if self.include_highlights:result.update(peak_highlight_fraction=self.peak_highlight_fraction,peak_highlight_frame=self.peak_highlight_frame,highlight_luma_threshold=250)
        if self.highlight_fraction_limit is not None:result.update(highlight_frames=self.highlight_frames,longest_highlight_run=self.longest_highlight_run,longest_highlight_span=self.longest_highlight_span)
        return result

def luminance_diagnostics(frames,*,dark_threshold=.025,flicker_threshold=.18):
    """Flag dark frames and alternating global brightness jumps; not perceptual QA."""
    acc=LuminanceAccumulator(dark_threshold=dark_threshold,flicker_threshold=flicker_threshold)
    for frame in frames:acc.add(frame)
    return acc.report()
