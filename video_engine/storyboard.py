"""Validated reusable scene descriptions."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Shot:
    name:str
    seconds:float
    camera:str="wide"
    transition:str="cut"
    def __post_init__(self):
        if not self.name or not isfinite(self.seconds) or self.seconds<=0:raise ValueError("Invalid shot")
        if self.camera not in ("wide","medium","close","tracking","low_angle","duel_tracking","high_angle"):raise ValueError("Invalid camera")
        if self.transition not in ("cut","fade","wipe"):raise ValueError("Invalid transition")

def shot_at(shots,t):
    if t<0:raise ValueError("Negative time")
    start=0
    for shot in shots:
        if t<start+shot.seconds:return shot,t-start
        start+=shot.seconds
    return None,0


class ShotTimeline:
    """Reusable binary-search shot lookup for repeated frame/time queries."""
    def __init__(self,shots):
        from itertools import islice
        self.shots=tuple(islice(shots,513))
        if not 1<=len(self.shots)<=512 or any(not isinstance(s,Shot) for s in self.shots):raise ValueError("Invalid timeline shots")
        ends=[];total=0.
        for shot in self.shots:
            total+=shot.seconds
            if not isfinite(total) or (ends and total<=ends[-1]):raise ValueError("Invalid cumulative duration")
            ends.append(total)
        self.ends=tuple(ends);self.duration=total
    def at(self,t):
        from bisect import bisect_right
        if type(t) not in (int,float) or not isfinite(t) or t<0:raise ValueError("Invalid timeline time")
        i=bisect_right(self.ends,t)
        if i==len(self.shots):return None,0
        return self.shots[i],t-(self.ends[i-1] if i else 0)

    def iter_at(self,times):
        """Look up nondecreasing timestamps in a single timeline sweep."""
        i=0;previous=None
        for t in times:
            if type(t) not in (int,float) or not isfinite(t) or t<0 or (previous is not None and t<previous):raise ValueError("Invalid ordered timeline time")
            previous=t
            while i<len(self.ends) and t>=self.ends[i]:i+=1
            yield (self.shots[i],t-(self.ends[i-1] if i else 0)) if i<len(self.shots) else (None,0)
