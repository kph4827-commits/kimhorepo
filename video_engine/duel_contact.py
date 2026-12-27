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


def swept_circle_contact(a0,b0,a1,b1,radius_sum):
    """Earliest overlap fraction for two linearly moving 2D circles in [0,1]."""
    from math import sqrt
    if not all(isfinite(v) for v in (*a0,*b0,*a1,*b1,radius_sum)) or radius_sum<=0:
        raise ValueError("Invalid circle motion")
    x,y=a0[0]-b0[0],a0[1]-b0[1]
    vx,vy=(a1[0]-b1[0])-x,(a1[1]-b1[1])-y
    c=x*x+y*y-radius_sum*radius_sum
    if c<=0:return 0.
    a=vx*vx+vy*vy
    if a==0:return None
    b=2*(x*vx+y*vy)
    disc=b*b-4*a*c
    if disc<0:return None
    f=(-b-sqrt(disc))/(2*a)
    return f if 0<=f<=1 else None

def fist_pair_at(t,width,height,ik=False):
    phase,s,gap,reach=duel_layout(t,width,height)
    a=fighter_fist_center(width/2-gap,height*.83,phase,s,1,reach,ik)
    b=fighter_fist_center(width/2+gap,height*.83,phase+.6,s,-1,reach,ik)
    return a,b,14*s

@lru_cache(maxsize=32)
def first_swept_contact(width,height,ik=False,samples_per_second=120):
    """Sub-frame overlap candidate, linear approximation between pose samples."""
    if type(samples_per_second) is not int or not 1<=samples_per_second<=1000:
        raise ValueError("Invalid sample rate")
    a,b,radius=fist_pair_at(0,width,height,ik)
    for i in range(1,2*samples_per_second):
        aa,bb,_=fist_pair_at(i/samples_per_second,width,height,ik)
        fraction=swept_circle_contact(a,b,aa,bb,radius)
        if fraction is not None:
            ax,ay=(v+(w-v)*fraction for v,w in zip(a,aa))
            bx,by=(v+(w-v)*fraction for v,w in zip(b,bb))
            return Contact((i-1+fraction)/samples_per_second,(ax+bx)/2,(ay+by)/2)
        a,b=aa,bb
    return None
