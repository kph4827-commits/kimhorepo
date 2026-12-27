"""Interpolate joint-angle keyframes via shortest angular path."""
from bisect import bisect_right

def angle_lerp(a,b,t):
    return a+((b-a+180)%360-180)*max(0,min(1,t))

def sample_pose(keys,t):
    if not keys:raise ValueError("No keyframes")
    times=[k[0] for k in keys]
    if any(b<=a for a,b in zip(times,times[1:])):raise ValueError("Keyframes must increase")
    i=bisect_right(times,t)
    if i==0:return dict(keys[0][1])
    if i==len(keys):return dict(keys[-1][1])
    ta,a=keys[i-1];tb,b=keys[i]
    p=(t-ta)/(tb-ta);p=p*p*(3-2*p)
    return {k:angle_lerp(a.get(k,b.get(k,0)),b.get(k,a.get(k,0)),p) for k in a.keys()|b.keys()}
