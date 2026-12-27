"""Localized colored lighting preserving alpha."""
import numpy as np
from PIL import Image

def spotlight(frame,center,radius,color=(255,210,120),strength=.5):
    if radius<=0:raise ValueError("Invalid radius")
    a=np.array(frame.convert("RGBA"),dtype=np.float32)
    y,x=np.ogrid[:a.shape[0],:a.shape[1]]
    mask=np.maximum(0,1-np.hypot(x-center[0],y-center[1])/radius)**2
    mask=mask[:,:,None]*max(0,min(1,strength))
    a[:,:,:3]+= (255-a[:,:,:3])*mask*np.asarray(color)/255
    return Image.fromarray(np.rint(a).clip(0,255).astype(np.uint8))
