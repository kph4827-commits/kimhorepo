"""Deterministic action-animation effects."""
import math
from PIL import Image, ImageDraw

def impact(frame,x,y,progress,radius=100):
    p=max(0,min(1,float(progress)))
    out=frame.convert("RGBA")
    layer=Image.new("RGBA",out.size)
    d=ImageDraw.Draw(layer)
    r=max(1,radius*p)
    alpha=round(220*(1-p))
    d.ellipse((x-r,y-r,x+r,y+r),outline=(255,235,160,alpha),width=max(1,round(8*(1-p))))
    for i in range(12):
        a=i*math.tau/12
        d.line((x+math.cos(a)*r*.8,y+math.sin(a)*r*.8,x+math.cos(a)*r*1.5,y+math.sin(a)*r*1.5),fill=(255,255,220,alpha),width=2)
    return Image.alpha_composite(out,layer)

def shake_offset(t,amplitude=12,decay=5,frequency=24):
    t=max(0,float(t))
    a=amplitude*math.exp(-max(0,decay)*t)
    return (a*math.sin(t*frequency*math.tau),a*math.sin(t*frequency*math.tau*.73))
