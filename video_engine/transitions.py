"""Vectorized spatial transitions."""
import numpy as np
from PIL import Image

def wipe(a,b,progress,axis="x",softness=0.04):
    if a.size!=b.size or axis not in ("x","y") or softness<0:
        raise ValueError("Invalid transition")
    a,b=a.convert("RGBA"),b.convert("RGBA")
    p=float(np.clip(progress,0,1))
    if p==0:return a
    if p==1:return b
    w,h=a.size
    x=np.linspace(0,1,w)[None,:] if axis=="x" else np.linspace(0,1,h)[:,None]
    mask=np.clip((p-x)/max(softness,1e-9)+0.5,0,1)[...,None]
    return Image.fromarray(np.rint(np.asarray(a)*(1-mask)+np.asarray(b)*mask).astype(np.uint8))
