"""Two-bone screen-space arm solving for stylized animated characters."""
from dataclasses import dataclass
from math import isfinite,hypot,cos,sin,radians
from .rig import two_bone_ik

@dataclass(frozen=True)
class ArmPose:
    shoulder: tuple[float,float]
    elbow: tuple[float,float]
    hand: tuple[float,float]
    clamped: bool

def solve_arm(shoulder,target,upper=23.,lower=25.,bend=-1):
    """Keep segment lengths fixed, clamp unreachable targets; no physics claim."""
    if not all(isfinite(v) for v in (*shoulder,*target,upper,lower)) or upper<=0 or lower<=0:
        raise ValueError("Invalid arm geometry")
    if bend not in (-1,1):
        raise ValueError("bend must be -1 or 1")
    sx,sy=shoulder
    dx,dy=target[0]-sx,target[1]-sy
    angle,elbow_angle=two_bone_ik((dx,dy),upper,lower,bend)
    a,b=radians(angle),radians(angle+elbow_angle)
    elbow=(sx+upper*cos(a),sy+upper*sin(a))
    hand=(elbow[0]+lower*cos(b),elbow[1]+lower*sin(b))
    return ArmPose((sx,sy),elbow,hand,hypot(dx,dy)>upper+lower or hypot(dx,dy)<abs(upper-lower))
