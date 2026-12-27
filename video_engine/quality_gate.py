"""Measure temporal changes without retaining a whole animation."""
import numpy as np

def inspect_frames(frames):
    count=0;previous=None;changes=[];size=None
    for frame in frames:
        a=np.asarray(frame.convert("RGB"),dtype=np.int16)
        if size is None:size=a.shape
        if a.shape!=size:raise ValueError("Inconsistent frame size")
        if previous is not None:changes.append(float(np.abs(a-previous).mean()))
        previous=a;count+=1
    if count<2:raise ValueError("At least two frames required")
    return {"frames":count,"mean_change":sum(changes)/len(changes),"static_fraction":sum(v==0 for v in changes)/len(changes)}
