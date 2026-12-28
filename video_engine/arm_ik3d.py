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

def sample_arm_motion(shoulder,keyframes,pole_direction,*,steps_per_segment=12,upper=1.,lower=1.):
    """Interpolate hand targets with eased segment transitions, solving IK per sample.

    Keyframes are uniformly spaced; downstream consumers assign a frame rate.
    Includes both boundary poses, with shared segment boundaries emitted once.
    """
    if type(steps_per_segment) is not int or not 1<=steps_per_segment<=240:
        raise ValueError("Invalid motion sampling interval")
    from itertools import islice
    keys=tuple(_vec(v) for v in islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 target keyframes")
    shoulder,pole_direction=_vec(shoulder),_vec(pole_direction)
    poses=[solve_arm_3d(shoulder,keys[0],pole_direction,upper,lower)]
    for a,b in zip(keys,keys[1:]):
        for i in range(1,steps_per_segment+1):
            t=i/steps_per_segment;u=t*t*(3-2*t)
            target=_add(a,_scale(_sub(b,a),u))
            poses.append(solve_arm_3d(shoulder,target,pole_direction,upper,lower))
    return tuple(poses)

def arm_motion_contract(shoulder,keyframes,pole_direction,*,fps=24,steps_per_segment=12,upper=1.,lower=1.):
    """JSON-ready v1 poses in world coordinates, for a separate renderer."""
    if type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid motion FPS")
    poses=sample_arm_motion(shoulder,keyframes,pole_direction,steps_per_segment=steps_per_segment,upper=upper,lower=lower)
    return {"schema_version":1,"fps":fps,"poses":[{"shoulder":list(p.shoulder),
        "elbow":list(p.elbow),"hand":list(p.hand),"clamped":p.clamped} for p in poses]}

def timed_arm_motion_contract(shoulder,keyframes,pole_direction,*,fps=24,upper=1.,lower=1.):
    """Frame-indexed targets, including both endpoints with variable segment lengths."""
    from itertools import islice
    if type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid motion FPS")
    keys=list(islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 keyframes")
    parsed=[]
    for index,target in keys:
        if type(index) is not int or not 0<=index<100000 or (parsed and index<=parsed[-1][0]):
            raise ValueError("Keyframe indices must strictly increase")
        parsed.append((index,_vec(target)))
    if parsed[0][0]!=0:raise ValueError("First keyframe must start at zero")
    poses=[]
    for (a,va),(b,vb) in zip(parsed,parsed[1:]):
        for frame in range(a,b):
            t=(frame-a)/(b-a);u=t*t*(3-2*t)
            poses.append(solve_arm_3d(shoulder,_add(va,_scale(_sub(vb,va),u)),pole_direction,upper,lower))
    poses.append(solve_arm_3d(shoulder,parsed[-1][1],pole_direction,upper,lower))
    return {"schema_version":1,"fps":fps,"poses":[{"shoulder":list(p.shoulder),
        "elbow":list(p.elbow),"hand":list(p.hand),"clamped":p.clamped} for p in poses]}

def moving_shoulder_contract(keyframes,pole_direction,*,fps=24,upper=1.,lower=1.):
    """Keyframes (frame, world shoulder, shoulder-relative hand target)."""
    from itertools import islice
    keys=list(islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 keyframes")
    parsed=[(i,_vec(s),_vec(t)) for i,s,t in keys]
    local=timed_arm_motion_contract((0,0,0),[(i,t) for i,_,t in parsed],pole_direction,fps=fps,upper=upper,lower=lower)
    origins=[]
    for (a,sa,_),(b,sb,_) in zip(parsed,parsed[1:]):
        for frame in range(a,b):
            t=(frame-a)/(b-a);u=t*t*(3-2*t)
            origins.append(_add(sa,_scale(_sub(sb,sa),u)))
    origins.append(parsed[-1][1])
    for pose,origin in zip(local["poses"],origins):
        for joint in ("shoulder","elbow","hand"):pose[joint]=list(_add(pose[joint],origin))
    return local
