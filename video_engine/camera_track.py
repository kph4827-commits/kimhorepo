"""Keyframed normalized pan and zoom, compatible with camera_view."""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite
from .camera import camera_view
from .timing import smoothstep

@dataclass(frozen=True)
class CameraKey:
    time: float
    zoom: float=1.
    pan_x: float=.5
    pan_y: float=.5

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.time,self.zoom,self.pan_x,self.pan_y)):
            raise ValueError("Non-finite camera key")
        if self.time<0 or self.zoom<1 or not 0<=self.pan_x<=1 or not 0<=self.pan_y<=1:
            raise ValueError("Invalid camera key")

class CameraTrack:
    def __init__(self,keys):
        self.keys=tuple(keys)
        if not self.keys or any(not isinstance(k,CameraKey) for k in self.keys):
            raise ValueError("Expected camera keys")
        self.times=tuple(k.time for k in self.keys)
        if any(a>=b for a,b in zip(self.times,self.times[1:])):
            raise ValueError("Camera key times must strictly increase")

    def sample(self,t):
        if not isfinite(t) or t<0:
            raise ValueError("Invalid camera time")
        i=bisect_right(self.times,t)
        if i==0: return self.keys[0]
        if i==len(self.keys): return self.keys[-1]
        a,b=self.keys[i-1:i+1]
        f=smoothstep((t-a.time)/(b.time-a.time))
        return CameraKey(t,*(x+(y-x)*f for x,y in
                         zip((a.zoom,a.pan_x,a.pan_y),(b.zoom,b.pan_x,b.pan_y))))

    def render(self,frame,width,height,t):
        k=self.sample(t)
        return camera_view(frame,width,height,k.zoom,k.pan_x,k.pan_y)
