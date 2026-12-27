"""Piecewise eased scalar keyframes."""
from bisect import bisect_right
from math import isfinite
from .timing import interpolate

def sample_keyframes(keys, timestamp):
    keys = tuple(keys)
    if not keys or not isfinite(timestamp):
        raise ValueError("Invalid keyframes or timestamp")
    times = [k[0] for k in keys]
    if any(not isfinite(t) or not isfinite(v) for t,v in keys) or any(a >= b for a,b in zip(times,times[1:])):
        raise ValueError("Keyframes must be finite and strictly ordered")
    i = bisect_right(times, timestamp)
    if i == 0:
        return keys[0][1]
    if i == len(keys):
        return keys[-1][1]
    a,x = keys[i-1]
    b,y = keys[i]
    return interpolate(x,y,(timestamp-a)/(b-a))
