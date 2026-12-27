"""Basic frame quality metrics; not a perceptual quality score."""
import numpy as np

def frame_metrics(image):
    x=np.asarray(image.convert("RGB"),dtype=np.float32)/255
    y=x@np.array([.2126,.7152,.0722],dtype=np.float32)
    dx=np.diff(y,axis=1)
    dy=np.diff(y,axis=0)
    return {"brightness":float(y.mean()),"contrast":float(y.std()),"clipped_fraction":float(((y<=.01)|(y>=.99)).mean()),"edge_energy":float((np.abs(dx).mean() if dx.size else 0)+(np.abs(dy).mean() if dy.size else 0))}
