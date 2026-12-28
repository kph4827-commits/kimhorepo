"""Sampled decoded RGB accuracy against each original duel's own rendered phases."""
import subprocess,json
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

def inspect_duel_fidelity(movie,pattern,frame_count,*,indices=None,max_frame_mae=8.,contact_samples=False,regional_metrics=False,max_region_mae=None,min_contact_visible_fraction=None,max_sample_timestamp_error_ms=None,max_contact_gap_ms=None):
    """Preview preset only. Compare decoded frames by requested frame index.

    This tests export fidelity, not whether the choreography is perceptually
    superior. It intentionally compares each motion with its own reference.
    """
    if type(frame_count) is not int or not 1<=frame_count<=48:raise ValueError("Expected preview smoke frame count")
    if not isfinite(max_frame_mae) or not 0<=max_frame_mae<=255:raise ValueError("Invalid MAE gate")
    if type(contact_samples) is not bool or type(regional_metrics) is not bool or (max_region_mae is not None and (not regional_metrics or not isfinite(max_region_mae) or not 0<=max_region_mae<=255)):raise ValueError("Invalid regional policy")
    if min_contact_visible_fraction is not None and (not contact_samples or not regional_metrics or type(min_contact_visible_fraction) not in (int,float) or not isfinite(min_contact_visible_fraction) or not 0<min_contact_visible_fraction<=1):raise ValueError("Visibility gate requires contact samples and regions")
    for value in (max_sample_timestamp_error_ms,max_contact_gap_ms):
        if value is not None and (type(value) not in (int,float) or not isfinite(value) or value<0):raise ValueError("Invalid timestamp threshold")
    if max_contact_gap_ms is not None and not contact_samples:raise ValueError("Contact timing gate requires contact sampling")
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
    timestamps=None
    if max_sample_timestamp_error_ms is not None or max_contact_gap_ms is not None:
        timestamps=read_preview_timestamps(movie)
    rows=[]
    if regional_metrics or max_contact_gap_ms is not None:
        from .duel_contact import duel_contacts
        events=[e for e in duel_contacts(1280,720,True,style=pattern) if e.phase<frame_count/24]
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
            zones=[]
            for event_index,e in enumerate(events):
                if abs(i/24-e.phase)<=2/24:
                    sx,sy=duel_contact_screen_point(i/24,e,w,h,style=pattern)
                    x,y=round(sx),round(sy)
                    crop=error[max(0,y-32):max(0,min(h,y+33)),max(0,x-32):max(0,min(w,x+33))]
                    pixels=crop.shape[0]*crop.shape[1]
                    zones.append({"contact_index":event_index,"pixels":pixels,"mae":float(crop.mean()) if pixels else None,
                                  "center_xy":[sx,sy],"visible_fraction":pixels/(65*65)})
            for value in list(region.values())+zones:
                value["passed"]=None if value["mae"] is None or max_region_mae is None else value["mae"]<=max_region_mae
            # Preserve the legacy first-contact key; all events are stored separately.
            if zones:region["contact_zone"]=zones[0]
            row["regions"]=region
            row["contact_zones"]=zones
            if max_region_mae is not None:row["passed"]=row["passed"] and all(v["passed"] is not False for v in list(region.values())+zones)
        rows.append(row)
    contact_visibility=None
    if min_contact_visible_fraction is not None:
        contact_visibility=assess_contact_visibility(events,rows,min_contact_visible_fraction,selected_contacts=covered)
    timing=None
    if timestamps is not None:
        timing=assess_preview_timestamps(timestamps,frame_count,selected,max_sample_timestamp_error_ms=max_sample_timestamp_error_ms,
            events=events if max_contact_gap_ms is not None else (),selected_contacts=covered if max_contact_gap_ms is not None else 0,max_contact_gap_ms=max_contact_gap_ms)
        by_index={r["frame"]:r for r in timing["samples"]}
        for row in rows:row["timestamp"]=by_index[row["frame"]]
    observed_failure=any(not r["passed"] for r in rows) or (timing is not None and timing["status"]=="fail")
    status="fail" if observed_failure else "inconclusive" if (contact_visibility is not None and contact_visibility["status"]!="pass") or (timing is not None and timing["status"]!="pass") else "pass"
    return {"passed":status=="pass","status":status,"max_frame_mae":max(r["mae"] for r in rows),"contact_coverage":coverage,
            "contact_visibility":contact_visibility,"timestamp_verification":timing,
            "unmeasured_region_samples":sum(v["mae"] is None for r in rows for v in list(v for k,v in r.get("regions",{}).items() if k!="contact_zone")+r.get("contact_zones",[])),
            "samples":rows}

def assess_contact_visibility(events,rows,min_visible_fraction,*,selected_contacts):
    """Require the nearest sampled frame for every contact to cover the requested ROI.

    A deliberately omitted or clipped contact is inconclusive, not a quality failure.
    The gate measures geometry and decoded sample coverage, not perceived impact.
    """
    results=[]
    for i,event in enumerate(events):
        samples=[(abs(r["phase_seconds"]-event.phase),r["frame"],z) for r in rows for z in r.get("contact_zones",[]) if z["contact_index"]==i]
        best=min(samples,key=lambda s:(s[0],s[1])) if samples and i<selected_contacts else None
        fraction=None if best is None else best[2]["visible_fraction"]
        valid=best is not None and fraction>=min_visible_fraction and best[2]["mae"] is not None
        results.append({"contact_index":i,"event_phase_seconds":event.phase,"nearest_frame":None if best is None else best[1],"visible_fraction":fraction,"status":"pass" if valid else "inconclusive"})
    status="pass" if results and all(r["status"]=="pass" for r in results) else "inconclusive"
    return {"status":status,"min_visible_fraction":min_visible_fraction,"verified_contacts":sum(r["status"]=="pass" for r in results),"contacts":results}

def read_preview_timestamps(movie):
    """Read bounded presentation metadata; 512 packets exceed the normal preview budget."""
    raw=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-read_intervals","%+#512","-show_frames",
                                 "-show_entries","frame=best_effort_timestamp_time","-of","json",str(movie)],timeout=30)
    frames=json.loads(raw)["frames"]
    if len(frames)>48:return [None]*49
    result=[]
    for f in frames:
        try:
            t=float(f["best_effort_timestamp_time"])
            result.append(t if isfinite(t) else None)
        except (ValueError,KeyError,TypeError):result.append(None)
    return result

def assess_preview_timestamps(timestamps,frame_count,selected,*,max_sample_timestamp_error_ms=None,events=(),selected_contacts=0,max_contact_gap_ms=None):
    """Compare absolute decoded PTS to preview's zero-based 24 fps schedule.

    Missing/count-mismatched probe observations cannot certify synchronization.
    The contact gap measures nearest sampled PTS vs scripted event, not audio.
    """
    count_matches=len(timestamps)==frame_count
    valid=lambda t:type(t) in (int,float) and isfinite(t)
    present=count_matches and all(valid(t) for t in timestamps)
    nonincreasing=present and any(a>=b for a,b in zip(timestamps,timestamps[1:]))
    rows=[];contacts=[];failed=bool(nonincreasing);unknown=not present
    for i in selected:
        actual=timestamps[i] if count_matches and valid(timestamps[i]) else None
        offset=None if actual is None else (actual-i/24)*1000
        status="inconclusive" if actual is None else "fail" if max_sample_timestamp_error_ms is not None and abs(offset)>max_sample_timestamp_error_ms+1e-6 else "pass"
        rows.append({"frame":i,"requested_seconds":i/24,"decoded_pts_seconds":actual,"offset_ms":offset,"status":status})
        failed|=status=="fail";unknown|=status=="inconclusive"
    if max_contact_gap_ms is not None:
        if not events:unknown=True
        for i,e in enumerate(events):
            # Choose nearest requested frame rather than a misleading shifted decoded neighbor.
            nearest=min(rows,key=lambda r:(abs(r["requested_seconds"]-e.phase),r["frame"])) if rows and i<selected_contacts else None
            actual=None if nearest is None else nearest["decoded_pts_seconds"]
            gap=None if actual is None else (actual-e.phase)*1000
            status="inconclusive" if gap is None else "fail" if abs(gap)>max_contact_gap_ms+1e-6 else "pass"
            contacts.append({"contact_index":i,"event_phase_seconds":e.phase,"frame":None if nearest is None else nearest["frame"],
                             "requested_seconds":None if nearest is None else nearest["requested_seconds"],"decoded_pts_seconds":actual,"contact_offset_ms":gap,"status":status})
            failed|=status=="fail";unknown|=status=="inconclusive"
    return {"status":"fail" if failed else "inconclusive" if unknown else "pass","count_matches":count_matches,
            "nonincreasing_pts":bool(nonincreasing),"max_sample_timestamp_error_ms":max_sample_timestamp_error_ms,
            "max_contact_gap_ms":max_contact_gap_ms,"samples":rows,"contacts":contacts}
