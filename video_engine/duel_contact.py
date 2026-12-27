"""Approximate scripted screen-space fist overlap for original duel VFX."""
from dataclasses import dataclass
from math import hypot,isfinite
from functools import lru_cache
from .choreography import Beat,sample_beats
from .pose_fighter import fighter_fist_center

@dataclass(frozen=True)
class Contact:
    phase: float
    x: float
    y: float

def duel_layout(t,width,height):
    if not isfinite(t) or min(width,height)<=0:raise ValueError("Invalid duel layout")
    s=min(width/640,height/360)
    phase=t%2
    beat=sample_beats([Beat(0,25,0,1),Beat(.4,20,0,1),Beat(.65,60,0,0),Beat(1.3,25,0,1),Beat(2,25,0,1)],phase)
    gap=(125-(beat.reach-25)*2.2)*s
    return phase,s,gap,beat.reach

def contact_at(t,width,height,ik=False):
    phase,s,gap,reach=duel_layout(t,width,height)
    a=fighter_fist_center(width/2-gap,height*.83,phase,s,1,reach,ik)
    b=fighter_fist_center(width/2+gap,height*.83,phase+.6,s,-1,reach,ik)
    if hypot(a[0]-b[0],a[1]-b[1])>14*s:return None
    return Contact(phase,(a[0]+b[0])/2,(a[1]+b[1])/2)

@lru_cache(maxsize=32)
def first_contact(width,height,ik=False,samples_per_second=120):
    """Sample one scripted two-second cycle, returning first overlap candidate."""
    if type(samples_per_second) is not int or not 1<=samples_per_second<=1000:
        raise ValueError("Invalid sample rate")
    for i in range(2*samples_per_second):
        result=contact_at(i/samples_per_second,width,height,ik)
        if result is not None:return result
    return None
