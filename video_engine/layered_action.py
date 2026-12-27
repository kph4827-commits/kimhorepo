"""Original layered action scene using reusable fighters and night scenery."""
from PIL import ImageDraw
from .anime_background import night_background
from .action_scene import fighter
from .action import impact
from .choreography import Beat,sample_beats
from .composite import supersampled
from .spotlight import spotlight

def layered_action(t,width=640,height=360):
    im=night_background(width,height,t)
    d=ImageDraw.Draw(im)
    s=min(width/640,height/360);ground=height*.77
    phase=t%2
    beat=sample_beats([Beat(0,25,0,1),Beat(.4,20,-1,1),Beat(.65,48,1,0),Beat(1.2,25,0,1),Beat(2,25,0,1)],phase)
    gap=(110-(beat.reach-25)*3)*s
    for direction,color in [(1,(75,180,255,255)),(-1,(255,120,90,255))]:
        x=width/2-direction*gap
        d.ellipse((x-28*s,ground+15*s,x+28*s,ground+25*s),fill=(12,18,32,255))
        fighter(d,x,ground,s,color,direction,beat.reach)
    if .55<=phase<=.9:
        im=impact(im,width/2,ground-48*s,(phase-.55)/.35,80*s)
        im=spotlight(im,(width/2,ground-48*s),100*s,strength=.4)
    return im

def render_layered(t,width=640,height=360):
    return supersampled(lambda w,h:layered_action(t,w,h),width,height,2)
