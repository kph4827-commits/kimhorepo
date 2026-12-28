"""Deterministic 3D two-bone IK with an explicit elbow pole direction."""
from dataclasses import dataclass
from math import isfinite,sqrt,hypot
@dataclass(frozen=True)
class ArmPose3D:
    shoulder: tuple[float,float,float]
    elbow: tuple[float,float,float]
    hand: tuple[float,float,float]
    clamped: bool
def _vec(value):
    v=tuple(value)
    if len(v)!=3 or any(type(x) not in (int,float) or not isfinite(x) or abs(x)>1e6 for x in v):raise ValueError("Invalid 3D vector")
    return tuple(float(x) for x in v)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _scale(a,k):return tuple(x*k for x in a)
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _unit(v):
    n=hypot(*v)
    return _scale(v,1/n) if n>1e-12 else None
def solve_arm_3d(shoulder,target,pole_direction,upper=1.,lower=1.):
    """Preserve fixed segment lengths and clamp unreachable targets.

    Pole is a direction, not a position. Parallel/zero poles use a stable
    least-aligned world axis; exact coincident targets use an arbitrary +X axis.
    """
    s,t,p=_vec(shoulder),_vec(target),_vec(pole_direction)
    if any(type(x) not in (int,float) or not isfinite(x) or not 1e-6<=x<=1e6 for x in (upper,lower)):
        raise ValueError("Invalid segment lengths")
    delta=_sub(t,s);distance=hypot(*delta);u=_unit(delta) or (1.,0.,0.)
    minimum=abs(upper-lower);maximum=upper+lower
    d=min(max(distance,minimum),maximum)
    normal=_unit(_sub(p,_scale(u,_dot(p,u))))
    if normal is None:
        basis=min(((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),key=lambda x:abs(_dot(x,u)))
        normal=_unit(_sub(basis,_scale(u,_dot(basis,u))))
    hand=_add(s,_scale(u,d))
    if d<=1e-12:elbow=_add(s,_scale(normal,upper))
    else:
        along=(upper*upper-lower*lower+d*d)/(2*d)
        along=max(-upper,min(upper,along))
        height=sqrt(max(0.,upper*upper-along*along))
        elbow=_add(_add(s,_scale(u,along)),_scale(normal,height))
    return ArmPose3D(s,elbow,hand,distance<minimum or distance>maximum)
