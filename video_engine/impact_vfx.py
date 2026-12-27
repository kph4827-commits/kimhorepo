"""Seeded, time-indexed impact overlay for original animated combat scenes."""
from dataclasses import dataclass
from math import cos, sin, tau, isfinite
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
        layer = Image.new("RGBA",base.size)
        draw = ImageDraw.Draw(layer)
        draw.ellipse((x-r,y-r,x+r,y+r),outline=(255,218,115,round(230*fade)),
                     width=max(1,round(5*(1-p))))
        rng = random.Random(event.seed)
        for _ in range(event.sparks):
            a = rng.uniform(0,tau)
            speed = rng.uniform(.6,1.4)*event.radius
            distance = speed*(.15+p)
            end = (x+cos(a)*distance,y+sin(a)*distance+event.radius*.24*p*p)
            start = (x+cos(a)*max(0,distance-event.radius*.18),
                     y+sin(a)*max(0,distance-event.radius*.18)+event.radius*.24*p*p)
            draw.line((start,end),fill=(255,151,70,round(255*fade)),
                      width=rng.randint(1,3))
        base = Image.alpha_composite(base,layer)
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
