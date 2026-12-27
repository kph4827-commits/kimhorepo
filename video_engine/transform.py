"""Reusable affine sprite composition."""
from PIL import Image

def sprite(frame,source,x,y,scale=1.,angle=0.,opacity=1.):
    if scale<=0:raise ValueError("Invalid scale")
    out=frame.convert("RGBA")
    src=source.convert("RGBA")
    src=src.resize((max(1,round(src.width*scale)),max(1,round(src.height*scale))),Image.Resampling.LANCZOS)
    src=src.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    src.putalpha(src.getchannel("A").point(lambda a:round(a*max(0,min(1,opacity)))))
    out.alpha_composite(src,(round(x-src.width/2),round(y-src.height/2)))
    return out
