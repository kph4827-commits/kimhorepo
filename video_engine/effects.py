"""Vectorized image effects using NumPy and Pillow."""
import numpy as np
from PIL import Image, ImageFilter

def crossfade(a,b,progress):
    if a.size != b.size:
        raise ValueError("Frame sizes must match")
    return Image.blend(a.convert("RGBA"),b.convert("RGBA"),max(0.,min(1.,float(progress))))

def vignette(frame,strength=0.35):
    arr = np.asarray(frame.convert("RGBA"),dtype=np.float32).copy()
    h,w = arr.shape[:2]
    y,x = np.ogrid[-1:1:complex(0,h),-1:1:complex(0,w)]
    gain = 1-np.clip(strength,0,1)*np.clip((x*x+y*y)/2,0,1)
    arr[:,:,:3] *= gain[:,:,None]
    return Image.fromarray(np.clip(arr,0,255).astype(np.uint8))

def glow(frame,radius=8,amount=0.2):
    rgba=frame.convert("RGBA")
    blurred=rgba.filter(ImageFilter.GaussianBlur(radius))
    return Image.blend(rgba,blurred,max(0.,min(1.,float(amount))))


def vignette_tiled(frame,strength=.35,tile_rows=128):
    """Same radial gain as vignette, using only a stripe-sized float workspace."""
    if type(tile_rows) is not int or tile_rows<1:
        raise ValueError("tile_rows must be positive")
    if not np.isfinite(strength):
        raise ValueError("Invalid strength")
    out=np.array(frame.convert("RGBA"),dtype=np.uint8,copy=True)
    h,w=out.shape[:2]
    # Inclusive linspace exactly matches the original np.ogrid convention.
    xs=np.linspace(-1,1,w,dtype=np.float64)**2
    ys=np.linspace(-1,1,h,dtype=np.float64)**2
    strength=float(np.clip(strength,0,1))
    for start in range(0,h,tile_rows):
        stop=min(h,start+tile_rows)
        gain=1-strength*np.clip((ys[start:stop,None]+xs[None,:])/2,0,1)
        rgb=out[start:stop,:,:3].astype(np.float32)
        rgb*=gain[:,:,None]
        out[start:stop,:,:3]=rgb.astype(np.uint8)
    return Image.fromarray(out)
