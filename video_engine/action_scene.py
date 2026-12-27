"""Original procedural two-character sparring scene."""
from PIL import Image,ImageDraw
from .action import impact
from .easing import ease
import math

def fighter(draw,x,y,scale,color,direction,reach):
    def p(a,b):return (x+a*scale*direction,y+b*scale)
    def line(points,width=7):draw.line([p(*v) for v in points],fill=color,width=max(1,round(width*scale)),joint="curve")
    r=12*scale
    draw.ellipse((x-r,y-72*scale-r,x+r,y-72*scale+r),fill=color)
    line([(0,-58),(0,-20)])
    line([(0,-49),(15,-40),(reach,-48)])
    line([(0,-48),(-15,-35),(-22,-50)])
    line([(0,-20),(17,0),(25,20)])
    line([(0,-20),(-15,0),(-25,20)])

def sparring_frame(t,width=640,height=360):
    im=Image.new("RGBA",(width,height),(20,28,48,255))
    d=ImageDraw.Draw(im)
    s=min(width/640,height/360)
    ground=height*.77
    d.rectangle((0,ground+20*s,width,height),fill=(35,45,65,255))
    phase=t%2
    p=ease(min(1,phase/.65),"smooth") if phase<.65 else 1-ease(min(1,(phase-.65)/.65),"smooth")
    gap=(110-72*p)*s
    fighter(d,width/2-gap,ground,s,(75,180,255,255),1,25+20*p)
    fighter(d,width/2+gap,ground,s,(255,120,90,255),-1,25+20*p)
    if .55<=phase<=.9:
        im=impact(im,width/2,ground-48*s,(phase-.55)/.35,80*s)
    return im
