"""Optional OpenCV optical-flow interpolation."""
import numpy as np
from PIL import Image

def interpolate_flow(a,b,t):
    if not isinstance(a,Image.Image) or not isinstance(b,Image.Image) or min(a.size)<=0:
        raise ValueError("Expected non-empty frames")
    if a.size!=b.size:raise ValueError("Frame size mismatch")
    if isinstance(t,(bool,np.bool_)) or np.ndim(t)!=0:raise ValueError("Expected scalar interpolation fraction")
    try:t=float(t)
    except (TypeError,ValueError,OverflowError) as exc:raise ValueError("Invalid interpolation fraction") from exc
    if not np.isfinite(t) or not 0<=t<=1:raise ValueError("Expected interpolation fraction in [0, 1]")
    a=np.asarray(a.convert("RGB"));b=np.asarray(b.convert("RGB"))
    if t==0:return Image.fromarray(a)
    if t==1:return Image.fromarray(b)
    import cv2
    ga=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY);gb=cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
    args=(None,.5,3,15,3,5,1.2,0)
    ab=cv2.calcOpticalFlowFarneback(ga,gb,*args)
    ba=cv2.calcOpticalFlowFarneback(gb,ga,*args)
    h,w=ga.shape
    x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    wa=cv2.remap(a,x-t*ab[:,:,0],y-t*ab[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    wb=cv2.remap(b,x-(1-t)*ba[:,:,0],y-(1-t)*ba[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return Image.fromarray(cv2.addWeighted(wa,1-t,wb,t,0))
