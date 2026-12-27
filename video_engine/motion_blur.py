"""Temporal supersampling for smoother fast action."""
from PIL import Image
import numpy as np

def motion_blur(render,t,fps=24,samples=5,shutter=.5):
    if fps<=0 or not 1<=samples<=32 or not 0<=shutter<=1:raise ValueError("Invalid shutter")
    offsets=np.linspace(-.5,.5,samples)*shutter/fps if samples>1 else [0]
    acc=None
    for offset in offsets:
        a=np.asarray(render(max(0,t+offset)).convert("RGBA"),dtype=np.float32)
        a[:,:,:3]*=a[:,:,3:4]/255
        acc=a if acc is None else acc+a
    acc/=samples
    np.divide(acc[:,:,:3]*255,acc[:,:,3:4],out=acc[:,:,:3],where=acc[:,:,3:4]>0)
    return Image.fromarray(np.rint(acc).clip(0,255).astype(np.uint8))
