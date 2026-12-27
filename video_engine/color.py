import numpy as np
from PIL import Image

def color_adjust(frame,contrast=1,saturation=1,gamma=1,temperature=0):
    if gamma<=0:raise ValueError("gamma must be positive")
    a=np.array(frame.convert("RGBA"),dtype=np.float32)
    rgb=a[:,:,:3]/255
    gray=rgb@np.array([.2126,.7152,.0722])
    rgb=gray[:,:,None]+(rgb-gray[:,:,None])*saturation
    rgb=(rgb-.5)*contrast+.5
    rgb+=np.array([temperature,0,-temperature])
    a[:,:,:3]=np.clip(rgb,0,1)**(1/gamma)*255
    return Image.fromarray(np.rint(a).astype(np.uint8))
