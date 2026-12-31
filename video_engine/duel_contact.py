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
    strength: float = 0.0

    @property
    def kind(self):
        return "heavy" if self.strength>=.65 else "glancing"

@dataclass(frozen=True)
class DuelPattern:
    """Caller-authored reusable two-second reach pattern.

    End state must equal the initial state for looping. Custom lean and guard
    control the upper body and fist geometry; named presets retain legacy poses.
    """
    beats: tuple[Beat,...]
    def __post_init__(self):
        beats=tuple(self.beats)
        object.__setattr__(self,"beats",beats)
        if not 2<=len(beats)<=64 or any(not isinstance(b,Beat) for b in beats):
            raise ValueError("Expected 2–64 choreography beats")
        for b in beats:
            if not all(isfinite(v) for v in (b.time,b.reach,b.lean,b.guard)) or not (0<=b.reach<=70 and -1<=b.lean<=1 and 0<=b.guard<=1):
                raise ValueError("Invalid choreography beat range")
        if beats[0].time!=0 or beats[-1].time!=2 or any(a.time>=b.time for a,b in zip(beats,beats[1:])):
            raise ValueError("Expected strictly increasing beats from 0 to 2 seconds")
        if (beats[0].reach,beats[0].lean,beats[0].guard)!=(beats[-1].reach,beats[-1].lean,beats[-1].guard):
            raise ValueError("Loop endpoint state mismatch")

@dataclass(frozen=True)
class RootBeat:
    """Independent horizontal root displacement in 640px reference units."""
    time: float
    left: float
    right: float

@dataclass(frozen=True)
class DuelPair:
    """Independent immutable left/right choreography on the same two-second clock."""
    left: DuelPattern
    right: DuelPattern
    root_beats: tuple[RootBeat,...] = ()
    plant_feet: bool = False
    root_damping: float = 0.
    def __post_init__(self):
        if not isinstance(self.left,DuelPattern) or not isinstance(self.right,DuelPattern):
            raise ValueError("Expected two custom duel patterns")
        if type(self.plant_feet) is not bool:raise ValueError("Invalid foot-plant option")
        if type(self.root_damping) not in (int,float) or not isfinite(self.root_damping) or not 0<=self.root_damping<=.8 or (self.root_damping and not self.plant_feet):raise ValueError("Invalid root damping")
        beats=tuple(self.root_beats);object.__setattr__(self,"root_beats",beats)
        if beats:
            if not 2<=len(beats)<=64 or any(not isinstance(b,RootBeat) or not all(isfinite(v) for v in (b.time,b.left,b.right)) or max(abs(b.left),abs(b.right))>60 for b in beats):
                raise ValueError("Invalid root movement beats")
            if beats[0].time!=0 or beats[-1].time!=2 or any(a.time>=b.time for a,b in zip(beats,beats[1:])) or (beats[0].left,beats[0].right)!=(beats[-1].left,beats[-1].right):
                raise ValueError("Root movement must loop over two seconds")

# Original scripted patterns share a two-second cycle. The contact detector
# and renderer both consume the same beat sequence.
_PATTERNS={
 "classic":(Beat(0,25,0,1),Beat(.4,20,0,1),Beat(.65,60,0,0),Beat(1.3,25,0,1),Beat(2,25,0,1)),
 "quick":(Beat(0,25,0,1),Beat(.22,20,0,1),Beat(.48,62,0,0),Beat(.85,25,0,1),
          Beat(1.05,20,0,1),Beat(1.35,61,0,0),Beat(1.72,25,0,1),Beat(2,25,0,1)),
 "charged":(Beat(0,25,0,1),Beat(.72,18,0,1),Beat(1.03,66,0,0),Beat(1.55,25,0,1),Beat(2,25,0,1))
}
def duel_styles():
    return tuple(_PATTERNS)

def duel_pose_controls(t,style):
    if isinstance(style,DuelPattern):
        b=sample_beats(style.beats,t%2)
        return {"lean":b.lean,"guard":b.guard}
    return {"lean":0.,"guard":0.}

def duel_pose_states(t,style):
    """Return left/right (reach, control dictionary) used by render and collision."""
    phase=t%2
    if isinstance(style,DuelPair):
        a=sample_beats(style.left.beats,phase);b=sample_beats(style.right.beats,phase)
        return ((a.reach,{"lean":a.lean,"guard":a.guard}),(b.reach,{"lean":b.lean,"guard":b.guard}))
    if isinstance(style,DuelPattern):beats=style.beats
    else:
        if style not in _PATTERNS:raise ValueError("Unknown duel style")
        beats=_PATTERNS[style]
    beat=sample_beats(beats,phase);controls=duel_pose_controls(t,style)
    return ((beat.reach,controls),(beat.reach,controls))

def duel_layout(t,width,height,*,style="classic"):
    if not isfinite(t) or min(width,height)<=0:raise ValueError("Invalid duel layout")
    s=min(width/640,height/360)
    phase=t%2
    (left,_),(right,_)=duel_pose_states(t,style)
    reach=(left+right)/2
    gap=(125-(reach-25)*2.2)*s
    return phase,s,gap,reach

def _raw_duel_roots(t,width,height,*,style="classic"):
    """Shared root positions for render and collision; constrain center spacing.

    Screen-space offsets are not a full foot-plant or articulated collision solver.
    Existing root trajectories are unchanged without explicit root beats.
    """
    phase,s,gap,_=duel_layout(t,width,height,style=style)
    x0,x1=width/2-gap,width/2+gap
    if isinstance(style,DuelPair) and style.root_beats:
        for a,b in zip(style.root_beats,style.root_beats[1:]):
            if phase<=b.time:
                u=(phase-a.time)/(b.time-a.time);u=u*u*(3-2*u)
                x0+=s*(a.left+(b.left-a.left)*u);x1+=s*(a.right+(b.right-a.right)*u)
                break
        lo,hi=32*s,width-32*s;spacing=52*s
        middle=max(lo+spacing/2,min(hi-spacing/2,(x0+x1)/2))
        half=max(spacing/2,min((x1-x0)/2,middle-lo,hi-middle))
        x0,x1=middle-half,middle+half
    return x0,x1

@lru_cache(maxsize=32)
def _closest_roots(width,height,style):
    # Reference root anchor at sampled closest approach; deterministic and cached.
    return min((_raw_duel_roots(i/120,width,height,style=style) for i in range(240)),key=lambda pair:pair[1]-pair[0])

def duel_roots(t,width,height,*,style="classic"):
    """Share optional root-excursion damping across render and hit detection.

    Blend toward the sampled closest-approach stance while retaining positive
    spacing. Opt-in only; changes choreography/contact timing, not true IK locking.
    """
    x0,x1=_raw_duel_roots(t,width,height,style=style)
    if isinstance(style,DuelPair) and style.root_damping:
        a,b=_closest_roots(width,height,style);d=style.root_damping
        x0=x0+(a-x0)*d;x1=x1+(b-x1)*d
    return x0,x1

def contact_at(t,width,height,ik=False,*,style="classic"):
    phase,s,gap,reach=duel_layout(t,width,height,style=style)
    (left,lc),(right,rc)=duel_pose_states(t,style)
    x0,x1=duel_roots(t,width,height,style=style)
    a=fighter_fist_center(x0,height*.83,phase,s,1,left,ik,**lc)
    b=fighter_fist_center(x1,height*.83,phase+.6,s,-1,right,ik,**rc)
    if hypot(a[0]-b[0],a[1]-b[1])>14*s:return None
    return Contact(phase,(a[0]+b[0])/2,(a[1]+b[1])/2)

@lru_cache(maxsize=32)
def first_contact(width,height,ik=False,samples_per_second=120,*,style="classic"):
    """Sample one scripted two-second cycle, returning first overlap candidate."""
    if type(samples_per_second) is not int or not 1<=samples_per_second<=1000:
        raise ValueError("Invalid sample rate")
    for i in range(2*samples_per_second):
        result=contact_at(i/samples_per_second,width,height,ik,style=style)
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

def fist_pair_at(t,width,height,ik=False,*,style="classic"):
    phase,s,gap,reach=duel_layout(t,width,height,style=style)
    (left,lc),(right,rc)=duel_pose_states(t,style)
    x0,x1=duel_roots(t,width,height,style=style)
    a=fighter_fist_center(x0,height*.83,phase,s,1,left,ik,**lc)
    b=fighter_fist_center(x1,height*.83,phase+.6,s,-1,right,ik,**rc)
    return a,b,14*s

def contact_entries(samples,radius):
    """Return entry events, ignoring continued overlap; detect tunneled crossings.

    Samples are (time, center_a, center_b) in strictly increasing time order.
    Motion between samples is linear; no physics or collision response is implied.
    """
    if not isfinite(radius) or radius<=0:raise ValueError("Invalid radius")
    result=[];previous=None
    for t,a,b in samples:
        if not isfinite(t) or t<0 or len(a)!=2 or len(b)!=2 or not all(isfinite(v) for v in (*a,*b)):
            raise ValueError("Invalid contact sample")
        inside=hypot(a[0]-b[0],a[1]-b[1])<=radius
        if previous is None:
            if inside:result.append(Contact(t,(a[0]+b[0])/2,(a[1]+b[1])/2))
        else:
            pt,pa,pb,was_inside=previous
            if t<=pt:raise ValueError("Contact times must increase")
            if not was_inside:
                f=swept_circle_contact(pa,pb,a,b,radius)
                if f is not None:
                    x=(pa[0]+pb[0]+f*(a[0]-pa[0]+b[0]-pb[0]))/2
                    y=(pa[1]+pb[1]+f*(a[1]-pa[1]+b[1]-pb[1]))/2
                    # Closing motion along the contact normal, normalized by
                    # contact radius and time, is scale-invariant. This is a
                    # stylized effect control, not force or injury prediction.
                    rx=(pa[0]-pb[0])+f*((a[0]-b[0])-(pa[0]-pb[0]))
                    ry=(pa[1]-pb[1])+f*((a[1]-b[1])-(pa[1]-pb[1]))
                    vx=((a[0]-b[0])-(pa[0]-pb[0]))/(t-pt)
                    vy=((a[1]-b[1])-(pa[1]-pb[1]))/(t-pt)
                    normal=hypot(rx,ry)
                    closing=max(0.,-(rx*vx+ry*vy)/normal) if normal else 0.
                    strength=min(1.,closing/(radius*20.))
                    result.append(Contact(pt+f*(t-pt),x,y,strength))
        previous=t,a,b,inside
    return tuple(result)

@lru_cache(maxsize=32)
def duel_contacts(width,height,ik=False,samples_per_second=120,*,style="classic"):
    """All overlap entries within a single scripted cycle."""
    if type(samples_per_second) is not int or not 1<=samples_per_second<=1000:
        raise ValueError("Invalid sample rate")
    _,_,radius=fist_pair_at(0,width,height,ik,style=style)
    def samples():
        for i in range(2*samples_per_second):
            t=i/samples_per_second
            a,b,_=fist_pair_at(t,width,height,ik,style=style)
            yield t,a,b
    return contact_entries(samples(),radius)

@lru_cache(maxsize=32)
def first_swept_contact(width,height,ik=False,samples_per_second=120,*,style="classic"):
    events=duel_contacts(width,height,ik,samples_per_second,style=style)
    return events[0] if events else None
