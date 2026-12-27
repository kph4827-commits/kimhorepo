"""Bounded motion trail compositing."""
from PIL import Image

def motion_trail(frames,decay=.65,max_frames=8):
    if not 0<=decay<=1 or max_frames<1:raise ValueError("Invalid trail settings")
    from collections import deque
    history=deque(frames,maxlen=max_frames)
    if not history:raise ValueError("No frames")
    out=history[-1].convert("RGBA")
    for age,frame in enumerate(reversed(list(history)[:-1]),1):
        if frame.size!=out.size:raise ValueError("Frame sizes differ")
        out=Image.blend(out,frame.convert("RGBA"),decay**age*.5)
    return out
