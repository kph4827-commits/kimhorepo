"""Deterministic 3D two-bone IK with an explicit elbow pole direction."""
from dataclasses import dataclass
from math import isfinite,sqrt,hypot,cos,sin,pi,expm1
_EASINGS=("smooth","linear","smoother","ease_in","ease_out","sine")
@dataclass(frozen=True)
class ArmPose3D:
    shoulder: tuple[float,float,float]
    elbow: tuple[float,float,float]
    hand: tuple[float,float,float]
    clamped: bool
def _validate_xyz(v):
    if len(v)!=3 or any(type(x) not in (int,float) or not isfinite(x) or abs(x)>1e6 for x in v):raise ValueError("Invalid 3D vector")

def _vec(value):
    v=tuple(value)
    _validate_xyz(v)
    return tuple(float(x) for x in v)
def _dot(a,b):return sum((a[0]*b[0],a[1]*b[1],a[2]*b[2]))
def _scale(a,k):return (a[0]*k,a[1]*k,a[2]*k)
def _sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def _add(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def _unit(v):
    n=hypot(*v)
    return _scale(v,1/n) if n>1e-12 else None
def solve_arm_3d(shoulder,target,pole_direction,upper=1.,lower=1.):
    """Preserve fixed segment lengths and clamp unreachable targets.

    Pole is a direction, not a position. Parallel/zero poles use a stable
    least-aligned world axis; exact coincident targets use an arbitrary +X axis.
    """
    s,t,p=_vec(shoulder),_vec(target),_vec(pole_direction)
    _validate_lengths(upper,lower)
    return _solve_validated(s,t,p,upper,lower)

def _validate_lengths(upper,lower):
    if any(type(x) not in (int,float) or not isfinite(x) or not 1e-6<=x<=1e6 for x in (upper,lower)):
        raise ValueError("Invalid segment lengths")

def _solve_validated(s,t,p,upper,lower):
    delta=_sub(t,s);distance=hypot(*delta)
    if distance>1e-12:u=_scale(delta,1/distance)
    elif distance:u=tuple(x/distance for x in delta)
    else:u=(1.,0.,0.)
    minimum=abs(upper-lower);maximum=upper+lower
    d=min(max(distance,minimum),maximum)
    clamped=distance<minimum or distance>maximum
    hand=_add(s,_scale(u,d))
    # At a reach limit the triangle is collinear: no pole or square root
    # is needed. Handle even very small positive inner radii exactly.
    if d==maximum or (minimum>0 and d==minimum):
        along=upper if d==maximum or upper>=lower else -upper
        return ArmPose3D(s,_add(s,_scale(u,along)),hand,clamped)
    normal=_unit(_sub(p,_scale(u,_dot(p,u))))
    if normal is None:
        basis=min(((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),key=lambda x:abs(_dot(x,u)))
        normal=_unit(_sub(basis,_scale(u,_dot(basis,u))))
    if d<=1e-12:elbow=_add(s,_scale(normal,upper))
    else:
        along=(upper*upper-lower*lower+d*d)/(2*d)
        along=max(-upper,min(upper,along))
        height=sqrt(max(0.,upper*upper-along*along))
        elbow=_add(_add(s,_scale(u,along)),_scale(normal,height))
    return ArmPose3D(s,elbow,hand,clamped)

def _solve_targets(shoulder,targets,pole,upper,lower):
    """Reuse solved poses with a bounded cache for recurring targets."""
    from collections import OrderedDict
    previous=None;cache=OrderedDict()
    for target in targets:
        if target!=previous:
            if target in cache:
                pose=cache[target];cache.move_to_end(target)
            else:
                pose=_solve_validated(shoulder,target,pole,upper,lower)
                cache[target]=pose
                if len(cache)>16:cache.popitem(last=False)
            previous=target
        yield pose

def _eased_segment(a,b,steps,start,stop,easing="smooth"):
    """Sample a segment over [start, stop); stationary segments reuse one vector."""
    from itertools import repeat
    if a==b:
        yield from repeat(tuple(float(x) for x in a),stop-start)
        return
    delta=_sub(b,a)
    for i in range(start,stop):
        if i==0:
            yield a;continue
        if i==steps:
            yield b;continue
        t=i/steps
        if easing=="linear":u=t
        elif easing=="smoother":u=t*t*t*(t*(6*t-15)+10)
        elif easing=="ease_in":u=t*t
        elif easing=="ease_out":u=t*(2-t)
        elif easing=="sine":u=(1-cos(pi*t))*.5
        else:u=t*t*(3-2*t)
        yield _add(a,_scale(delta,u))


def _sample_arm_poses(shoulder,keyframes,pole_direction,*,steps_per_segment=12,upper=1.,lower=1.,easing="smooth"):
    """Interpolate hand targets with eased segment transitions, solving IK per sample.

    Keyframes are uniformly spaced; downstream consumers assign a frame rate.
    Includes both boundary poses, with shared segment boundaries emitted once.
    """
    if easing not in _EASINGS:raise ValueError("Invalid motion easing")
    if type(steps_per_segment) is not int or not 1<=steps_per_segment<=240:
        raise ValueError("Invalid motion sampling interval")
    from itertools import islice
    keys=tuple(_vec(v) for v in islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 target keyframes")
    shoulder,pole_direction=_vec(shoulder),_vec(pole_direction)
    _validate_lengths(upper,lower)
    def targets():
        yield keys[0]
        for a,b in zip(keys,keys[1:]):
            yield from _eased_segment(a,b,steps_per_segment,1,steps_per_segment+1,easing)
    yield from _solve_targets(shoulder,targets(),pole_direction,upper,lower)

def sample_arm_motion(shoulder,keyframes,pole_direction,*,steps_per_segment=12,upper=1.,lower=1.,easing="smooth"):
    """Return immutable uniformly sampled poses; reuse consecutive equal targets."""
    return tuple(_sample_arm_poses(shoulder,keyframes,pole_direction,steps_per_segment=steps_per_segment,upper=upper,lower=lower,easing=easing))

def _pose_contract(fps,poses):
    return {"schema_version":1,"fps":fps,"poses":[{"shoulder":list(p.shoulder),
        "elbow":list(p.elbow),"hand":list(p.hand),"clamped":p.clamped} for p in poses]}

def arm_motion_contract(shoulder,keyframes,pole_direction,*,fps=24,steps_per_segment=12,upper=1.,lower=1.,easing="smooth"):
    """JSON-ready v1 poses in world coordinates, for a separate renderer."""
    if type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid motion FPS")
    poses=_sample_arm_poses(shoulder,keyframes,pole_direction,steps_per_segment=steps_per_segment,upper=upper,lower=lower,easing=easing)
    return _pose_contract(fps,poses)

def timed_arm_motion_contract(shoulder,keyframes,pole_direction,*,fps=24,upper=1.,lower=1.,easing="smooth",segment_easings=None,max_frames=100000):
    """Frame-indexed targets, including both endpoints with variable segment lengths."""
    from itertools import islice
    if type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid motion FPS")
    if easing not in _EASINGS:raise ValueError("Invalid motion easing")
    keys=list(islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 keyframes")
    parsed=[]
    for index,target in keys:
        if type(index) is not int or not 0<=index<100000 or (parsed and index<=parsed[-1][0]):
            raise ValueError("Keyframe indices must strictly increase")
        parsed.append((index,_vec(target)))
    if parsed[0][0]!=0:raise ValueError("First keyframe must start at zero")
    if type(max_frames) is not int or not 2<=max_frames<=100000 or parsed[-1][0]>=max_frames:raise ValueError("Motion frame budget exceeded")
    easings=_segment_easings(len(parsed)-1,easing,segment_easings)
    shoulder,pole_direction=_vec(shoulder),_vec(pole_direction)
    _validate_lengths(upper,lower)
    return _pose_contract(fps,_solve_targets(shoulder,_timed_targets(parsed,easings),pole_direction,upper,lower))

def _segment_easings(count,easing,segment_easings):
    if segment_easings is None:return (easing,)*count
    if not isinstance(segment_easings,(list,tuple)) or len(segment_easings)!=count or any(e not in _EASINGS for e in segment_easings):raise ValueError("Invalid segment easings")
    return tuple(segment_easings)

def _timed_targets(parsed,easings):
    for (a,va),(b,vb),easing in zip(parsed,parsed[1:],easings):
        yield from _eased_segment(va,vb,b-a,0,b-a,easing)
    yield parsed[-1][1]

def moving_shoulder_contract(keyframes,pole_direction,*,fps=24,upper=1.,lower=1.,easing="smooth",segment_easings=None,max_frames=100000):
    """Keyframes (frame, world shoulder, shoulder-relative hand target)."""
    from itertools import islice
    keys=list(islice(keyframes,129))
    if not 2<=len(keys)<=128:raise ValueError("Expected 2 to 128 keyframes")
    parsed=[(i,_vec(s),_vec(t)) for i,s,t in keys]
    if type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid motion FPS")
    if easing not in _EASINGS:raise ValueError("Invalid motion easing")
    if parsed[0][0]!=0 or any(type(i) is not int or not 0<=i<100000 or (j and i<=parsed[j-1][0]) for j,(i,_,_) in enumerate(parsed)):raise ValueError("Invalid keyframe indices")
    if type(max_frames) is not int or not 2<=max_frames<=100000 or parsed[-1][0]>=max_frames:raise ValueError("Motion frame budget exceeded")
    easings=_segment_easings(len(parsed)-1,easing,segment_easings)
    pole_direction=_vec(pole_direction);_validate_lengths(upper,lower)
    local=_solve_targets((0.,0.,0.),_timed_targets([(i,t) for i,_,t in parsed],easings),pole_direction,upper,lower)
    origins=_timed_targets([(i,s) for i,s,_ in parsed],easings)
    def world():
        for p,origin in zip(local,origins):
            yield ArmPose3D(_add(p.shoulder,origin),_add(p.elbow,origin),_add(p.hand,origin),p.clamped)
    return _pose_contract(fps,world())

def _transform_single_arm(contract,*,mirror_axis=None,origin=0.,reverse=False,offset=None):
    """Validate and copy each canonical pose once for either transform."""
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60:raise ValueError("Expected canonical single-arm motion")
    packed=set(contract)=={"schema_version","fps","format","pose_rows"} and contract["format"]=="packed_pose_v1"
    if not packed and set(contract)!={"schema_version","fps","poses"}:raise ValueError("Expected canonical single-arm motion")
    key="pose_rows" if packed else "poses"
    _check_motion_row_counts(contract,key,"secondary_rows" if packed else "secondary_poses",100000)
    def translate(value,axis):
        result=value+offset[axis]
        if abs(result)>1e6:raise ValueError("Translated joint exceeds bounds")
        return result
    def reflect(value):
        result=2*origin-value
        if abs(result)>1e6:raise ValueError("Mirrored joint exceeds bounds")
        return result
    source=reversed(contract[key]) if reverse else iter(contract[key]);out=[]
    for pose in source:
        if packed:
            _decode_packed_pose(pose,materialize=False)
            row=pose.copy()
            if mirror_axis is not None:
                for j in (mirror_axis,mirror_axis+3,mirror_axis+6):row[j]=reflect(row[j])
            if offset is not None:
                for j in range(9):row[j]=translate(row[j],j%3)
        else:
            if not isinstance(pose,dict) or set(pose)!={"shoulder","elbow","hand","clamped"} or type(pose["clamped"]) is not bool:raise ValueError("Invalid pose fields")
            row={"clamped":pose["clamped"]}
            for name in ("shoulder","elbow","hand"):
                if not isinstance(pose[name],(list,tuple)):raise ValueError("Invalid motion joint")
                _validate_xyz(pose[name]);point=list(pose[name])
                if mirror_axis is not None:point[mirror_axis]=reflect(point[mirror_axis])
                if offset is not None:
                    for j in range(3):point[j]=translate(point[j],j)
                row[name]=point
        out.append(row)
    return {**contract,key:out}


def mirror_arm_motion(contract,*,axis="x",origin=0.,reverse=False):
    """Reflect and optionally reverse a canonical single-arm clip in one pass."""
    if axis not in ("x","y","z") or type(origin) not in (int,float) or not isfinite(origin) or abs(origin)>1e6:raise ValueError("Invalid mirror plane")
    if type(reverse) is not bool:raise ValueError("Invalid reverse setting")
    return _transform_single_arm(contract,mirror_axis=("x","y","z").index(axis),origin=origin,reverse=reverse)


def translate_arm_motion(contract,offset):
    """Reposition an entire single-arm clip in world space without IK or format conversion."""
    if not isinstance(offset,(tuple,list)):raise ValueError("Invalid translation vector")
    offset=_vec(offset)
    return _transform_single_arm(contract,offset=offset if any(offset) else None)


def slice_arm_motion(contract,start,end,*,max_frames=100000):
    """Copy a canonical single-arm frame window [start,end), without solving IK.

    Only selected poses are validated/copied; source metadata and row count are
    checked first. Packed input stays packed, so no unused pose expansion.
    """
    if type(max_frames) is not int or not 2<=max_frames<=100000:raise ValueError("Invalid slice frame budget")
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60:raise ValueError("Expected canonical single-arm motion")
    packed=contract.get("format")=="packed_pose_v1"
    key="pose_rows" if packed else "poses"
    if set(contract)!=({"schema_version","fps","format","pose_rows"} if packed else {"schema_version","fps","poses"}):raise ValueError("Expected canonical single-arm motion")
    _check_motion_row_counts(contract,key,"secondary_rows" if packed else "secondary_poses",100000)
    if type(start) is not int or type(end) is not int or not 0<=start<end<=len(contract[key]) or not 2<=end-start<=max_frames:raise ValueError("Invalid motion slice bounds or budget")
    return _transform_single_arm({**contract,key:contract[key][start:end]})


def rotate_arm_motion(contract,*,axis="z",degrees=0.,origin=(0.,0.,0.)):
    """Rigidly rotate every joint about a world-space pivot, without IK reconstruction."""
    if axis not in ("x","y","z") or type(degrees) not in (int,float) or not isfinite(degrees) or abs(degrees)>360:raise ValueError("Invalid arm rotation")
    if not isinstance(origin,(tuple,list)):raise ValueError("Invalid rotation origin")
    origin=_vec(origin)
    result=_transform_single_arm(contract)
    if degrees%360==0:return result
    # Right-handed coordinate planes. Cardinal rotations use exact coefficients.
    i,j={"x":(1,2),"y":(2,0),"z":(0,1)}[axis]
    if degrees%90==0:
        c,s=((1.,0.),(0.,1.),(-1.,0.),(0.,-1.))[int(degrees//90)%4]
    else:c,s=cos(degrees*pi/180),sin(degrees*pi/180)
    def rotate(point,base):
        a,b=point[base+i]-origin[i],point[base+j]-origin[j]
        x,y=c*a-s*b+origin[i],s*a+c*b+origin[j]
        if abs(x)>1e6 or abs(y)>1e6:raise ValueError("Rotated joint exceeds bounds")
        point[base+i],point[base+j]=x,y
    if result.get("format")=="packed_pose_v1":
        for row in result["pose_rows"]:
            for base in (0,3,6):rotate(row,base)
    else:
        for pose in result["poses"]:
            for joint in ("shoulder","elbow","hand"):rotate(pose[joint],0)
    return result


def reverse_arm_motion(contract):
    """Reverse a canonical single-arm clip without solving IK or changing its format."""
    return _transform_single_arm(contract,reverse=True)


def pingpong_arm_motion(contract,*,max_frames=100000,cycles=1):
    """Return a forward/back loop without duplicate endpoint frames or IK solves."""
    if type(max_frames) is not int or not 2<=max_frames<=100000:raise ValueError("Invalid loop frame budget")
    if type(cycles) is not int or not 1<=cycles<=50000:raise ValueError("Invalid loop cycles")
    if not isinstance(contract,dict):raise ValueError("Expected canonical single-arm motion")
    key="pose_rows" if contract.get("format")=="packed_pose_v1" else "poses"
    poses=contract.get(key)
    if not isinstance(poses,list) or not 2<=len(poses) or (2*len(poses)-2)*cycles>max_frames:raise ValueError("Loop frame budget exceeded")
    # Validate/copy forward once. Copy only interior poses for the reverse leg.
    result=_transform_single_arm(contract);rows=result[key]
    def copy(p):
        return p.copy() if key=="pose_rows" else {k:v.copy() if isinstance(v,list) else v for k,v in p.items()}
    rows.extend(copy(rows[i]) for i in range(len(rows)-2,0,-1))
    period=len(rows)
    for _ in range(cycles-1):
        rows.extend(copy(rows[i]) for i in range(period))
    return result


def join_arm_motion(clips,*,require_continuity=True,max_frames=100000):
    """Join up to 64 canonical single-arm clips; shared boundary poses appear once.

    Preserve the packed/expanded format and FPS without IK solves or expansion.
    Discontinuous seams reject by default; disabling continuity preserves both
    sides of a hard cut. A positive frame budget bounds all copied rows.
    """
    from itertools import islice
    if type(require_continuity) is not bool:raise ValueError("Invalid continuity setting")
    if type(max_frames) is not int or not 2<=max_frames<=100000:raise ValueError("Invalid join frame budget")
    clips=list(islice(clips,65))
    if not 1<=len(clips)<=64:raise ValueError("Invalid motion clip count")
    fps=key=None
    total=0
    for clip in clips:
        if not isinstance(clip,dict) or clip.get("schema_version")!=1 or type(clip.get("fps")) is not int or not 24<=clip["fps"]<=60:raise ValueError("Expected canonical single-arm motion")
        packed=clip.get("format")=="packed_pose_v1"
        rowkey="pose_rows" if packed else "poses"
        if set(clip)!=({"schema_version","fps","format","pose_rows"} if packed else {"schema_version","fps","poses"}):raise ValueError("Expected canonical single-arm motion")
        if key is None:fps,key=clip["fps"],rowkey
        if rowkey!=key or clip["fps"]!=fps:raise ValueError("Motion clip formats and FPS must match")
        _check_motion_row_counts(clip,rowkey,"secondary_rows" if packed else "secondary_poses",100000)
        total+=len(clip[rowkey])
        if total>max_frames+len(clips)-1:raise ValueError("Join frame budget exceeded")
    result={"schema_version":1,"fps":fps}
    if key=="pose_rows":result["format"]="packed_pose_v1"
    out=result[key]=[]
    for clip in clips:
        rows=_transform_single_arm(clip)[key]
        same=bool(out) and out[-1]==rows[0]
        if out and not same and require_continuity:raise ValueError("Discontinuous motion boundary")
        start=int(same)
        if len(out)+len(rows)-start>max_frames:raise ValueError("Join frame budget exceeded")
        out.extend(rows[start:])
    return result


def combine_bimanual_motion(primary,secondary,*,contact_distance=.15,release_distance=None,min_contact_frames=1,min_approach_speed=None,max_contact_events=None):
    """Flag close-hand contacts; optional release hysteresis avoids event chatter."""
    from copy import deepcopy
    from math import dist
    if type(contact_distance) not in (int,float) or not isfinite(contact_distance) or not 0<contact_distance<=2:
        raise ValueError("Invalid contact distance")
    if release_distance is None:release_distance=contact_distance
    if type(release_distance) not in (int,float) or not isfinite(release_distance) or not contact_distance<=release_distance<=2:raise ValueError("Invalid release distance")
    if type(min_contact_frames) is not int or not 1<=min_contact_frames<=100000:raise ValueError("Invalid minimum contact frames")
    if min_approach_speed is not None and (type(min_approach_speed) not in (int,float) or not isfinite(min_approach_speed) or min_approach_speed<0):raise ValueError("Invalid minimum approach speed")
    if max_contact_events is not None and (type(max_contact_events) is not int or max_contact_events<0):raise ValueError("Invalid contact event budget")
    for c in (primary,secondary):
        if not isinstance(c,dict) or c.get("schema_version")!=1 or type(c.get("fps")) is not int or not 24<=c["fps"]<=60 or not isinstance(c.get("poses"),list) or not 2<=len(c["poses"])<=100000:
            raise ValueError("Invalid motion contract")
    if primary["fps"]!=secondary["fps"] or len(primary["poses"])!=len(secondary["poses"]):raise ValueError("Unsynchronized arms")
    for c in (primary,secondary):
        for p in c["poses"]:
            if not isinstance(p,dict):raise ValueError("Invalid pose")
            for name in ("shoulder","elbow","hand"):
                values=p.get(name)
                try:values=values if type(values) in (list,tuple) else tuple(values)
                except TypeError as e:raise ValueError("Invalid pose joint") from e
                _validate_xyz(values)
    contacts=[];active=False;previous=None;start=None;previous_distance=None
    def close_contact(end):
        if end-start>=min_contact_frames:
            if max_contact_events is not None and len(contacts)+2>max_contact_events:raise ValueError("Contact event budget exceeded")
            contacts.extend(({"frame":start,"event":"contact_candidate_start"},{"frame":end,"event":"contact_candidate_end"}))
    for i,(a,b) in enumerate(zip(primary["poses"],secondary["poses"])):
        pair=(tuple(a["hand"]),tuple(b["hand"]))
        if pair!=previous:
            distance=dist(*pair);previous=pair
        close=distance<=(release_distance if active else contact_distance)
        # Optional approach gate at candidate onset, in coordinate units/sec.
        # A first sample has no velocity evidence; existing active contacts
        # still use release hysteresis rather than a velocity gate.
        if close and not active:
            if min_approach_speed is not None and (previous_distance is None or (previous_distance-distance)*primary["fps"]<min_approach_speed):close=False
            else:start=i
        previous_distance=distance
        if active and not close:close_contact(i)
        active=close
    if active:close_contact(len(primary["poses"]))
    return {"schema_version":1,"fps":primary["fps"],"poses":deepcopy(primary["poses"]),
        "secondary_poses":deepcopy(secondary["poses"]),"contact_events":contacts}

def _check_motion_row_counts(contract,primary_key,secondary_key,max_frames):
    if type(max_frames) is not int or not 2<=max_frames<=100000:raise ValueError("Invalid motion frame limit")
    primary=contract.get(primary_key)
    if not isinstance(primary,list) or not 2<=len(primary)<=max_frames:raise ValueError("Invalid motion frame count")
    if secondary_key in contract:
        secondary=contract[secondary_key]
        if not isinstance(secondary,list) or len(secondary)!=len(primary):raise ValueError("Unsynchronized motion")


def pack_motion_contract(contract,*,max_frames=100000):
    """Lossless compact JSON pose rows (9 coordinates and clamped flag)."""
    from copy import deepcopy
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or any(k in contract for k in ("pose_rows","secondary_rows","format")):
        raise ValueError("Expected expanded motion contract")
    _check_motion_row_counts(contract,"poses","secondary_poses",max_frames)
    result={k:deepcopy(v) for k,v in contract.items() if k not in ("poses","secondary_poses")}
    result["format"]="packed_pose_v1"
    def rows(poses):
        out=[]
        for pose in poses:
            if not isinstance(pose,dict) or set(pose)!={"shoulder","elbow","hand","clamped"} or type(pose["clamped"]) is not bool:
                raise ValueError("Invalid pose fields")
            xyz=[]
            for joint in ("shoulder","elbow","hand"):
                values=tuple(pose[joint]);_validate_xyz(values);xyz.extend(values)
            xyz.append(pose["clamped"]);out.append(xyz)
        return out
    result["pose_rows"]=rows(contract.get("poses"))
    if "secondary_poses" in contract:
        result["secondary_rows"]=rows(contract["secondary_poses"])
    return result

def _decode_packed_pose(row,*,materialize=True):
    if not isinstance(row,list) or len(row)!=10 or type(row[9]) is not bool:raise ValueError("Invalid pose row")
    # Both paths share one scan; only requested rows allocate joint vectors.
    for i in range(9):
        x=row[i]
        if type(x) not in (int,float) or not isfinite(x) or abs(x)>1e6:raise ValueError("Invalid 3D vector")
    if not materialize:return None
    return {"shoulder":row[:3],"elbow":row[3:6],"hand":row[6:9],"clamped":row[9]}


def unpack_render_motion_windows(contract,windows,*,max_frames=100000):
    """Validate all packed rows but expand only requested render windows.

    Returns render-only geometry with None in unrequested slots; not a full
    animation contract. Absolute frame indices remain intact.
    """
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or contract.get("format")!="packed_pose_v1" or "poses" in contract or "secondary_poses" in contract:raise ValueError("Expected packed motion contract")
    _check_motion_row_counts(contract,"pose_rows","secondary_rows",max_frames)
    n=len(contract["pose_rows"])
    from itertools import islice
    windows=list(islice(windows,33))
    if not 1<=len(windows)<=32:raise ValueError("Invalid render motion windows")
    wanted=set()
    for pair in windows:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2 or any(type(v) is not int for v in pair) or not 0<=pair[0]<pair[1]<=n or pair[1]-pair[0]>24:raise ValueError("Invalid render motion window")
        wanted.update(range(*pair))
    result={"schema_version":1,"fps":contract.get("fps")}
    for source,target in (("pose_rows","poses"),("secondary_rows","secondary_poses")):
        if source in contract:
            result[target]=[_decode_packed_pose(row,materialize=i in wanted) for i,row in enumerate(contract[source])]
    return result


def unpack_motion_contract(contract,*,max_frames=100000):
    """Expand packed data without rounding; reject malformed rows."""
    from copy import deepcopy
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or contract.get("format")!="packed_pose_v1" or "poses" in contract or "secondary_poses" in contract:
        raise ValueError("Expected packed motion contract")
    _check_motion_row_counts(contract,"pose_rows","secondary_rows",max_frames)
    result={k:deepcopy(v) for k,v in contract.items() if k not in ("format","pose_rows","secondary_rows")}
    def poses(rows):
        out=[]
        for row in rows:
            out.append(_decode_packed_pose(row))
        return out
    result["poses"]=poses(contract.get("pose_rows"))
    if "secondary_rows" in contract:
        result["secondary_poses"]=poses(contract["secondary_rows"])
    return result

def insert_motion_holds(contract,holds,*,max_frames=100000):
    """Insert extra copies after specified original frame indices, without IK."""
    from copy import deepcopy
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or not isinstance(contract.get("poses"),list) or "hold_ranges" in contract:
        raise ValueError("Expected unmodified expanded motion")
    if type(max_frames) is not int or not 2<=max_frames<=100000:raise ValueError("Invalid hold frame budget")
    n=len(contract["poses"])
    if not isinstance(holds,dict) or not 2<=n<=100000 or any(type(i) is not int or not 0<=i<n or type(k) is not int or k<1 for i,k in holds.items()) or n+sum(holds.values())>max_frames:
        raise ValueError("Invalid hold map or frame budget")
    source=contract.get("secondary_poses")
    if source is not None and (not isinstance(source,list) or len(source)!=n):raise ValueError("Invalid secondary motion")
    events=tuple(contract.get("contact_events",[]))
    event_frames=set()
    for event in events:
        frame=event["frame"]
        if type(frame) is not int or not 0<=frame<=n:raise ValueError("Invalid contact event")
        event_frames.add(frame)
    result={k:deepcopy(v) for k,v in contract.items() if k not in ("poses","secondary_poses","contact_events")}
    result["poses"]=[];result["hold_ranges"]=[]
    def copier(pose):
        # Common JSON pose: independent mutable joint lists, scalar values only.
        # Preserve general deepcopy behavior for custom/aliased metadata.
        if type(pose) is dict and set(pose)=={"shoulder","elbow","hand","clamped"} and type(pose["clamped"]) is bool:
            joints=[pose[j] for j in ("shoulder","elbow","hand")]
            if len({id(j) for j in joints})==3 and all(type(j) is list and len(j)==3 and all(type(x) in (int,float) for x in j) for j in joints):
                return lambda:{"shoulder":joints[0].copy(),"elbow":joints[1].copy(),"hand":joints[2].copy(),"clamped":pose["clamped"]}
        return lambda:deepcopy(pose)
    offsets={}
    if source is not None:result["secondary_poses"]=[]
    for i,pose in enumerate(contract["poses"]):
        start=len(result["poses"]);extra=holds.get(i,0)
        if i in event_frames:offsets[i]=start
        copy_primary=copier(pose)
        copy_secondary=copier(source[i]) if source is not None else None
        for _ in range(extra+1):
            result["poses"].append(copy_primary())
            if copy_secondary is not None:result["secondary_poses"].append(copy_secondary())
        if extra:result["hold_ranges"].append([start,start+extra+1])
    if n in event_frames:offsets[n]=len(result["poses"])
    if "contact_events" in contract:
        result["contact_events"]=[{**event,"frame":offsets[event["frame"]]} for event in events]
    return result


def motion_speed_report(contract,*,max_speed=None,max_idle_pairs=None,max_acceleration=None,max_path_length=None,max_clamped_fraction=None,max_bone_variation=None,max_elbow_speed=None,max_shoulder_speed=None,include_peak_frames=False,max_idle_fraction=None,min_path_length=None,max_jerk=None,hand_max_speed=None):
    """Stream hand speeds in world coordinate units/sec, without per-frame arrays."""
    from math import dist
    if type(include_peak_frames) is not bool:raise ValueError("Invalid peak frame setting")
    if max_speed is not None and (type(max_speed) not in (int,float) or not isfinite(max_speed) or max_speed<0):raise ValueError("Invalid speed limit")
    if max_idle_fraction is not None and (type(max_idle_fraction) not in (int,float) or not isfinite(max_idle_fraction) or not 0<=max_idle_fraction<=1):raise ValueError("Invalid idle fraction limit")
    if max_idle_pairs is not None and (type(max_idle_pairs) is not int or max_idle_pairs<0):raise ValueError("Invalid idle limit")
    joint_limits={j:v for j,v in (("elbow",max_elbow_speed),("shoulder",max_shoulder_speed)) if v is not None}
    for joint,limit in joint_limits.items():
        if type(limit) not in (int,float) or not isfinite(limit) or limit<0:raise ValueError("Invalid "+joint+" speed limit")
    if max_bone_variation is not None and (type(max_bone_variation) not in (int,float) or not isfinite(max_bone_variation) or max_bone_variation<0):raise ValueError("Invalid bone variation limit")
    if max_clamped_fraction is not None and (type(max_clamped_fraction) not in (int,float) or not isfinite(max_clamped_fraction) or not 0<=max_clamped_fraction<=1):raise ValueError("Invalid clamped fraction limit")
    if min_path_length is not None and (type(min_path_length) not in (int,float) or not isfinite(min_path_length) or min_path_length<0):raise ValueError("Invalid minimum path length")
    if max_path_length is not None and (type(max_path_length) not in (int,float) or not isfinite(max_path_length) or max_path_length<0):raise ValueError("Invalid path length limit")
    if min_path_length is not None and max_path_length is not None and min_path_length>max_path_length:raise ValueError("Invalid path length range")
    if max_acceleration is not None and (type(max_acceleration) not in (int,float) or not isfinite(max_acceleration) or max_acceleration<0):raise ValueError("Invalid acceleration limit")
    if max_jerk is not None and (type(max_jerk) not in (int,float) or not isfinite(max_jerk) or max_jerk<0):raise ValueError("Invalid jerk limit")
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60:raise ValueError("Invalid motion contract")
    packed=contract.get("format")=="packed_pose_v1"
    if packed and ("poses" in contract or "secondary_poses" in contract):raise ValueError("Mixed motion formats")
    primary=contract.get("pose_rows" if packed else "poses");secondary=contract.get("secondary_rows" if packed else "secondary_poses");fps=contract["fps"]
    if not isinstance(primary,list) or not 2<=len(primary)<=100000:raise ValueError("Invalid poses")
    if secondary is not None and (not isinstance(secondary,list) or len(secondary)!=len(primary)):raise ValueError("Unsynchronized arms")
    if hand_max_speed is not None:
        names={"primary","secondary"} if secondary is not None else {"primary"}
        if (not isinstance(hand_max_speed,dict) or hand_max_speed.keys()-names or
                any(v is not None and (type(v) not in (int,float) or not isfinite(v) or v<0)
                    for v in hand_max_speed.values())):raise ValueError("Invalid hand speed limits")
    effective=hand_max_speed or {}
    def summarize(poses,speed_limit):
        previous=previous_velocity=None;peak=total=peak_acceleration=0.;over=idle=longest_idle=acceleration_over=clamped=idle_count=0
        joint_stats={j:[None,0.,0,None] for j in joint_limits}
        peak_frame=peak_acceleration_frame=peak_jerk_frame=None
        prior_acceleration=None;peak_jerk=0.;jerk_over=0
        prior_geometry=None;minimum=[float("inf")]*2;maximum=[0.]*2
        need_shoulder=max_bone_variation is not None or "shoulder" in joint_limits
        need_elbow=max_bone_variation is not None or "elbow" in joint_limits
        for index,pose in enumerate(poses):
            if packed:
                _decode_packed_pose(pose,materialize=False)
                hand=tuple(pose[6:9])
                if need_shoulder:shoulder=tuple(pose[:3])
                if need_elbow:elbow=tuple(pose[3:6])
            else:
                if not isinstance(pose,dict) or not isinstance(pose.get("hand"),(list,tuple)):raise ValueError("Invalid hand pose")
                hand=tuple(pose["hand"])
                _validate_xyz(hand)
            for joint,limit in joint_limits.items():
                if packed:point=elbow if joint=="elbow" else shoulder
                else:
                    value=pose.get(joint)
                    if not isinstance(value,(list,tuple)):raise ValueError("Invalid "+joint+" pose")
                    point=tuple(value);_validate_xyz(point)
                state=joint_stats[joint]
                if state[0] is not None and point!=state[0]:
                    speed=dist(state[0],point)*fps
                    if speed>state[1]:state[1]=speed;state[3]=index
                    state[2]+=speed>limit
                state[0]=point
            if max_bone_variation is not None:
                if not packed:
                    if any(not isinstance(pose.get(j),(list,tuple)) for j in ("shoulder","elbow")):raise ValueError("Invalid bone pose")
                    shoulder,elbow=tuple(pose["shoulder"]),tuple(pose["elbow"])
                    _validate_xyz(shoulder);_validate_xyz(elbow)
                geometry=(shoulder,elbow,hand)
                if geometry!=prior_geometry:
                    for i,length in enumerate((dist(shoulder,elbow),dist(elbow,hand))):
                        minimum[i]=min(minimum[i],length);maximum[i]=max(maximum[i],length)
                    prior_geometry=geometry
            if max_clamped_fraction is not None:
                flag=pose[9] if packed else pose.get("clamped")
                if type(flag) is not bool:raise ValueError("Invalid clamped flag")
                clamped+=flag
            if previous is not None:
                if max_acceleration is not None or max_jerk is not None:
                    velocity=tuple((a-b)*fps for a,b in zip(hand,previous))
                    if previous_velocity is not None:
                        if max_acceleration is not None and velocity!=previous_velocity:
                            acceleration=dist(velocity,previous_velocity)*fps
                            if acceleration>peak_acceleration:peak_acceleration=acceleration;peak_acceleration_frame=index
                            acceleration_over+=acceleration>max_acceleration
                        if max_jerk is not None:
                            vector=tuple((a-b)*fps for a,b in zip(velocity,previous_velocity))
                            if prior_acceleration is not None and vector!=prior_acceleration:
                                jerk=dist(vector,prior_acceleration)*fps
                                if jerk>peak_jerk:peak_jerk=jerk;peak_jerk_frame=index
                                jerk_over+=jerk>max_jerk
                            prior_acceleration=vector
                    previous_velocity=velocity
                if previous==hand:
                    idle+=1;idle_count+=1;longest_idle=max(longest_idle,idle)
                else:
                    idle=0;speed=dist(previous,hand)*fps
                    total+=speed
                    if speed>peak:peak=speed;peak_frame=index
                    over+=speed_limit is not None and speed>speed_limit
            previous=hand
        result={"peak_speed":peak,"mean_speed":total/(len(poses)-1),"over_limit_pairs":over,"passed":over==0}
        if max_idle_fraction is not None:
            fraction=idle_count/(len(poses)-1)
            result.update(idle_pairs=idle_count,idle_fraction=fraction,idle_fraction_passed=fraction<=max_idle_fraction)
            result["passed"]=result["passed"] and result["idle_fraction_passed"]
        if max_idle_pairs is not None:
            result.update(longest_idle_pairs=longest_idle,idle_passed=longest_idle<=max_idle_pairs)
            result["passed"]=result["passed"] and result["idle_passed"]
        if max_acceleration is not None:
            result.update(peak_acceleration=peak_acceleration,acceleration_samples=len(poses)-2,
                          over_acceleration_pairs=acceleration_over,acceleration_passed=acceleration_over==0)
            result["passed"]=result["passed"] and result["acceleration_passed"]
        if max_jerk is not None:
            result.update(peak_jerk=peak_jerk,jerk_samples=max(0,len(poses)-3),over_jerk_pairs=jerk_over,jerk_passed=jerk_over==0)
            result["passed"]=result["passed"] and result["jerk_passed"]
        if max_path_length is not None or min_path_length is not None:
            distance=total/fps
            result.update(path_length=distance,path_length_passed=(max_path_length is None or distance<=max_path_length) and (min_path_length is None or distance>=min_path_length))
            result["passed"]=result["passed"] and result["path_length_passed"]
        if max_clamped_fraction is not None:
            fraction=clamped/len(poses)
            result.update(clamped_frames=clamped,clamped_fraction=fraction,clamped_passed=fraction<=max_clamped_fraction)
            result["passed"]=result["passed"] and result["clamped_passed"]
        if max_bone_variation is not None:
            variation=max(b-a for a,b in zip(minimum,maximum))
            result.update(upper_length_range=[minimum[0],maximum[0]],lower_length_range=[minimum[1],maximum[1]],
                          max_bone_variation=variation,bone_variation_passed=variation<=max_bone_variation)
            result["passed"]=result["passed"] and result["bone_variation_passed"]
        for joint,(_,peak_joint,over_joint,peak_joint_frame) in joint_stats.items():
            result.update({"peak_"+joint+"_speed":peak_joint,"over_"+joint+"_speed_pairs":over_joint,joint+"_speed_passed":over_joint==0})
            result["passed"]=result["passed"] and over_joint==0
            if include_peak_frames:result["peak_"+joint+"_speed_frame"]=peak_joint_frame
        if include_peak_frames:
            result["peak_speed_frame"]=peak_frame
            if max_acceleration is not None:result["peak_acceleration_frame"]=peak_acceleration_frame
            if max_jerk is not None:result["peak_jerk_frame"]=peak_jerk_frame
        return result
    hands={"primary":summarize(primary,effective.get("primary",max_speed))}
    if secondary is not None:hands["secondary"]=summarize(secondary,effective.get("secondary",max_speed))
    result={"frames":len(primary),"fps":fps,"max_speed":max_speed,"hands":hands,"passed":all(h["passed"] for h in hands.values())}
    if hand_max_speed is not None:result["hand_max_speed"]={name:effective.get(name,max_speed) for name in hands}
    return result


def motion_hand_speed_peaks(contract,*,min_speed=1.0,min_gap_frames=2,max_events=256,max_frames=100000):
    """Propose non-contact audio cue candidates from local hand speed maxima.

    Frame i denotes arrival at i from i-1. First point of a flat positive
    maximum wins, then first qualifying maximum within each gap. Scan all
    rows even if the event cap is reached; no pose expansion or IK.
    """
    from math import dist
    if (type(min_speed) not in (int,float) or not isfinite(min_speed) or min_speed<=0
            or type(min_gap_frames) is not int or not 1<=min_gap_frames<=100000
            or type(max_events) is not int or not 1<=max_events<=10000):raise ValueError("Invalid peak settings")
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60:raise ValueError("Invalid motion contract")
    packed=contract.get("format")=="packed_pose_v1"
    if "secondary_rows" in contract or "secondary_poses" in contract or (packed and "poses" in contract) or (not packed and ("format" in contract or "pose_rows" in contract)):raise ValueError("Expected single-arm motion")
    primary="pose_rows" if packed else "poses"
    _check_motion_row_counts(contract,primary,"secondary_rows" if packed else "secondary_poses",max_frames)
    rows=contract[primary];fps=contract["fps"];events=[];previous_hand=None
    left=0.;middle=0.;last=-min_gap_frames
    def consider(frame,speed,left,right):
        nonlocal last
        if speed>=min_speed and speed>left and speed>=right and frame-last>=min_gap_frames and len(events)<max_events:
            events.append({"frame":frame,"speed":speed});last=frame
    for i,row in enumerate(rows):
        if packed:
            _decode_packed_pose(row,materialize=False);hand=tuple(row[6:9])
        else:
            if not isinstance(row,dict) or set(row)!={"shoulder","elbow","hand","clamped"} or type(row["clamped"]) is not bool:raise ValueError("Invalid pose")
            for joint in ("shoulder","elbow","hand"):
                if not isinstance(row[joint],(tuple,list)):raise ValueError("Invalid pose joint")
                _validate_xyz(row[joint])
            hand=tuple(row["hand"])
        if previous_hand is not None:
            right=dist(previous_hand,hand)*fps
            if i>=2:consider(i-1,middle,left,right)
            left,middle=middle,right
        previous_hand=hand
    consider(len(rows)-1,middle,left,0.)
    return {"fps":fps,"frames":len(rows),"peaks":events}


def motion_dual_hand_speed_peaks(contract,*,min_speed=1.0,min_gap_frames=2,max_events=256,max_frames=100000):
    """Report each arm's speed peaks independently with shared frame indices.

    Only the outer contract wrappers are allocated; never expand packed rows.
    Results are candidates for effects, not evidence of physical contact.
    """
    if not isinstance(contract,dict) or contract.get("schema_version")!=1:raise ValueError("Invalid motion contract")
    packed=contract.get("format")=="packed_pose_v1"
    if packed and ("poses" in contract or "secondary_poses" in contract) or not packed and any(k in contract for k in ("format","pose_rows","secondary_rows")):raise ValueError("Mixed motion formats")
    primary,secondary=("pose_rows","secondary_rows") if packed else ("poses","secondary_poses")
    _check_motion_row_counts(contract,primary,secondary,max_frames)
    if secondary not in contract:raise ValueError("Expected two arms")
    base={"schema_version":1,"fps":contract.get("fps")}
    if packed:base["format"]="packed_pose_v1"
    settings=dict(min_speed=min_speed,min_gap_frames=min_gap_frames,max_events=max_events,max_frames=max_frames)
    a=motion_hand_speed_peaks(dict(base,**{primary:contract[primary]}),**settings)
    b=motion_hand_speed_peaks(dict(base,**{primary:contract[secondary]}),**settings)
    return {"fps":a["fps"],"frames":a["frames"],"primary_peaks":a["peaks"],"secondary_peaks":b["peaks"]}


def plan_motion_effect_cues(contract,*,reference_speed=20.,duration_frames=3,fade_in_frames=1,fade_out_frames=1,source_id="motion_effect",min_speed=1.,min_gap_frames=2,max_events=64,pan_extent=None,timing_offset_frames=0,source_by_hand=None):
    """Convert single/dual-arm speed maxima to bounded relative-gain cue intents.

    Omit candidates without room for a full cue; no stretching or generating
    audio. Optional signed timing offset moves cue windows, not peak identity or pan. Gain is integer thousandths, saturated at unity. Optional pan uses world X at the peak, not camera projection. Not contact detection.
    """
    if type(reference_speed) not in (int,float) or not isfinite(reference_speed) or reference_speed<=0 or type(duration_frames) is not int or not 1<=duration_frames<=24 or any(type(v) is not int or v<0 for v in (fade_in_frames,fade_out_frames)) or fade_in_frames+fade_out_frames>duration_frames or not isinstance(source_id,str) or not 1<=len(source_id)<=128 or type(max_events) is not int or not 1<=max_events<=64:raise ValueError("Invalid motion cue settings")
    if type(timing_offset_frames) is not int or not -24<=timing_offset_frames<=24:raise ValueError("Invalid cue timing offset")
    if pan_extent is not None and (type(pan_extent) not in (int,float) or not isfinite(pan_extent) or pan_extent<=0):raise ValueError("Invalid pan extent")
    if not isinstance(contract,dict):raise ValueError("Invalid motion contract")
    dual=any(k in contract for k in ("secondary_rows","secondary_poses"))
    if source_by_hand is not None and (not isinstance(source_by_hand,dict) or
        source_by_hand.keys()-({"primary","secondary"} if dual else {"primary"}) or
        any(not isinstance(v,str) or not 1<=len(v)<=128 for v in source_by_hand.values())):
        raise ValueError("Invalid hand cue source")
    sources=source_by_hand or {}
    settings=dict(min_speed=min_speed,min_gap_frames=min_gap_frames,max_events=max_events)
    if dual:
        r=motion_dual_hand_speed_peaks(contract,**settings);groups=(("primary",r["primary_peaks"]),("secondary",r["secondary_peaks"]))
    else:
        r=motion_hand_speed_peaks(contract,**settings);groups=(("primary",r["peaks"]),)
    events=[]
    for arm,peaks in groups:
        for peak in peaks:
            peak_frame=peak["frame"];a=peak_frame+timing_offset_frames;b=a+duration_frames
            if a<0 or b>r["frames"]:continue
            # Test saturation before division, also for very small reference speed.
            gain=1000 if peak["speed"]>=reference_speed else int(1000*(peak["speed"]/reference_speed)+.5)
            if not gain:continue
            event={"id":f"{arm}-{peak_frame}","source_id":sources.get(arm,source_id),"start_frame":a,"end_frame_exclusive":b,"gain_milli":gain,"fade_in_frames":fade_in_frames,"fade_out_frames":fade_out_frames}
            if pan_extent is not None:
                packed=contract.get("format")=="packed_pose_v1"
                key=("pose_rows" if arm=="primary" else "secondary_rows") if packed else ("poses" if arm=="primary" else "secondary_poses")
                row=contract[key][peak_frame];x=row[6] if packed else row["hand"][0]
                magnitude=1000 if abs(x)>=pan_extent else int(1000*abs(x)/pan_extent+.5)
                event["pan_milli"]=magnitude if x>=0 else -magnitude
            events.append(event)
    events.sort(key=lambda e:(e["start_frame"],e["id"]))
    return {"fps":r["fps"],"frames":r["frames"],"events":events[:max_events]}


def _segmented_motion_parts(contract,windows,*,selected_indices=None):
    """Yield bounded contiguous scene row slices, without geometry expansion."""
    from itertools import islice
    if not isinstance(contract,dict) or contract.get("schema_version")!=1:raise ValueError("Invalid segmented motion")
    packed=contract.get("format")=="packed_pose_v1"
    if packed and any(k in contract for k in ("poses","secondary_poses")) or not packed and any(k in contract for k in ("format","pose_rows","secondary_rows")):raise ValueError("Mixed motion formats")
    pk,sk=("pose_rows","secondary_rows") if packed else ("poses","secondary_poses")
    _check_motion_row_counts(contract,pk,sk,100000)
    n=len(contract[pk]);rows=list(islice(windows,33));cursor=0
    if not 1<=len(rows)<=32:raise ValueError("Invalid scene window count")
    for index,window in enumerate(rows):
        if not isinstance(window,(tuple,list)) or len(window)!=2 or any(type(x) is not int for x in window):raise ValueError("Invalid scene window")
        a,b=window
        if a!=cursor or not a+2<=b<=n:raise ValueError("Scene windows must cover timeline in order")
        cursor=b
        if selected_indices is not None and index not in selected_indices:
            yield a,b,None
            continue
        part={"schema_version":1,"fps":contract.get("fps"),pk:contract[pk][a:b]}
        if packed:part["format"]="packed_pose_v1"
        if sk in contract:part[sk]=contract[sk][a:b]
        yield a,b,part
    if cursor!=n:raise ValueError("Scene windows must cover timeline in order")


def plan_segmented_motion_effect_cues(contract,windows,*,max_events=64,scene_cue_settings=None,**settings):
    """Plan cues independently within contiguous scene windows."""
    if type(max_events) is not int or not 1<=max_events<=64:raise ValueError("Invalid segmented motion")
    valid={"reference_speed","duration_frames","fade_in_frames","fade_out_frames","source_id","min_speed","min_gap_frames","pan_extent","timing_offset_frames","source_by_hand"}
    if scene_cue_settings is not None and (not isinstance(scene_cue_settings,dict) or len(scene_cue_settings)>32 or
        any(type(k) is not int or k<0 or not isinstance(v,dict) or v.keys()-valid for k,v in scene_cue_settings.items())):
        raise ValueError("Invalid scene cue settings")
    overrides=scene_cue_settings or {};seen=set()
    events=[];n=count=0
    for a,b,part in _segmented_motion_parts(contract,windows):
        seen.add(a);effective={**settings,**overrides.get(a,{})}
        n=b;count+=1;r=plan_motion_effect_cues(part,max_events=max_events,**effective)
        for event in r["events"]:
            if len(events)>=max_events:break
            event["id"]=f"scene-{a}-{event['id']}"
            event["start_frame"]+=a;event["end_frame_exclusive"]+=a
            events.append(event)
    if overrides.keys()-seen:raise ValueError("Unknown scene cue start frame")
    return {"fps":contract["fps"],"frames":n,"events":events,"scene_windows":count}


def segmented_motion_speed_report(contract,windows,*,scene_limits=None,**limits):
    """Run motion quality per scene, with optional limits keyed by start frame.

    Scene overrides replace individual default limits; no artificial velocity
    is measured across a deliberate cut and each scene is scanned only once.
    """
    if scene_limits is not None and (not isinstance(scene_limits,dict) or len(scene_limits)>32 or any(type(k) is not int or k<0 or not isinstance(v,dict) for k,v in scene_limits.items())):raise ValueError("Invalid scene limit mapping")
    overrides=scene_limits or {};seen=set();reports=[]
    for a,b,part in _segmented_motion_parts(contract,windows):
        seen.add(a);effective={**limits,**overrides.get(a,{})}
        report=motion_speed_report(part,**effective)
        row={"start_frame":a,"end_frame_exclusive":b,"motion":report}
        if effective.get("include_peak_frames",False):
            row["timeline_peak_frames"]={
                hand:{key:None if value is None else a+value for key,value in metrics.items()
                      if key.startswith("peak_") and key.endswith("_frame")}
                for hand,metrics in report["hands"].items()}
        reports.append(row)
    if overrides.keys()-seen:raise ValueError("Unknown scene limit start frame")
    return {"frames":reports[-1]["end_frame_exclusive"],"fps":contract["fps"],"scenes":reports,"passed":all(r["motion"]["passed"] for r in reports)}



def segmented_hand_contacts(contract,windows,*,radius=.12,max_events=64,include_normal=False):
    """Continuous world-space two-hand sphere entries, excluding scene cuts.

    Linear interpolation between frames, not rigid-body collision response.
    Reads packed rows directly; initial overlap in each scene is an entry.
    """
    if type(include_normal) is not bool:raise ValueError("Invalid contact normal option")
    if type(radius) not in (int,float) or not isfinite(radius) or not 0<radius<=1e4 or type(max_events) is not int or not 1<=max_events<=64:
        raise ValueError("Invalid contact budget")
    events=[];scanned=0;total=0
    def hand(row,packed):
        if packed:
            _decode_packed_pose(row,materialize=False);return row[6:9]
        if not isinstance(row,dict) or not isinstance(row.get("hand"),(list,tuple)):raise ValueError("Invalid contact pose")
        _validate_xyz(row["hand"]);return row["hand"]
    for first,last,part in _segmented_motion_parts(contract,windows):
        packed=part.get("format")=="packed_pose_v1"
        pk,sk=("pose_rows","secondary_rows") if packed else ("poses","secondary_poses")
        if sk not in part:raise ValueError("Dual motion required")
        if type(part["fps"]) is not int or not 24<=part["fps"]<=60:raise ValueError("Invalid motion FPS")
        previous=None;inside=False;total=last
        for i,(ra,rb) in enumerate(zip(part[pk],part[sk])):
            a,b=hand(ra,packed),hand(rb,packed);r=_sub(a,b);now=_dot(r,r)<=radius*radius;fraction=None
            if previous is None:
                if now:fraction=0.
            else:
                scanned+=1
                if not inside:
                    pa,pb,pr=previous;v=_sub(r,pr);aa=_dot(v,v);bb=_dot(pr,v);cc=_dot(pr,pr)-radius*radius
                    disc=bb*bb-aa*cc
                    if aa>0 and bb<0 and disc>=0:
                        t=cc/(-bb+sqrt(disc))
                        if 0<=t<=1:fraction=t
            if fraction is not None and len(events)<max_events:
                if previous is None:point=_scale(_add(a,b),.5);frame=float(first+i);impact_speed=0.;delta=r
                else:
                    ca=_add(pa,_scale(_sub(a,pa),fraction));cb=_add(pb,_scale(_sub(b,pb),fraction))
                    point=_scale(_add(ca,cb),.5);frame=first+i-1+fraction
                    # Closing speed along the separation normal at first contact.
                    delta=_sub(ca,cb);normal_length=sqrt(_dot(delta,delta))
                    impact_speed=max(0.,-_dot(v,delta)*part["fps"]/normal_length) if normal_length>0 else 0.
                event={"scene_start_frame":first,"scene_end_frame_exclusive":last,"frame":frame,"time_seconds":frame/part["fps"],"position":list(point),"impact_speed":impact_speed}
                if include_normal:
                    # From secondary toward primary at impact; coincident
                    # initial overlap has no defined direction (omit normal).
                    normal=_unit(delta)
                    if normal is not None:event["normal"]=list(normal)
                events.append(event)
            previous=(a,b,r);inside=now
    return {"schema_version":1,"fps":contract["fps"],"frames":total,"checked_pairs":scanned,"events":events}

def plan_segmented_contact_effects(contract,windows,*,radius=.12,max_events=64,duration_frames=3,
                                   source_id="contact_effect",gain_milli=1000,pan_extent=None,reference_impact_speed=None,include_vfx_envelope=False,include_contact_normal=False):
    """Translate a single swept contact scan into scene-bounded audio/VFX intents.

    The audio events match story audio cue schema; VFX retain fractional contact
    frame and world-space center. No synthesized sound or collision force.
    """
    if (type(include_contact_normal) is not bool or type(include_vfx_envelope) is not bool or type(duration_frames) is not int or not 1<=duration_frames<=24 or
        not isinstance(source_id,str) or not 1<=len(source_id)<=128 or
        type(gain_milli) is not int or not 0<=gain_milli<=2000 or
        (pan_extent is not None and (type(pan_extent) not in (int,float) or not isfinite(pan_extent) or pan_extent<=0)) or
        (reference_impact_speed is not None and (type(reference_impact_speed) not in (int,float) or not isfinite(reference_impact_speed) or reference_impact_speed<=0))):
        raise ValueError("Invalid contact effect options")
    contacts=segmented_hand_contacts(contract,windows,radius=radius,max_events=max_events,include_normal=include_contact_normal)
    audio=[];vfx=[]
    for i,event in enumerate(contacts["events"]):
        start=int(event["frame"]+.5)
        end=min(start+duration_frames,event["scene_end_frame_exclusive"])
        if end<=start:continue
        eid=f"contact-{i}"
        audio.append({"id":eid,"source_id":source_id,"start_frame":start,"end_frame_exclusive":end,"gain_milli":gain_milli})
        if pan_extent is not None:
            audio[-1]["pan_milli"]=round(1000*max(-1,min(1,event["position"][0]/pan_extent)))
        vfx.append({"id":eid,"start_frame":start,"end_frame_exclusive":end,"contact_frame":event["frame"],"position":event["position"],"effect":"contact_flash"})
        if "normal" in event:vfx[-1]["normal"]=event["normal"]
        if reference_impact_speed is not None:
            intensity=round(1000*min(1,event["impact_speed"]/reference_impact_speed))
            vfx[-1].update(intensity_milli=intensity,impact_speed=event["impact_speed"])
            audio[-1]["gain_milli"]=(gain_milli*intensity+500)//1000
        if include_vfx_envelope:
            strength=vfx[-1].get("intensity_milli",1000)
            # Half-open interval: last key is inside the scene. One-frame
            # flashes retain their peak; longer effects decay to zero.
            keys=[{"frame":start,"intensity_milli":strength}]
            if end-start>1:keys.append({"frame":end-1,"intensity_milli":0})
            vfx[-1]["intensity_keys"]=keys
    return {"schema_version":1,"fps":contacts["fps"],"frames":contacts["frames"],"checked_pairs":contacts["checked_pairs"],"audio_events":audio,"vfx_events":vfx}


def sample_contact_particle_window(plan,start_frame,end_frame_exclusive,*,particles_per_event=8,speed=3.,gravity=9.81,max_particles=512,speed_variation=0.,world_transform=None,gravity_axis="z",gravity_space="local",launch_drag=0.,max_particle_life_frames=None,max_window_frames=24,adaptive_particle_count=False,floor_z=None,floor_restitution=.25,floor_friction=0.,floor_bounces=1):
    """Sample original contact sparks for a bounded half-open render window.

    Validate events and calculate stable golden-angle directions once per
    window, not once per frame or active event. Frame-local rows are identical
    to single-frame sampling; world coordinates, opacity and cut safety remain.
    An optional event normal reflects launch directions into its hemisphere
    before gravity and the optional world transform. World-space gravity
    applies acceleration after the axis/scale transform; local is the legacy default.
    Optional launch_drag damps initial launch velocity (inverse seconds); gravity is unchanged.
    Optional floor_z enables a single analytic rebound followed by rest on a
    Z-up floor (world-space gravity for transformed assets, no launch drag).
    floor_friction reduces tangential velocity only after first contact;
    zero preserves ballistic X/Y, one stops sliding. Opt-in floor_bounces
    permits up to eight analytic rebounds and applies friction at each impact.
    The default one-impact result remains unchanged.
    max_particle_life_frames optionally shortens each effect and its fade.
    Opt-in adaptive_particle_count scales density with authored intensity,
    selecting evenly spaced stable particle IDs within the full direction set.
    Explicit max_window_frames up to 96 allows a long job while keeping the
    prior absolute output cap of 49152 particle rows.
    """
    if (not isinstance(plan,dict) or type(plan.get("schema_version")) is not int or plan["schema_version"]!=1 or
        type(plan.get("fps")) is not int or not 24<=plan["fps"]<=60 or type(plan.get("frames")) is not int or
        type(start_frame) is not int or type(end_frame_exclusive) is not int or
        not 0<=start_frame<end_frame_exclusive<=plan["frames"] or type(max_window_frames) is not int or not 1<=max_window_frames<=96 or end_frame_exclusive-start_frame>max_window_frames or
        type(particles_per_event) is not int or not 1<=particles_per_event<=32 or
        type(max_particles) is not int or not 1<=max_particles<=2048 or
        any(type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1000 for x in (speed,gravity))):
        raise ValueError("Invalid contact particle sampling settings")
    if type(adaptive_particle_count) is not bool:raise ValueError("Invalid adaptive particle count setting")
    if type(speed_variation) not in (int,float) or not isfinite(speed_variation) or not 0<=speed_variation<=1 or gravity_axis not in ("x","y","z"):
        raise ValueError("Invalid particle trajectory settings")
    if max_particle_life_frames is not None and (type(max_particle_life_frames) is not int or not 1<=max_particle_life_frames<=24):raise ValueError("Invalid particle lifetime")
    if type(launch_drag) not in (int,float) or not isfinite(launch_drag) or not 0<=launch_drag<=100:raise ValueError("Invalid launch drag")
    if gravity_space not in ("local","world"):raise ValueError("Invalid gravity space")
    if type(floor_restitution) not in (int,float) or not isfinite(floor_restitution) or not 0<=floor_restitution<=1:raise ValueError("Invalid floor restitution")
    if type(floor_friction) not in (int,float) or not isfinite(floor_friction) or not 0<=floor_friction<=1 or (floor_friction and floor_z is None):raise ValueError("Invalid floor friction")
    if type(floor_bounces) is not int or not 1<=floor_bounces<=8 or (floor_bounces!=1 and floor_z is None):raise ValueError("Invalid particle floor bounce count")
    if floor_z is not None and (type(floor_z) not in (int,float) or not isfinite(floor_z) or abs(floor_z)>1000000 or gravity_axis!="z" or (world_transform is not None and gravity_space!="world") or launch_drag!=0):raise ValueError("Invalid particle floor policy")
    gravity_index=("x","y","z").index(gravity_axis)
    transform=None
    if world_transform is not None:
        if (not isinstance(world_transform,dict) or set(world_transform)!={"schema_version","axis_map","scale","translation"} or
            type(world_transform["schema_version"]) is not int or world_transform["schema_version"]!=1 or
            not isinstance(world_transform["axis_map"],(tuple,list)) or len(world_transform["axis_map"])!=3 or
            any(axis not in ("x","y","z","-x","-y","-z") for axis in world_transform["axis_map"]) or
            {axis[-1] for axis in world_transform["axis_map"]}!={"x","y","z"} or
            type(world_transform["scale"]) not in (int,float) or not isfinite(world_transform["scale"]) or not 0<world_transform["scale"]<=1000 or
            not isinstance(world_transform["translation"],(tuple,list))):
            raise ValueError("Invalid particle world transform")
        _validate_xyz(world_transform["translation"])
        axes=[(("x","y","z").index(axis[-1]),(-1 if axis[0]=="-" else 1)*world_transform["scale"]) for axis in world_transform["axis_map"]]
        transform=(axes,world_transform["translation"])
    floor_axis,floor_scale,floor_translation=(transform[0][2][0],transform[0][2][1],transform[1][2]) if transform is not None else (2,1.,0.)
    events=plan.get("vfx_events")
    if not isinstance(events,list) or len(events)>64:raise ValueError("Invalid contact particle events")
    fps=plan["fps"];seen=set();active=[]
    for e in events:
        if not isinstance(e,dict) or not isinstance(e.get("id"),str) or not 1<=len(e["id"])<=128 or e["id"] in seen:
            raise ValueError("Invalid contact particle event identity")
        seen.add(e["id"])
        a,b=e.get("start_frame"),e.get("end_frame_exclusive")
        strength=e.get("intensity_milli",1000);pos=e.get("position")
        if (type(a) is not int or type(b) is not int or not 0<=a<b<=plan["frames"] or b-a>24 or
            type(strength) is not int or not 0<=strength<=1000 or not isinstance(pos,(list,tuple))):
            raise ValueError("Invalid contact particle event")
        _validate_xyz(pos)
        if floor_z is not None and pos[floor_axis]*floor_scale+floor_translation<floor_z:raise ValueError("Particle starts below floor")
        normal=None
        if "normal" in e:
            if not isinstance(e["normal"],(list,tuple)):raise ValueError("Invalid contact particle normal")
            normal=_unit(_vec(e["normal"]))
            if normal is None:raise ValueError("Invalid contact particle normal")
        if max_particle_life_frames is not None:b=min(b,a+max_particle_life_frames)
        if strength and a<end_frame_exclusive and b>start_frame:active.append((e["id"],a,b,strength,pos,normal))
    directions=[]
    if active:
        angle_step=pi*(3-sqrt(5))
        for i in range(particles_per_event):
            z=1-2*(i+.5)/particles_per_event;r=sqrt(max(0.,1-z*z));angle=i*angle_step
            # Deterministic per-particle speed spread, no RNG or per-frame work.
            spread=1+speed_variation*(2*((i*.6180339887498949)%1)-1)
            directions.append((r*cos(angle)*spread,r*sin(angle)*spread,z*spread))
    # Reflect inward directions about the contact plane; cache one oriented
    # direction list per distinct normal in the entire window.
    oriented={None:directions}
    for *_,normal in active:
        if normal not in oriented:
            oriented[normal]=[]
            for delta in directions:
                dot=_dot(delta,normal)
                oriented[normal].append(_sub(delta,_scale(normal,2*dot)) if dot<0 else delta)
    # Index event intervals once, preserving original order even when they
    # overlap. Sparse windows avoid scanning all active events each frame.
    buckets=[[] for _ in range(end_frame_exclusive-start_frame)]
    for event in active:
        for frame in range(max(start_frame,event[1]),min(end_frame_exclusive,event[2])):
            buckets[frame-start_frame].append(event)
    samples=[];total_rows=0;index_sets={};floor_hits={}
    for frame,events_here in enumerate(buckets,start_frame):
        rows=[]
        for eid,a,b,strength,pos,normal in events_here:
            opacity=strength if b-a==1 else (strength*(b-1-frame)+(b-a-1)//2)//(b-a-1)
            if not opacity:continue
            count=max(1,(particles_per_event*strength+999)//1000) if adaptive_particle_count else particles_per_event
            if len(rows)+count>max_particles or total_rows+count>49152:raise ValueError("Contact particle budget exceeded")
            total_rows+=count
            if count not in index_sets:index_sets[count]=tuple(i*particles_per_event//count for i in range(count))
            t=(frame-a)/fps;velocity_radius=speed*strength/1000
            travel=velocity_radius*(t if launch_drag*t<1e-8 else -expm1(-launch_drag*t)/launch_drag);fall=.5*gravity*t*t
            for i in index_sets[count]:
                delta=oriented[normal][i]
                point=[pos[k]+travel*delta[k] for k in range(3)]
                if gravity_space=="local":point[gravity_index]-=fall
                if transform is not None:
                    axes,translation=transform
                    point=[point[k]*scale+translation[j] for j,(k,scale) in enumerate(axes)]
                    if gravity_space=="local":_validate_xyz(point)
                if gravity_space=="world":
                    point[gravity_index]-=fall
                    _validate_xyz(point)
                if floor_z is not None:
                    key=(eid,i)
                    if key not in floor_hits:
                        vz=velocity_radius*delta[floor_axis]*floor_scale;height=pos[floor_axis]*floor_scale+floor_translation-floor_z
                        if gravity:
                            root=sqrt(vz*vz+2*gravity*height)
                            hit=(2*height/(root-vz) if vz<0 else (vz+root)/gravity)
                            rebound=floor_restitution*root
                        elif vz<0:hit=height/-vz;rebound=-floor_restitution*vz
                        else:hit=float("inf");rebound=0.
                        # Precompute finite impact segments once per particle.
                        # Each entry holds absolute time, vertical speed, the
                        # integrated tangential travel time, and velocity factor.
                        segments=[(hit,rebound,hit,1-floor_friction)]
                        for _ in range(floor_bounces-1):
                            if not gravity or rebound<=1e-12:break
                            dt=2*rebound/gravity
                            hit+=dt
                            integral=segments[-1][2]+segments[-1][3]*dt
                            rebound*=floor_restitution
                            segments.append((hit,rebound,integral,segments[-1][3]*(1-floor_friction)))
                        floor_hits[key]=segments
                    segments=floor_hits[key]
                    hit,rebound,integral,factor=segments[0]
                    if t>=hit:
                        for next_hit in segments[1:]:
                            if t<next_hit[0]:break
                            hit,rebound,integral,factor=next_hit
                        elapsed=t-hit;point[2]=floor_z+max(0.,rebound*elapsed-.5*gravity*elapsed*elapsed)
                        if floor_friction:
                            # Integrate piecewise tangential damping, without
                            # accumulating error between independent windows.
                            effective_travel=velocity_radius*(integral+factor*elapsed)
                            for j in range(2):
                                k,scale=transform[0][j] if transform is not None else (j,1.)
                                point[j]=(pos[k]+effective_travel*delta[k])*scale+(transform[1][j] if transform is not None else 0.)
                    else:point[2]=max(floor_z,point[2])
                rows.append({"event_id":eid,"particle":i,"position":point,"opacity_milli":opacity})
        samples.append({"schema_version":1,"frame":frame,"fps":fps,"particles":rows})
    return {"schema_version":1,"fps":fps,"start_frame":start_frame,"end_frame_exclusive":end_frame_exclusive,"particle_frames":samples}


def sample_contact_particles(plan,frame,*,particles_per_event=8,speed=3.,gravity=9.81,max_particles=512,speed_variation=0.,world_transform=None,gravity_axis="z",gravity_space="local",launch_drag=0.,max_particle_life_frames=None,adaptive_particle_count=False,floor_z=None,floor_restitution=.25,floor_friction=0.,floor_bounces=1):
    """Sample one frame through the same window sampler."""
    if type(frame) is not int:raise ValueError("Invalid contact particle sampling settings")
    return sample_contact_particle_window(plan,frame,frame+1,particles_per_event=particles_per_event,
        speed=speed,gravity=gravity,max_particles=max_particles,speed_variation=speed_variation,world_transform=world_transform,gravity_axis=gravity_axis,gravity_space=gravity_space,launch_drag=launch_drag,max_particle_life_frames=max_particle_life_frames,adaptive_particle_count=adaptive_particle_count,floor_z=floor_z,floor_restitution=floor_restitution,floor_friction=floor_friction,floor_bounces=floor_bounces)["particle_frames"][0]


def summarize_contact_particle_bounds(window,*,padding=0.,include_peak_opacity=False,include_opacity_envelopes=False,max_window_frames=24):
    """Bound visible sampled particles in world coordinates for camera planning.

    One streaming pass, no lists of copied coordinates. A caller chooses
    padding for the actual spark mesh radius; this is a point-cloud bound.
    Optional peak opacity lets camera planning use a tighter sphere radius.
    Four optional opacity envelopes bound mixed radii in the same pass.
    """
    if (type(include_opacity_envelopes) is not bool or type(include_peak_opacity) is not bool or type(padding) not in (int,float) or not isfinite(padding) or not 0<=padding<=10000 or
        not isinstance(window,dict) or type(window.get("schema_version")) is not int or window["schema_version"]!=1 or
        type(window.get("fps")) is not int or not 24<=window["fps"]<=60):
        raise ValueError("Invalid particle bounds request")
    a,b=window.get("start_frame"),window.get("end_frame_exclusive");rows=window.get("particle_frames")
    if (type(a) is not int or type(b) is not int or not 0<=a<b or type(max_window_frames) is not int or not 1<=max_window_frames<=96 or b-a>max_window_frames or not isinstance(rows,list) or len(rows)!=b-a):
        raise ValueError("Invalid particle bounds window")
    lo=hi=None;visible=0;active_frames=0;peak=0;bands={};total_rows=0
    for i,row in enumerate(rows):
        if (not isinstance(row,dict) or type(row.get("schema_version")) is not int or row["schema_version"]!=1 or
            type(row.get("frame")) is not int or row["frame"]!=a+i or type(row.get("fps")) is not int or row["fps"]!=window["fps"] or
            not isinstance(row.get("particles"),list) or len(row["particles"])>2048):
            raise ValueError("Invalid particle bounds frame")
        total_rows+=len(row["particles"])
        if total_rows>49152:raise ValueError("Contact particle bounds budget exceeded")
        active=False
        for p in row["particles"]:
            if (not isinstance(p,dict) or not isinstance(p.get("position"),(list,tuple)) or
                type(p.get("opacity_milli")) is not int or not 0<=p["opacity_milli"]<=1000):
                raise ValueError("Invalid particle bounds row")
            xyz=p["position"];_validate_xyz(xyz)
            if not p["opacity_milli"]:continue
            if lo is None:lo=list(xyz);hi=list(xyz)
            else:
                for axis,v in enumerate(xyz):
                    if v<lo[axis]:lo[axis]=v
                    if v>hi[axis]:hi[axis]=v
            visible+=1;active=True
            if include_peak_opacity or include_opacity_envelopes:peak=max(peak,p["opacity_milli"])
            if include_opacity_envelopes:
                opacity=p["opacity_milli"];band=(opacity-1)//250
                if band not in bands:bands[band]={"band":band,"bounds":[list(xyz),list(xyz)],"peak_opacity_milli":opacity,"visible_particle_rows":1}
                else:
                    entry=bands[band];band_lo,band_hi=entry["bounds"]
                    for k,v in enumerate(xyz):band_lo[k]=min(band_lo[k],v);band_hi[k]=max(band_hi[k],v)
                    entry["peak_opacity_milli"]=max(entry["peak_opacity_milli"],opacity);entry["visible_particle_rows"]+=1
        active_frames+=active
    bounds=None if lo is None else [[v-padding for v in lo],[v+padding for v in hi]]
    result={"schema_version":1,"bounds":bounds,"visible_particle_rows":visible,"active_frames":active_frames}
    if include_peak_opacity or include_opacity_envelopes:result["peak_opacity_milli"]=peak
    if include_opacity_envelopes:
        for entry in bands.values():
            a,b=entry["bounds"];entry["bounds"]=[[v-padding for v in a],[v+padding for v in b]]
        result["opacity_envelopes"]=[bands[k] for k in sorted(bands)]
    return result


def merge_particle_camera_bounds(base_bounds,reports,*,spark_radius_fraction=None,tight_spark_bounds=False,use_opacity_envelopes=False,max_window_frames=24):
    """Union verified particle point bounds with a character box in O(windows).

    Separate windows may overlap: returned counts are sums, not unique frames.
    No particle positions are retained or scanned a second time. Optional
    spark fraction conservatively covers spheres scaled by the final span.
    Tight mode solves the final-span inequalities and expands only the
    particle box, not character-only edges. Opacity mode uses up to four
    merged boxes (legacy reports conservatively use their peak band).
    """
    def box(value):
        if not isinstance(value,(list,tuple)) or len(value)!=2 or any(not isinstance(row,(list,tuple)) for row in value):
            raise ValueError("Invalid camera bounds box")
        for row in value:_validate_xyz(row)
        if any(a>b for a,b in zip(*value)):raise ValueError("Invalid camera bounds box")
        return [list(row) for row in value]
    if spark_radius_fraction is not None and (type(spark_radius_fraction) not in (int,float) or not isfinite(spark_radius_fraction) or not 0<=spark_radius_fraction<=.2):raise ValueError("Invalid spark radius fraction")
    if type(tight_spark_bounds) is not bool or (tight_spark_bounds and spark_radius_fraction is None):raise ValueError("Tight spark bounds require a radius fraction")
    if type(use_opacity_envelopes) is not bool or (use_opacity_envelopes and not tight_spark_bounds):raise ValueError("Opacity envelopes require tight spark bounds")
    if type(max_window_frames) is not int or not 1<=max_window_frames<=96:raise ValueError("Invalid particle camera window limit")
    lo,hi=box(base_bounds);pmin=pmax=None;bands={}
    def add_band(band,a,b,opacity):
        if band not in bands:bands[band]=[a.copy(),b.copy(),opacity]
        else:
            x,y,o=bands[band]
            for k in range(3):x[k]=min(x[k],a[k]);y[k]=max(y[k],b[k])
            bands[band][2]=max(o,opacity)
    if not isinstance(reports,(list,tuple)) or not 1<=len(reports)<=1024:raise ValueError("Invalid particle bounds reports")
    total=active=peak=0
    for r in reports:
        if (not isinstance(r,dict) or type(r.get("schema_version")) is not int or r["schema_version"]!=1 or
            type(r.get("visible_particle_rows")) is not int or not 0<=r["visible_particle_rows"]<=24*2048 or
            type(r.get("active_frames")) is not int or not 0<=r["active_frames"]<=max_window_frames or
            r["active_frames"]>r["visible_particle_rows"] or (r["visible_particle_rows"]==0)!=(r["active_frames"]==0) or
            (r.get("bounds") is None)!=(r["visible_particle_rows"]==0)):
            raise ValueError("Invalid particle bounds report")
        opacity=r.get("peak_opacity_milli",1000 if r["visible_particle_rows"] else 0)
        if type(opacity) is not int or not 0<=opacity<=1000 or (opacity==0)!=(r["visible_particle_rows"]==0):raise ValueError("Invalid particle peak opacity")
        peak=max(peak,opacity)
        if r["bounds"] is not None:
            a,b=box(r["bounds"])
            if use_opacity_envelopes:
                rows=r.get("opacity_envelopes")
                if rows is None:add_band((opacity-1)//250,a,b,opacity)
                else:
                    if not isinstance(rows,list) or not 1<=len(rows)<=4:raise ValueError("Invalid particle opacity envelopes")
                    local=[];seen=set();count=0
                    for row in rows:
                        if not isinstance(row,dict) or set(row)!={"band","bounds","peak_opacity_milli","visible_particle_rows"}:raise ValueError("Invalid particle opacity envelope")
                        band=row["band"];maximum=row["peak_opacity_milli"];n=row["visible_particle_rows"]
                        if type(band) is not int or not 0<=band<4 or band in seen or type(maximum) is not int or not band*250<maximum<=(band+1)*250 or type(n) is not int or n<1:raise ValueError("Invalid particle opacity envelope")
                        x,y=box(row["bounds"]);seen.add(band);count+=n;local.append((band,x,y,maximum))
                    if count!=r["visible_particle_rows"] or max(v[3] for v in local)!=opacity or [min(v[1][k] for v in local) for k in range(3)]!=a or [max(v[2][k] for v in local) for k in range(3)]!=b:raise ValueError("Inconsistent particle opacity envelopes")
                    for band,x,y,maximum in local:add_band(band,x,y,maximum)
            elif tight_spark_bounds:
                if pmin is None:pmin,pmax=a,b
                else:
                    for k in range(3):pmin[k]=min(pmin[k],a[k]);pmax[k]=max(pmax[k],b[k])
            else:
                for k in range(3):lo[k]=min(lo[k],a[k]);hi[k]=max(hi[k],b[k])
        elif use_opacity_envelopes and r.get("opacity_envelopes",[])!=[]:raise ValueError("Invalid empty particle opacity envelopes")
        total+=r["visible_particle_rows"];active+=r["active_frames"]
    span=max(b-a for a,b in zip(lo,hi));pad=0.
    if spark_radius_fraction is not None and total:
        effective=spark_radius_fraction*sqrt(peak/1000)
        if use_opacity_envelopes:
            boxes=[(lo,hi,0.)]+[(a,b,spark_radius_fraction*sqrt(o/1000)) for a,b,o in bands.values()]
            span=max((b[k]-a[k])/(1-f-g) for a,_,f in boxes for _,b,g in boxes for k in range(3))
            pad=span*effective
            lo=[min(a[k]-f*span for a,_,f in boxes) for k in range(3)];hi=[max(b[k]+f*span for _,b,f in boxes) for k in range(3)]
        elif tight_spark_bounds:
            # All four possible edge combinations constrain the final span.
            span=max(max(b-a,(q-p)/(1-2*effective),(q-a)/(1-effective),(b-p)/(1-effective)) for a,b,p,q in zip(lo,hi,pmin,pmax))
            pad=span*effective
            lo=[min(a,p-pad) for a,p in zip(lo,pmin)];hi=[max(b,q+pad) for b,q in zip(hi,pmax)]
        else:
            pad=span*effective/(1-2*effective)
            lo=[v-pad for v in lo];hi=[v+pad for v in hi]
        _validate_xyz(lo);_validate_xyz(hi)
    if not 0<max(b-a for a,b in zip(lo,hi))<=1e5:raise ValueError("Invalid merged camera span")
    result={"schema_version":1,"camera_bounds":[lo,hi],"visible_particle_rows":total,"active_frames_sum":active,"windows":len(reports)}
    if spark_radius_fraction is not None:result["spark_radius_padding"]=pad
    if use_opacity_envelopes:result["opacity_envelope_count"]=len(bands)
    return result


def plan_shot_particle_camera_bounds(base_bounds_by_shot,windows,*,spark_radius_fraction=.04,max_window_frames=24,motion_pose_bounds=None):
    """Plan one immutable framing box for each contiguous shot, indexed by job.

    Windows contain shot_id, start_frame, end_frame_exclusive and an existing
    particle_report. Camera boxes are stored once; contiguous jobs reference
    them by index. Optional job character_bounds are unioned with the baseline
    before computing final-span particle radii. Cut to a different shot to
    permit different framing. An optional complete pose-bound report from
    summarize_motion_job_pose_bounds is aligned by exact job frame boundaries;
    evaluated skin boxes and pose guides are conservatively unioned.
    """
    if not isinstance(base_bounds_by_shot,dict) or not base_bounds_by_shot or not isinstance(windows,(list,tuple)) or not 1<=len(windows)<=1024:
        raise ValueError("Invalid shot particle plan")
    if type(max_window_frames) is not int or not 1<=max_window_frames<=96:raise ValueError("Invalid shot particle frame limit")
    pose_jobs=None
    if motion_pose_bounds is not None:
        if (not isinstance(motion_pose_bounds,dict) or type(motion_pose_bounds.get("schema_version")) is not int or motion_pose_bounds["schema_version"]!=1 or
            not isinstance(motion_pose_bounds.get("jobs"),list) or len(motion_pose_bounds["jobs"])!=len(windows)):
            raise ValueError("Invalid shot pose report coverage")
        pose_jobs=motion_pose_bounds["jobs"]
    shots=[];jobs=[];seen=set();cursor=0;current=None;reports=[];character_box=None
    def bounds_box(value):
        if not isinstance(value,(list,tuple)) or len(value)!=2 or any(not isinstance(row,(list,tuple)) for row in value):raise ValueError("Invalid shot character bounds")
        for row in value:_validate_xyz(row)
        if any(a>b for a,b in zip(*value)):raise ValueError("Invalid shot character bounds")
        return [list(row) for row in value]
    def finish():
        merged=merge_particle_camera_bounds(character_box,reports,spark_radius_fraction=spark_radius_fraction,tight_spark_bounds=True,use_opacity_envelopes=True,max_window_frames=max_window_frames)
        shots[-1].update(merged);shots[-1]["end_frame_exclusive"]=cursor
    for index,row in enumerate(windows):
        if not isinstance(row,dict) or not {"shot_id","start_frame","end_frame_exclusive","particle_report"}<=set(row) or set(row)-{"shot_id","start_frame","end_frame_exclusive","particle_report","character_bounds"}:
            raise ValueError("Invalid shot particle window")
        sid,a,b,r=(row[k] for k in ("shot_id","start_frame","end_frame_exclusive","particle_report"))
        if not isinstance(sid,str) or not 1<=len(sid)<=128 or sid not in base_bounds_by_shot or type(a) is not int or type(b) is not int or a!=cursor or not 1<=b-a<=max_window_frames or b>24576 or not isinstance(r,dict) or type(r.get("active_frames")) is not int or not 0<=r["active_frames"]<=b-a:
            raise ValueError("Invalid shot particle window bounds")
        if sid!=current:
            if sid in seen:raise ValueError("Noncontiguous shot particle windows")
            if current is not None:finish()
            seen.add(sid);current=sid;reports=[];character_box=bounds_box(base_bounds_by_shot[sid])
            shots.append({"shot_id":sid,"start_frame":a})
        if "character_bounds" in row:
            aabb=bounds_box(row["character_bounds"])
            character_box=[[min(x,y) for x,y in zip(character_box[0],aabb[0])],[max(x,y) for x,y in zip(character_box[1],aabb[1])]]
        if pose_jobs is not None:
            pose=pose_jobs[index]
            if (not isinstance(pose,dict) or set(pose)!={"start_frame","end_frame_exclusive","character_bounds"} or
                type(pose["start_frame"]) is not int or type(pose["end_frame_exclusive"]) is not int or
                (pose["start_frame"],pose["end_frame_exclusive"])!=(a,b)):
                raise ValueError("Invalid shot pose report coverage")
            aabb=bounds_box(pose["character_bounds"])
            character_box=[[min(x,y) for x,y in zip(character_box[0],aabb[0])],[max(x,y) for x,y in zip(character_box[1],aabb[1])]]
        reports.append(r);jobs.append({"shot_index":len(shots)-1,"start_frame":a,"end_frame_exclusive":b});cursor=b
    finish()
    if seen!=set(base_bounds_by_shot):raise ValueError("Unused shot camera bounds")
    return {"schema_version":1,"frames":cursor,"shots":shots,"jobs":jobs}


def summarize_motion_job_pose_bounds(contract,windows,*,padding=0.,evaluated_bounds=None,selected_job_indices=None,max_window_frames=24):
    """Compute per-job shoulder/elbow/hand AABBs in one pose-row scan.

    Packed rows are validated without expanding joint dictionaries. Windows
    must cover the timeline contiguously; bounds describe motion guides, not
    evaluated skin geometry. Include a conservative character box separately.
    Selected jobs retain absolute frame bounds; the complete timeline is
    checked structurally but unselected pose payloads are not certified or
    sliced. Explicit max_window_frames up to 96 retains the prior total
    pose-bound timeline capacity (768 frames).
    """
    if type(padding) not in (int,float) or not isfinite(padding) or not 0<=padding<=100:raise ValueError("Invalid pose bounds padding")
    if not isinstance(contract,dict) or type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60:raise ValueError("Invalid pose bounds FPS")
    if evaluated_bounds is not None and (not isinstance(evaluated_bounds,(list,tuple)) or not 1<=len(evaluated_bounds)<=32):raise ValueError("Invalid evaluated pose bounds")
    if selected_job_indices is not None and (not isinstance(selected_job_indices,(list,tuple)) or not 1<=len(selected_job_indices)<=32 or any(type(i) is not int or not 0<=i<32 for i in selected_job_indices) or len(set(selected_job_indices))!=len(selected_job_indices)):raise ValueError("Invalid selected pose bounds jobs")
    if type(max_window_frames) is not int or not 1<=max_window_frames<=96:raise ValueError("Invalid pose bounds frame limit")
    selected=None if selected_job_indices is None else set(selected_job_indices)
    results=[];checked=0;total_jobs=0
    for index,(start,end,part) in enumerate(_segmented_motion_parts(contract,windows,selected_indices=selected)):
        total_jobs+=1
        if end-start>max_window_frames or end>768:raise ValueError("Pose bounds job frame limit exceeded")
        if selected is not None and index not in selected:continue
        lo=[float("inf")]*3;hi=[-float("inf")]*3
        packed=part.get("format")=="packed_pose_v1"
        for key in (("pose_rows","secondary_rows") if packed else ("poses","secondary_poses")):
            for row in part.get(key,[]):
                if packed:
                    _decode_packed_pose(row,materialize=False)
                    for k in range(9):
                        i=k%3;v=row[k];lo[i]=min(lo[i],v);hi[i]=max(hi[i],v)
                    checked+=1;continue
                else:
                    if not isinstance(row,dict) or set(row)!={"shoulder","elbow","hand","clamped"} or type(row["clamped"]) is not bool:raise ValueError("Invalid pose fields")
                    points=(row[j] for j in ("shoulder","elbow","hand"))
                for point in points:
                    if not isinstance(point,(list,tuple)):raise ValueError("Invalid 3D vector")
                    _validate_xyz(point)
                    for i,v in enumerate(point):lo[i]=min(lo[i],v);hi[i]=max(hi[i],v)
                checked+=1
        box=[[v-padding for v in lo],[v+padding for v in hi]]
        for row in box:_validate_xyz(row)
        if evaluated_bounds is not None:
            if index>=len(evaluated_bounds):raise ValueError("Invalid evaluated pose bounds coverage")
            row=evaluated_bounds[index]
            if not isinstance(row,dict) or set(row)!={"start_frame","end_frame_exclusive","evaluated_pose_bounds"} or type(row["start_frame"]) is not int or type(row["end_frame_exclusive"]) is not int or (row["start_frame"],row["end_frame_exclusive"])!=(start,end):raise ValueError("Invalid evaluated pose bounds coverage")
            bounds=row["evaluated_pose_bounds"]
            if not isinstance(bounds,(list,tuple)) or len(bounds)!=2 or any(not isinstance(v,(list,tuple)) for v in bounds):raise ValueError("Invalid evaluated pose bounds")
            for v in bounds:_validate_xyz(v)
            if any(a>b for a,b in zip(*bounds)):raise ValueError("Invalid evaluated pose bounds")
            box=[[min(a,b) for a,b in zip(box[0],bounds[0])],[max(a,b) for a,b in zip(box[1],bounds[1])]]
        results.append({"start_frame":start,"end_frame_exclusive":end,"character_bounds":box})
    if evaluated_bounds is not None and total_jobs!=len(evaluated_bounds):raise ValueError("Invalid evaluated pose bounds coverage")
    if selected is not None and max(selected)>=total_jobs:raise ValueError("Invalid selected pose bounds jobs")
    result={"schema_version":1,"jobs":results,"pose_rows_checked":checked}
    if selected is not None:result["selected_job_indices"]=sorted(selected)
    return result
