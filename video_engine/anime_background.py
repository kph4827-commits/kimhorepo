"""Procedural layered night landscape with deterministic parallax."""
from PIL import Image,ImageDraw
import random,math

def night_background(width,height,t=0,seed=42):
    if min(width,height)<2:raise ValueError("Invalid dimensions")
    im=Image.new("RGBA",(width,height));d=ImageDraw.Draw(im)
    for y in range(height):
        p=y/(height-1)
        d.line((0,y,width,y),fill=(round(12+40*p),round(20+40*p),round(48+55*p),255))
    rng=random.Random(seed)
    for _ in range(70):
        x=int(rng.random()*width);y=int(rng.random()*height*.55)
        d.point((x,y),fill=(180,200,240,255))
    r=height*.09;x=width*.78;y=height*.22
    d.ellipse((x-r,y-r,x+r,y+r),fill=(235,240,255,255))
    for depth in range(3):
        base=height*(.60+.10*depth)
        points=[(x,base+height*.07*math.sin(x/width*12+depth-t*.1*(depth+1))) for x in range(0,width+max(1,width//40),max(1,width//40))]
        d.polygon(points+[(width,height),(0,height)],fill=(18+depth*9,28+depth*9,48+depth*9,255))
    return im
