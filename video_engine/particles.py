"""Deterministic lightweight particle overlay."""
import random
from PIL import Image, ImageDraw

def particles(frame,t,count=80,seed=0):
    if not 0<=count<=10000:raise ValueError("Invalid particle count")
    frame=frame.convert("RGBA")
    layer=Image.new("RGBA",frame.size)
    draw=ImageDraw.Draw(layer)
    rng=random.Random(seed)
    w,h=frame.size
    for _ in range(count):
        x=(rng.random()*w+t*rng.uniform(-12,12))%w
        y=(rng.random()*h-t*rng.uniform(8,40))%h
        r=rng.uniform(1,3)
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(255,220,150,rng.randint(40,150)))
    return Image.alpha_composite(frame,layer)
