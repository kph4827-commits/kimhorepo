"""Sampled decoded RGB accuracy against each original duel's own rendered phases."""
import subprocess
from math import isfinite
import numpy as np
from .anime_duel import duel_frame

def inspect_duel_fidelity(movie,pattern,frame_count,*,indices=None,max_frame_mae=8.):
    """Preview preset only. Compare decoded frames by requested frame index.

    This tests export fidelity, not whether the choreography is perceptually
    superior. It intentionally compares each motion with its own reference.
    """
    if type(frame_count) is not int or not 1<=frame_count<=48:raise ValueError("Expected preview smoke frame count")
    if not isfinite(max_frame_mae) or not 0<=max_frame_mae<=255:raise ValueError("Invalid MAE gate")
    selected=tuple(sorted(set((0,frame_count//2,frame_count-1) if indices is None else indices)))
    if not 1<=len(selected)<=8 or any(type(i) is not int or not 0<=i<frame_count for i in selected):raise ValueError("Invalid sample indices")
    w,h=640,360
    expr="+".join(f"eq(n\\,{i})" for i in selected)
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(movie),"-map","0:v:0",
        "-vf","select="+expr,"-vsync","0","-frames:v",str(len(selected)),"-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=60)
    stride=w*h*3
    if len(raw)!=len(selected)*stride:raise ValueError("Decoded sample geometry/count mismatch")
    rows=[]
    for j,i in enumerate(selected):
        expected=np.asarray(duel_frame(i/24,w,h,ik=True,contact_vfx=True,style=pattern).convert("RGB"),dtype=np.int16)
        decoded=np.frombuffer(raw[j*stride:(j+1)*stride],dtype=np.uint8).reshape(h,w,3).astype(np.int16)
        mae=float(np.abs(expected-decoded).mean())
        rows.append({"frame":i,"phase_seconds":i/24,"mae":mae,"passed":mae<=max_frame_mae})
    return {"passed":all(r["passed"] for r in rows),"max_frame_mae":max(r["mae"] for r in rows),"samples":rows}
