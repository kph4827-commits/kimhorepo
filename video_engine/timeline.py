from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Clip:
    start:float
    duration:float
    source:object
    layer:int=0
    def __post_init__(self):
        if not isfinite(self.start) or not isfinite(self.duration) or self.start<0 or self.duration<=0:
            raise ValueError("Invalid clip")

def active_clips(clips,t):
    return sorted((c for c in clips if c.start<=t<c.start+c.duration),key=lambda c:c.layer)

def duration(clips):
    return max((c.start+c.duration for c in clips),default=0)

def frame_count(seconds,fps):
    import math
    if seconds<0 or fps<=0:raise ValueError("Invalid timing")
    return math.ceil(seconds*fps)
