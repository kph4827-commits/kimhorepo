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

def shot_at(shots,t):
    if isinstance(t,bool) or not isinstance(t,(float,int)) or t < 0 or (isinstance(t,float) and not isfinite(t)):
        raise ValueError("Negative or non-finite time")
    from decimal import Decimal
    point=Decimal(str(t))
    start=Decimal(0)
    for shot in shots:
        end=start+Decimal(str(shot.seconds))
        if point < end:
            return shot, float(point-start)
        start=end
    return None, 0
