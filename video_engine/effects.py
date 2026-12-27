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
