"""Atomic versioned timeline report from decoded video quality comparison."""
import json
import hashlib
import inspect
import struct
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

def compare_timed_mp4_report(movie,reference,destination,**options):
    """Compare actual decoded frames and publish a machine-readable QA report.

    The timeline retains caller-defined shot ordering. Empty shots remain
    unverified and are not counted as pass. Failed comparisons are exported;
    exceptions never replace an earlier report.
    """
    from .decoded_quality import compare_timed_mp4
    dest=Path(destination)
    if dest.resolve()==Path(movie).resolve():raise ValueError("Report aliases movie")
    if options.get("shot_windows") is not None:options["shot_windows"]=tuple(tuple(row) for row in options["shot_windows"])
    binding=inspect.signature(compare_timed_mp4).bind(movie,reference,**options)
    binding.apply_defaults()
    policy={k:v for k,v in binding.arguments.items() if k not in ("path","reference")}
    policy=json.loads(json.dumps(policy,allow_nan=False))
    digest=hashlib.sha256()
    def tracked():
        for pts,image in reference:
            rgb=image.convert("RGB")
            digest.update(struct.pack(">dII",pts,*rgb.size))
            digest.update(rgb.tobytes())
            yield pts,image
    result=compare_timed_mp4(movie,tracked(),**options)
    shots=result.get("shots",[])
    timeline=[{key:shot[key] for key in ("name","start_seconds","end_seconds","frames","passed","severity","failed_frames","gap_intervals","gap_excess_ms")} for shot in shots]
    counts={severity:sum(s["severity"]==severity for s in timeline) for severity in ("pass","low","high","unverified")}
    payload={"schema_version":1,"report_type":"decoded_timed_quality","passed":result["passed"],
             "reference_sha256":digest.hexdigest(),"policy":policy,
             "summary":{"frames":result["frames"],"shots_evaluated":len(shots),"severity_counts":counts,
                        "unassigned_frames":result.get("unassigned_frames"),"excess_intervals":result["reference_gaps"]["excess_intervals"]},
             "timeline":timeline,"comparison":result,
             "notes":"Sampled RGB/timestamp checks; not perceptual or source-motion validation."}
    data=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return payload

def compare_quality_reports(baseline,current,*,max_mae_increase=None,max_timing_increase_ms=None,max_gap_increase_ms=None):
    """Compare reports only with the exact same reference and effective policy.

    An already unverified or failed current shot is not a pass. Report changes
    are based on shot severity, not a new perceptual metric.
    """
    for report in (baseline,current):
        if report.get("schema_version")!=1 or report.get("report_type")!="decoded_timed_quality" or not report.get("reference_sha256") or not isinstance(report.get("policy"),dict):
            raise ValueError("Comparable report identity required")
    if baseline["reference_sha256"]!=current["reference_sha256"] or baseline["policy"]!=current["policy"]:raise ValueError("Reference or quality policy mismatch")
    a,b=baseline["timeline"],current["timeline"]
    key=lambda row:(row["name"],row["start_seconds"],row["end_seconds"])
    if [key(row) for row in a]!=[key(row) for row in b]:raise ValueError("Shot timeline mismatch")
    from math import isfinite
    gates={"max_frame_mae":max_mae_increase,"max_timing_error_ms":max_timing_increase_ms,"gap_excess_ms":max_gap_increase_ms}
    if any(v is not None and (type(v) not in (int,float) or not isfinite(v) or v<0) for v in gates.values()):raise ValueError("Invalid metric thresholds")
    deltas=[]
    if any(v is not None for v in gates.values()):
        detailed_a=baseline["comparison"].get("shots",[]);detailed_b=current["comparison"].get("shots",[])
        if not a or [key(r) for r in detailed_a]!=[key(r) for r in a] or [key(r) for r in detailed_b]!=[key(r) for r in b]:raise ValueError("Shot metrics unavailable")
        for x,y in zip(detailed_a,detailed_b):
            reasons=[];values={}
            for name,limit in gates.items():
                if limit is None:continue
                u,v=x[name],y[name]
                if any(type(z) not in (int,float) or not isfinite(z) or z<0 for z in (u,v)):raise ValueError("Invalid shot metric")
                values[name]=v-u
                if v-u>limit+1e-9:reasons.append(name)
            deltas.append({"shot":y["name"],"deltas":values,"regressions":reasons})
    events=[];new_failures=[];new_unverified=[];worsened=[];improved=[]
    rank={"pass":0,"low":1,"high":2}
    for before,after in zip(a,b):
        x,y=before["severity"],after["severity"];name=after["name"]
        if x not in (*rank,"unverified") or y not in (*rank,"unverified"):raise ValueError("Unknown severity")
        if x==y:continue
        events.append({"shot":name,"before":x,"after":y})
        if y in ("low","high") and x not in ("low","high"):new_failures.append(name)
        if y=="unverified":new_unverified.append(name)
        if x in rank and y in rank:
            if rank[y]>rank[x]:worsened.append(name)
            elif rank[y]<rank[x]:improved.append(name)
    return {"passed":current["passed"] is True and all(row["severity"]=="pass" for row in b) and not any(r["regressions"] for r in deltas),
            "metric_deltas":deltas,
            "new_failures":new_failures,"new_unverified":new_unverified,"worsened":worsened,"improved":improved,
            "global_regression":baseline["passed"] is True and current["passed"] is not True,"changes":events}
