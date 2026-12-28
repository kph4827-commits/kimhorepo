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
    for report in (baseline,current):validate_quality_report(report)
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


def validate_quality_report(report):
    """Reject inconsistent versioned timeline/coverage records before comparison."""
    import re
    from math import isfinite
    def number(x):return type(x) in (int,float) and isfinite(x) and x>=0
    def count(x):return type(x) is int and x>=0
    try:
        if not isinstance(report,dict) or report.get("schema_version")!=1 or report.get("report_type")!="decoded_timed_quality" or not re.fullmatch(r"[0-9a-f]{64}",report.get("reference_sha256","")) or not isinstance(report.get("policy"),dict):raise ValueError("Comparable report identity required")
        comp=report["comparison"];summary=report["summary"];timeline=report["timeline"];rows=comp.get("shots",[])
        if not isinstance(timeline,list) or len(timeline)>10000 or len(timeline)!=len(rows):raise ValueError("Invalid shot timeline")
        if type(report["passed"]) is not bool or comp["passed"] is not report["passed"] or not count(comp["frames"]) or comp["frames"]<1 or summary["frames"]!=comp["frames"]:raise ValueError("Inconsistent global comparison")
        fields=("name","start_seconds","end_seconds","frames","passed","severity","failed_frames","gap_intervals","gap_excess_ms")
        counts={key:0 for key in ("pass","low","high","unverified")}
        seen=set();end=0.;assigned=0
        for row,detail in zip(timeline,rows):
            if any(row[k]!=detail[k] for k in fields):raise ValueError("Timeline/detail mismatch")
            name=row["name"];start,stop=row["start_seconds"],row["end_seconds"];frames=row["frames"];failed=row["failed_frames"];severity=row["severity"]
            if not isinstance(name,str) or not name.strip() or name in seen or not number(start) or not number(stop) or not end<=start<stop or not count(frames) or not count(failed) or failed>frames or not count(row["gap_intervals"]) or not number(row["gap_excess_ms"]) or severity not in counts:raise ValueError("Invalid shot")
            expected=None if frames==0 else not(failed or row["gap_intervals"])
            if row["passed"] is not expected or ((severity=="unverified")!=(frames==0)) or ((severity=="pass")!=(expected is True)):raise ValueError("Inconsistent shot status")
            seen.add(name);end=stop;counts[severity]+=1;assigned+=frames
        if summary["shots_evaluated"]!=len(rows) or summary["severity_counts"]!=counts or summary["excess_intervals"]!=comp["reference_gaps"]["excess_intervals"]:raise ValueError("Inconsistent summary")
        if rows:
            unassigned=comp["unassigned_frames"];coverage=comp["shot_coverage"]
            if not count(unassigned) or summary["unassigned_frames"]!=unassigned or assigned+unassigned!=comp["frames"] or coverage["assigned_frames"]!=assigned or coverage["empty_shots"]!=counts["unverified"] or coverage["failed_shots"]!=counts["low"]+counts["high"]:raise ValueError("Inconsistent shot coverage")
        elif summary["unassigned_frames"] is not None:raise ValueError("Unexpected coverage")
        if not all(count(comp[k]) and comp[k]<=comp["frames"] for k in ("timing_bad_frames","pixel_bad_frames","joint_bad_frames")):raise ValueError("Invalid failed frame counts")
        expected=not(comp["timing_bad_frames"] or comp["pixel_bad_frames"] or comp.get("structural_bad_frames",0) or comp["reference_gaps"]["excess_intervals"])
        if rows:expected=expected and comp["shot_coverage"]["coverage_passed"]
        if report["passed"] is not expected:raise ValueError("Inconsistent comparison decision")
    except (KeyError,TypeError,AttributeError,IndexError) as exc:raise ValueError("Invalid quality report") from exc
    return True

def write_quality_regression_report(baseline,current,destination,**gates):
    """Export validated report comparison atomically, including failed decisions."""
    result=compare_quality_reports(baseline,current,**gates)
    payload={"schema_version":1,"report_type":"quality_regression","reference_sha256":current["reference_sha256"],
             "policy":current["policy"],"gates":gates,"result":result}
    dest=Path(destination);tmp=None
    data=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)
