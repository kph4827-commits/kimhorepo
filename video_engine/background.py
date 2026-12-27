import numpy as np
from PIL import Image,ImageDraw

def gradient(size,top,bottom):
    w,h=size
    t=np.linspace(0,1,h)[:,None,None]
    rgb=np.asarray(top)[None,None,:]*(1-t)+np.asarray(bottom)[None,None,:]*t
    return Image.fromarray(np.broadcast_to(np.rint(rgb).astype(np.uint8),(h,w,3)).copy()).convert("RGBA")

def speed_lines(size,t,count=24,seed=0):
    import random
    rng=random.Random(seed)
    out=Image.new("RGBA",size)
    d=ImageDraw.Draw(out)
    w,h=size
    for _ in range(count):
        x=(rng.random()*w-t*w)%w
        y=rng.random()*h
        d.line((x,y,x+w*.15,y),fill=(255,255,255,80),width=2)
    return out
