"""Camera choreography for the existing original sparring scene."""
from .action_scene import sparring_frame
from .camera import camera_view
from .composite import supersampled,grade
from .cel import cel_shade
from math import sin,pi

def cinematic_frame(t,width=640,height=360,scale=2):
    phase=t%2
    pulse=sin(pi*min(1,phase/1.3))**2
    frame=supersampled(lambda w,h:sparring_frame(t,w,h),width,height,scale)
    frame=camera_view(frame,width,height,1+.12*pulse,.5,.55)
    return grade(cel_shade(frame,levels=16,outline=.12))
