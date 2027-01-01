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
        if self.camera not in ("wide","medium","close","tracking"):raise ValueError("Invalid camera")
        if self.transition not in ("cut","fade","wipe"):raise ValueError("Invalid transition")

def shot_at(shots, t):
    if not math.isfinite(t) or t < 0:
        raise ValueError("Negative or non-finite time")
    start = 0
    for shot in shots:
        if t < start + shot.seconds:
            return shot, t - start
        start += shot.seconds
    return None, 0
