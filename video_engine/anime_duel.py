"""Integrated original stylized duel with background and timed impact."""
from .anime_fighter import anime_fighter
from .anime_background import night_background
from .choreography import Beat,sample_beats
from .impact_timing import impact_envelope
from .spotlight import spotlight
from .action import impact
from .composite import supersampled
from .camera import camera_view

def duel_frame(t,width=640,height=360):
    def draw(w,h):
        im=night_background(w,h,t)
        s=min(w/640,h/360)
        phase=t%2
        beat=sample_beats([Beat(0,25,0,1),Beat(.4,20,0,1),Beat(.65,60,0,0),Beat(1.3,25,0,1),Beat(2,25,0,1)],phase)
        gap=(125-(beat.reach-25)*2.2)*s
        im=anime_fighter(im,w/2-gap,h*.83,s,1,beat.reach,(45,125,210))
        im=anime_fighter(im,w/2+gap,h*.83,s,-1,beat.reach,(210,75,55))
        strength=impact_envelope(phase,.65)
        if .55<=phase<=.9:
            im=impact(im,w/2,h*.63,(phase-.55)/.35,80*s)
        return spotlight(im,(w/2,h*.63),100*s,strength=strength*.5)
    frame=supersampled(draw,width,height,2)
    return camera_view(frame,width,height,1+.06*impact_envelope(t%2,.65))
