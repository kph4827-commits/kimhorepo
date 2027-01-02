"""Aspect-preserving camera crop with normalized pan coordinates."""
from PIL import Image

def camera_view(image,width,height,zoom=1.0,pan_x=0.5,pan_y=0.5):
    from math import isfinite
    if type(width)!=int or type(height)!=int or not all(isfinite(x) for x in (zoom,pan_x,pan_y)):
        raise ValueError("Invalid camera coordinates")
    if not (min(width,height) > 0 and zoom >= 1.0):
        raise ValueError("Invalid camera dimensions or zoom")
    sw,sh=image.size
    ratio=width/height
    cw=min(sw,sh*ratio)/zoom
    ch=cw/ratio
    left=(sw-cw)*max(0,min(1,pan_x))
    top=(sh-ch)*max(0,min(1,pan_y))
    return image.resize((width,height),Image.Resampling.LANCZOS,box=(left,top,left+cw,top+ch))
