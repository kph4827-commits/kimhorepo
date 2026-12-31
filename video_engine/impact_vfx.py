"""Seeded, time-indexed impact overlay for original animated combat scenes."""
from dataclasses import dataclass
from functools import lru_cache
from math import cos, sin, tau, isfinite, floor, ceil
import random
from PIL import Image, ImageDraw


@dataclass(frozen=True)
class Impact:
    time: float
    x: float
    y: float
    radius: float = 70
    duration: float = .32
    seed: int = 0
    sparks: int = 18

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.time,self.x,self.y,self.radius,self.duration)):
            raise ValueError("Non-finite impact")
        if self.time < 0 or self.radius <= 0 or self.duration <= 0:
            raise ValueError("Invalid impact timing or radius")
        if type(self.sparks) is not int or not 0 <= self.sparks <= 128:
            raise ValueError("Invalid spark count")


def _impact_roi(event, size):
    # Conservative envelope includes ballistic displacement, gravity and stroke.
    extent=1.85*event.radius+4
    if not isfinite(extent):
        return (0,0,*size)
    box=(floor(event.x-extent),floor(event.y-extent),
         ceil(event.x+extent)+1,ceil(event.y+extent)+1)
    if 0<=box[0]<box[2]<=size[0] and 0<=box[1]<box[3]<=size[1]:
        return box
    # Keep legacy full-frame rasterization for effects crossing an edge.
    return (0,0,*size)


def _spark_parameters(seed,count):
    rng=random.Random(seed)
    rows=[]
    for _ in range(count):
        a=rng.uniform(0,tau)
        speed=rng.uniform(.6,1.4)
        rows.append((cos(a),sin(a),speed,rng.randint(1,3)))
    return tuple(rows)

# Bounded reuse for ordinary integer seeds; other legacy Random seed types
# (including unhashable bytearray) retain uncached behavior.
_cached_spark_parameters=lru_cache(maxsize=64)(_spark_parameters)


def impact_overlay(frame, t, events):
    """Composite active rings and ballistic sparks; deterministic at any t."""
    if not isfinite(t):
        raise ValueError("Invalid timestamp")
    base = frame.convert("RGBA")
    for event in events:
        dt = t - event.time
        if dt < 0 or dt >= event.duration:
            continue
        p = dt/event.duration
        fade = (1-p)**2
        r = event.radius*(.12+.88*p)
        x,y = event.x,event.y
        left,top,right,bottom = _impact_roi(event,base.size)
        layer = Image.new("RGBA",(right-left,bottom-top))
        draw = ImageDraw.Draw(layer)
        def local(pt):
            return (int(pt[0])-left,int(pt[1])-top)
        draw.ellipse((local((x-r,y-r)),local((x+r,y+r))),outline=(255,218,115,round(230*fade)),
                     width=max(1,round(5*(1-p))))
        params=(_cached_spark_parameters if type(event.seed) is int else _spark_parameters)(event.seed,event.sparks)
        for ca,sa,magnitude,stroke in params:
            speed = magnitude*event.radius
            distance = speed*(.15+p)
            end = (x+ca*distance,y+sa*distance+event.radius*.24*p*p)
            start = (x+ca*max(0,distance-event.radius*.18),
                     y+sa*max(0,distance-event.radius*.18)+event.radius*.24*p*p)
            draw.line((local(start),local(end)),fill=(255,151,70,round(255*fade)),
                      width=stroke)
        base.alpha_composite(layer,dest=(left,top))
    return base


def duel_impact_events(seconds, width, height, seed=0):
    """Generate an on-screen VFX track at the original duel's .65 s beat.

    The track is resolution-scaled and is shared with export audio timing.
    """
    if not isfinite(seconds) or not 0 < seconds <= 60:
        raise ValueError("Invalid duel duration")
    if any(type(v) is not int or v < 1 for v in (width,height)) or type(seed) is not int:
        raise ValueError("Invalid resolution or seed")
    scale=min(width/640,height/360)
    return tuple(Impact(i*2+.65,width*.5,height*.63,70*scale,.32,seed+i)
                 for i in range(int(seconds/2)+1) if i*2+.65<seconds)
