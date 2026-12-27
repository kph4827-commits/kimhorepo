"""Verify a generated animation has changing frames and valid timing."""
import sys
from PIL import Image

def verify(path):
    with Image.open(path) as im:
        if im.n_frames<2:raise ValueError("Animation has fewer than two frames")
        first=im.convert("RGBA").tobytes()
        changed=False
        duration=0
        for i in range(im.n_frames):
            im.seek(i)
            changed |= im.convert("RGBA").tobytes()!=first
            duration+=im.info.get("duration",0)
        if not changed or duration<=0:raise ValueError("Static or invalid animation")
        return {"frames":im.n_frames,"duration_ms":duration,"size":im.size}

if __name__=="__main__":
    print(verify(sys.argv[1]))
