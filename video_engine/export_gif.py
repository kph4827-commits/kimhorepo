from pathlib import Path
import os,tempfile
from PIL import Image

def export_gif(frames,destination,fps=20,max_frames=300,max_pixels=100000000):
    if not 1<=fps<=60:raise ValueError("Invalid fps")
    items=[]
    pixels=0
    for frame in frames:
        pixels+=frame.width*frame.height
        if len(items)>=max_frames or pixels>max_pixels:raise ValueError("GIF budget exceeded")
        if items and frame.size!=items[0].size:raise ValueError("Frame size mismatch")
        items.append(frame.convert("RGB"))
    if not items:raise ValueError("Empty sequence")
    destination=Path(destination)
    fd,tmp=tempfile.mkstemp(dir=destination.parent,suffix=".gif")
    os.close(fd)
    try:
        items[0].save(tmp,save_all=True,append_images=items[1:],duration=round(1000/fps),loop=0)
        os.replace(tmp,destination)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
