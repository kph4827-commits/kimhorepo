"""Local exposure and bloom effects."""
import numpy as np
from PIL import Image, ImageFilter

def exposure(frame,stops=0):
    arr=np.array(frame.convert("RGBA"),dtype=np.float32)
    arr[:,:,:3]=np.clip(arr[:,:,:3]*2**float(np.clip(stops,-8,8)),0,255)
    return Image.fromarray(arr.astype(np.uint8))

def bloom(frame,threshold=180,radius=8,strength=.3):
    arr=np.array(frame.convert("RGBA"),dtype=np.float32)
    bright=np.maximum(arr[:,:,:3]-np.clip(threshold,0,255),0)
    blurred=np.asarray(Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(0,radius))),dtype=np.float32)
    arr[:,:,:3]=np.clip(arr[:,:,:3]+blurred*max(0,strength),0,255)
    return Image.fromarray(arr.astype(np.uint8))
