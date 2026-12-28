"""Sampled decoded RGB accuracy against each original duel's own rendered phases."""
import subprocess
from math import isfinite
import numpy as np
from .anime_duel import duel_frame,duel_contact_screen_point

def contact_sample_indices(pattern,frame_count):
    """Nearest decoded frame and adjacent frames for at most two contacts."""
    from .duel_contact import duel_contacts
    if type(frame_count) is not int or not 1<=frame_count<=48:raise ValueError("Invalid preview frame count")
    contacts=[e for e in duel_contacts(1280,720,True,style=pattern) if e.phase<frame_count/24]
    chosen=contacts[:2];indices={0,frame_count-1}
    for event in chosen:
        center=min(frame_count-1,round(event.phase*24))
        indices.update(k for k in (center-1,center,center+1) if 0<=k<frame_count)
    return tuple(sorted(indices)),len(contacts),len(chosen)

def inspect_duel_fidelity(movie,pattern,frame_count,*,indices=None,max_frame_mae=8.,contact_samples=False,regional_metrics=False,max_region_mae=None):
    """Preview preset only. Compare decoded frames by requested frame index.

    This tests export fidelity, not whether the choreography is perceptually
    superior. It intentionally compares each motion with its own reference.
    """
    if type(frame_count) is not int or not 1<=frame_count<=48:raise ValueError("Expected preview smoke frame count")
    if not isfinite(max_frame_mae) or not 0<=max_frame_mae<=255:raise ValueError("Invalid MAE gate")
    if type(contact_samples) is not bool or type(regional_metrics) is not bool or (max_region_mae is not None and (not regional_metrics or not isfinite(max_region_mae) or not 0<=max_region_mae<=255)):raise ValueError("Invalid regional policy")
    if contact_samples and indices is not None:raise ValueError("Choose contact or explicit indices")
    coverage=None
    if contact_samples:
        selected,total,covered=contact_sample_indices(pattern,frame_count)
        coverage={"contacts":total,"sampled_contacts":covered}
    else:selected=tuple(sorted(set((0,frame_count//2,frame_count-1) if indices is None else indices)))

    if not 1<=len(selected)<=8 or any(type(i) is not int or not 0<=i<frame_count for i in selected):raise ValueError("Invalid sample indices")
    w,h=640,360
    expr="+".join(f"eq(n\\,{i})" for i in selected)
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(movie),"-map","0:v:0",
        "-vf","select="+expr,"-vsync","0","-frames:v",str(len(selected)),"-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=60)
    stride=w*h*3
    if len(raw)!=len(selected)*stride:raise ValueError("Decoded sample geometry/count mismatch")
    rows=[]
    if regional_metrics:
        from .duel_contact import duel_contacts
        events=duel_contacts(1280,720,True,style=pattern)
    for j,i in enumerate(selected):
        expected=np.asarray(duel_frame(i/24,w,h,ik=True,contact_vfx=True,style=pattern).convert("RGB"),dtype=np.int16)
        decoded=np.frombuffer(raw[j*stride:(j+1)*stride],dtype=np.uint8).reshape(h,w,3).astype(np.int16)
        error=np.abs(expected-decoded);mae=float(error.mean())
        row={"frame":i,"phase_seconds":i/24,"mae":mae,"passed":mae<=max_frame_mae}
        if regional_metrics:
            # Approximate visible suit colors from the reference, not exact segmentation.
            r,g,b=expected[:,:,0],expected[:,:,1],expected[:,:,2]
            masks={"blue_suit":(b-r>60)&(b-g>35)&(g>60)&(b>130),
                   "red_suit":(r-g>65)&(r-b>65)&(r>130)}
            region={}
            for name,mask in masks.items():
                pixels=int(mask.sum())
                region[name]={"pixels":pixels,"mae":float(error[mask].mean()) if pixels>=100 else None}
            # Source impact zone around the scripted world-space contact,
            # projected through the exact preview camera; only adjacent times.
            for e in events:
                if abs(i/24-e.phase)<=2/24:
                    sx,sy=duel_contact_screen_point(i/24,e,w,h,style=pattern)
                    x,y=round(sx),round(sy)
                    crop=error[max(0,y-32):max(0,min(h,y+33)),max(0,x-32):max(0,min(w,x+33))]
                    pixels=crop.shape[0]*crop.shape[1]
                    region["contact_zone"]={"pixels":pixels,"mae":float(crop.mean()) if pixels else None,
                                            "center_xy":[sx,sy],"visible_fraction":pixels/(65*65)}
                    break
            for value in region.values():
                value["passed"]=None if value["mae"] is None or max_region_mae is None else value["mae"]<=max_region_mae
            row["regions"]=region
            if max_region_mae is not None:row["passed"]=row["passed"] and all(v["passed"] is not False for v in region.values())
        rows.append(row)
    return {"passed":all(r["passed"] for r in rows),"max_frame_mae":max(r["mae"] for r in rows),"contact_coverage":coverage,
            "unmeasured_region_samples":sum(v["mae"] is None for r in rows for v in r.get("regions",{}).values()),
            "samples":rows}
