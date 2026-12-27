"""Color quantization and optional edge outlines for stylized rendering."""
import numpy as np
from PIL import Image,ImageFilter

def cel_shade(frame,levels=5,outline=.35):
    if not 2<=levels<=256:raise ValueError("Invalid levels")
    a=np.array(frame.convert("RGBA"),dtype=np.float32)
    rgb=a[:,:,:3]
    rgb=np.rint(rgb*(levels-1)/255)*255/(levels-1)
    edges=np.asarray(frame.convert("L").filter(ImageFilter.FIND_EDGES),dtype=np.float32)/255
    edges[[0,-1],:]=0
    edges[:,[0,-1]]=0
    a[:,:,:3]=rgb*(1-edges[:,:,None]*max(0,min(1,outline)))
    return Image.fromarray(np.rint(a).astype(np.uint8))
