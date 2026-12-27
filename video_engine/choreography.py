"""Time-indexed attack choreography with deterministic interpolation."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Beat:
    time:float
    reach:float
    lean:float
    guard:float

def sample_beats(beats,t):
    beats=tuple(beats)
    if not beats or any(not all(isfinite(v) for v in (b.time,b.reach,b.lean,b.guard)) for b in beats):raise ValueError("Invalid beats")
    if any(a.time>=b.time for a,b in zip(beats,beats[1:])):raise ValueError("Times must increase")
    if t<=beats[0].time:return beats[0]
    for a,b in zip(beats,beats[1:]):
        if t<=b.time:
            p=(t-a.time)/(b.time-a.time);p=p*p*(3-2*p)
            return Beat(t,*(x+(y-x)*p for x,y in zip((a.reach,a.lean,a.guard),(b.reach,b.lean,b.guard))))
    return beats[-1]
