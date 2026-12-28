"""Reproducible, versioned stance/contact evaluation reports."""
from dataclasses import asdict,replace
import hashlib,json,os
from pathlib import Path
from tempfile import NamedTemporaryFile
from .planted_feet import evaluate_damping_suite,stance_motion_report
from .duel_contact import duel_contacts

def write_damping_suite_report(cases,width,height,destination,*,target_reduction=.75,max_contact_shift=.12,
                               candidates=(0,.2,.4,.5,.6,.65,.7,.75,.8),samples_per_second=24,min_contacts=1):
    """Evaluate and atomically export identities, objective metrics and contact phases.

    Digest includes original patterns and objective settings, not measured output.
    This is deterministic sampled geometry, not perceptual animation scoring.
    """
    cases=tuple(cases);candidates=tuple(candidates)
    styles,suite=evaluate_damping_suite(cases,width,height,target_reduction=target_reduction,
        max_contact_shift=max_contact_shift,candidates=candidates,samples_per_second=samples_per_second,min_contacts=min_contacts)
    identity={"width":width,"height":height,"target_reduction":target_reduction,"max_contact_shift":max_contact_shift,
              "candidates":list(candidates),"samples_per_second":samples_per_second,"min_contacts":min_contacts,
              "patterns":[{"name":name,"pattern":asdict(replace(style,root_damping=0.))} for name,style in cases]}
    encoded=json.dumps(identity,sort_keys=True,separators=(",",":"),allow_nan=False)
    for row,(name,style) in zip(suite["cases"],cases):
        baseline=replace(style,root_damping=0.)
        selected=styles[name]
        for label,variant in (("baseline",baseline),("selected",selected)):
            feet=stance_motion_report(variant,width,height,samples_per_second=samples_per_second)["feet"]
            row[label+"_metrics"]={"travel_px":sum(f["travel_px"] for f in feet.values()),
                "clamped_samples":sum(f["clamped_samples"] for f in feet.values()),
                "contact_phases_seconds":[event.phase for event in duel_contacts(width,height,True,style=variant)]}
    payload={"schema_version":1,"report_type":"damping_suite","input_sha256":hashlib.sha256(encoded.encode()).hexdigest(),
             "identity":identity,"evaluation":suite}
    data=json.dumps(payload,indent=2,ensure_ascii=False,allow_nan=False)+"\n";tmp=None;dest=Path(destination)
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)

def compare_damping_reports(baseline,current,*,max_travel_increase=.05,max_clamp_increase=0,max_contact_shift=.025):
    """Compare sampled metrics for identical choreography and evaluation settings."""
    from math import isfinite
    if any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in (max_travel_increase,max_contact_shift)) or type(max_clamp_increase) is not int or max_clamp_increase<0:raise ValueError("Invalid regression thresholds")
    for r in (baseline,current):
        if r.get("schema_version")!=1 or r.get("report_type")!="damping_suite" or not r.get("input_sha256"):raise ValueError("Invalid damping report")
    if baseline["input_sha256"]!=current["input_sha256"] or baseline["identity"]!=current["identity"]:raise ValueError("Damping input mismatch")
    a,b=(r["evaluation"]["cases"] for r in (baseline,current))
    if not 1<=len(a)<=32 or [r["case"] for r in a]!=[r["case"] for r in b]:raise ValueError("Case mismatch")
    rows=[]
    for x,y in zip(a,b):
        prev,now=x["selected_metrics"],y["selected_metrics"]
        t0,t1=prev["travel_px"],now["travel_px"];c0,c1=prev["clamped_samples"],now["clamped_samples"]
        p0,p1=prev["contact_phases_seconds"],now["contact_phases_seconds"]
        if any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in (t0,t1,c0,c1,*p0,*p1)):raise ValueError("Invalid metrics")
        reasons=[]
        if y["passed"] is not True:reasons.append("target_not_met")
        if t1>t0*(1+max_travel_increase)+1e-9:reasons.append("travel_increase")
        if c1-c0>max_clamp_increase:reasons.append("clamp_increase")
        shift=max((abs(u-v) for u,v in zip(p0,p1)),default=0.) if len(p0)==len(p1) else None
        if shift is None:reasons.append("contact_count_changed")
        elif shift>max_contact_shift:reasons.append("contact_shift")
        rows.append({"case":x["case"],"passed":not reasons,"reasons":reasons,"travel_delta_px":t1-t0,
                     "clamp_delta":c1-c0,"max_contact_shift_seconds":shift})
    return {"passed":all(r["passed"] for r in rows),"cases":rows}
