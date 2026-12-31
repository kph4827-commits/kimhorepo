"""Bounded screen-space planted/swing foot targets for looped choreography."""
from math import floor,isfinite,sin,pi

def planted_feet(t,root_at,*,scale=1.,direction=1,phase_offset=0.,max_offset=32.,lift=10.):
    """Alternating one-second stance and swing on a two-second periodic root path.

    During stance, target x is fixed to the root at touchdown plus the foot's
    rest offset. During swing, interpolate anchors and lift the target. Offsets
    are limited for leg reach; IK and raster rounding may alter final contacts.
    """
    if not callable(root_at) or not all(isfinite(v) for v in (t,scale,phase_offset,max_offset,lift)) or scale<=0 or direction not in (-1,1) or not 0<=max_offset<=40 or not 0<=lift<=30:
        raise ValueError("Invalid foot target controls")
    root=root_at(t)
    def sample(offset):
        u=t+phase_offset+offset
        cycle=floor(u/2)*2;phase=u-cycle
        start=cycle-phase_offset-offset
        a=root_at(start);b=root_at(start+2)
        if not all(isfinite(x) for x in (a,b,root)):raise ValueError("Invalid root path")
        if phase<1:anchor=a;y=0.
        else:
            x=phase-1;blend=x*x*(3-2*x);anchor=a+(b-a)*blend;y=-lift*sin(pi*x)
        dx=(anchor-root)/scale*direction
        return (max(-max_offset,min(max_offset,dx)),y)
    return {"left":sample(0.),"right":sample(1.)}


def duel_foot_targets(t,width,height,style):
    """Targets shared by the actual duel sprite and geometry diagnostics."""
    from .duel_contact import duel_roots
    scale=min(width/640,height/360)
    return (planted_feet(t,lambda time:duel_roots(time,width,height,style=style)[0],scale=scale),
            planted_feet(t,lambda time:duel_roots(time,width,height,style=style)[1],scale=scale,direction=-1,phase_offset=.6))

def stance_motion_report(style,width,height,*,ik=True,samples_per_second=60):
    """Measure horizontal ankle movement within consecutive stance samples.

    Coordinates are pre-camera and use the identical sprite leg solver, not
    pixel-tracked video. Report IK clamping separately and skip stance crossings.
    """
    from .duel_contact import DuelPair,duel_roots
    from .pose_fighter import fighter_ankles
    if not isinstance(style,DuelPair) or not style.plant_feet:raise ValueError("Expected planted duel")
    if type(samples_per_second) is not int or not 2<=samples_per_second<=240 or min(width,height)<=0:raise ValueError("Invalid diagnostic settings")
    scale=min(width/640,height/360)
    rows={f"{side}.{foot}":{"stance_samples":0,"stance_steps":0,"clamped_samples":0,"travel_px":0.,"max_step_px":0.} for side in ("left","right") for foot in ("left","right")}
    previous={}
    for i in range(2*samples_per_second):
        t=i/samples_per_second;roots=duel_roots(t,width,height,style=style);feet=duel_foot_targets(t,width,height,style)
        for j,side in enumerate(("left","right")):
            offset=.6*j
            ankles=fighter_ankles(roots[j],height*.83,t+offset,scale,1-2*j,ik,feet=feet[j])
            for k,foot in enumerate(("left","right")):
                name=side+"."+foot;phase=t+offset+k;stance=phase%2<1;cycle=floor(phase/2)
                x,_,clamped=ankles[foot];r=rows[name]
                if stance:
                    r["stance_samples"]+=1;r["clamped_samples"]+=clamped
                    prev=previous.get(name)
                    if prev is not None and prev[0] and prev[1]==cycle:
                        delta=abs(x-prev[2]);r["stance_steps"]+=1;r["travel_px"]+=delta;r["max_step_px"]=max(r["max_step_px"],delta)
                previous[name]=(stance,cycle,x)
    return {"sample_rate":samples_per_second,"coordinate_space":"pre_camera_sprite","feet":rows}


def choose_root_damping(style,width,height,*,target_reduction=.75,max_contact_shift=.12,
                        candidates=(0,.2,.4,.5,.6,.65,.7,.75,.8),samples_per_second=24):
    """Pick the smallest tested damping meeting stance-travel/contact constraints.

    This is a deterministic sampled search, not a continuous optimizer. A failed
    search returns the unchanged baseline with target_met=False. Camera-space
    motion and perceptual quality are not part of the measured objective.
    """
    from dataclasses import replace
    from .duel_contact import DuelPair,duel_contacts
    if not isinstance(style,DuelPair) or not style.plant_feet:raise ValueError("Expected planted duel")
    if not all(isfinite(x) for x in (target_reduction,max_contact_shift)) or not 0<=target_reduction<=1 or max_contact_shift<0:raise ValueError("Invalid optimization targets")
    candidates=tuple(candidates)
    if not 1<=len(candidates)<=20 or any(type(d) not in (int,float) or not isfinite(d) or not 0<=d<=.8 for d in candidates):raise ValueError("Invalid damping candidates")
    def measure(s):
        rows=stance_motion_report(s,width,height,samples_per_second=samples_per_second)["feet"].values()
        return sum(x["travel_px"] for x in rows),sum(x["clamped_samples"] for x in rows),tuple(e.phase for e in duel_contacts(width,height,True,style=s))
    baseline=replace(style,root_damping=0.);travel,clamps,contacts=measure(baseline);results=[]
    for d in sorted(set(candidates)):
        s=replace(baseline,root_damping=d);t,c,events=measure(s)
        reduction=1-t/travel if travel>0 else 1. if t==0 else 0.
        shift=max((abs(a-b) for a,b in zip(contacts,events)),default=0.) if len(contacts)==len(events) else None
        ok=reduction>=target_reduction and shift is not None and shift<=max_contact_shift and c<=clamps
        results.append({"damping":d,"travel_px":t,"reduction":reduction,"clamped_samples":c,"contact_shift_seconds":shift,"eligible":ok})
        if ok:return s,{"target_met":True,"baseline_travel_px":travel,"selected":results[-1],"trials":results}
    return baseline,{"target_met":False,"baseline_travel_px":travel,"selected":None,"trials":results}

def evaluate_damping_suite(cases,width,height,*,target_reduction=.75,max_contact_shift=.12,
                           candidates=(0,.2,.4,.5,.6,.65,.7,.75,.8),samples_per_second=24,min_contacts=1):
    """Evaluate independent named planted duel patterns, with explicit coverage.

    Each chosen style is independent. Cases with insufficient baseline contacts
    are not treated as success, even when stance travel can be reduced.
    """
    from dataclasses import replace
    from .duel_contact import DuelPair,duel_contacts
    cases=tuple(cases);candidates=tuple(candidates)
    if not 1<=len(cases)<=32 or type(min_contacts) is not int or not 1<=min_contacts<=20:raise ValueError("Invalid suite limits")
    names=set();chosen={};rows=[]
    for name,style in cases:
        if not isinstance(name,str) or not name.strip() or name in names:raise ValueError("Invalid case name")
        if not isinstance(style,DuelPair) or not style.plant_feet:raise ValueError("Expected planted duel")
        names.add(name)
        baseline=replace(style,root_damping=0.)
        contacts=len(duel_contacts(width,height,True,style=baseline))
        selection,report=choose_root_damping(style,width,height,target_reduction=target_reduction,
            max_contact_shift=max_contact_shift,candidates=candidates,samples_per_second=samples_per_second)
        eligible=contacts>=min_contacts
        if not eligible:selection=baseline
        passed=eligible and report["target_met"]
        chosen[name]=selection
        rows.append({"case":name,"passed":passed,"eligible":eligible,"baseline_contacts":contacts,
                     "selected_contacts":len(duel_contacts(width,height,True,style=selection)),
                     "selected_damping":selection.root_damping,"search":report,
                     "reason":"insufficient_baseline_contacts" if not eligible else "target_met" if passed else "target_not_met"})
    return chosen,{"passed":all(row["passed"] for row in rows),"case_count":len(rows),
                   "passed_cases":sum(row["passed"] for row in rows),"cases":rows}
