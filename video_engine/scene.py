"""Compose timed frame effects without modifying source images."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class TimedEffect:
    start: float
    end: float
    apply: object
    def __post_init__(self):
        if not isfinite(self.start) or not isfinite(self.end) or self.end<=self.start or not callable(self.apply):
            raise ValueError("Invalid timed effect")

def apply_effects(frame,t,effects):
    result=frame.copy()
    for effect in effects:
        if effect.start<=t<effect.end:
            result=effect.apply(result,(t-effect.start)/(effect.end-effect.start))
    return result
