"""Offline, bounded repeated story QA comparison.

0 pass, 2 invalid/incompatible report, 3 inconclusive, 4 measured failure.
"""
import argparse,hashlib,json,os,sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from .story_quality_report import compare_story_quality_reports

def _read(path):
    with Path(path).open("rb") as f:raw=f.read(16*1024**2+1)
    if len(raw)>16*1024**2:raise ValueError("Story report exceeds 16 MiB")
    def bad_constant(value):raise ValueError("Nonfinite report value")
    return json.loads(raw,parse_constant=bad_constant),hashlib.sha256(raw).hexdigest()

def compact_cue_review(result,voice_manifest):
    """Keep actionable cue metrics, sample-derived times and no transcript."""
    rate=voice_manifest["sample_rate"]
    if type(rate) is not int or not 8000<=rate<=48000:raise ValueError("Invalid sample rate")
    times={}
    for cue in voice_manifest["cues"]:
        i,start,end=(cue[k] for k in ("index","start_sample","end_sample"))
        if any(type(v) is not int for v in (i,start,end)) or i<0 or start<0 or end<=start or i in times:raise ValueError("Invalid cue timeline")
        times[i]=(start/rate,end/rate)
    rows=[];other=[]
    for row in result["actionable_drift"]:
        scope=row["scope"]
        if not scope.startswith("cue:"):
            other.append({k:row[k] for k in ("scope","metric","absolute_delta","maximum","status")});continue
        i=int(scope.split(":",1)[1])
        if i not in times:raise ValueError("Unknown cue index")
        start,end=times[i]
        rows.append({"cue_index":i,"start_seconds":start,"end_seconds":end,
                     **{k:row[k] for k in ("metric","absolute_delta","maximum","status")}})
    return {"status":result["status"],"drift_status":result["drift_status"],"actionable_cue_metrics":rows,"actionable_other_metrics":other}

def write_story_quality_comparison(baseline_path,current_path,destination,*,compact_review=False,**drift_policy):
    """Atomic identity-matched report comparison; do not serialize dialogue or source paths."""
    dest=Path(destination)
    if dest.resolve() in (Path(baseline_path).resolve(),Path(current_path).resolve()):raise ValueError("Output aliases input")
    a,ad=_read(baseline_path);b,bd=_read(current_path)
    result=compare_story_quality_reports(a,b,**drift_policy)
    payload={"schema_version":1,"report_type":"story_quality_comparison","source_sha256":b["source_sha256"],
             "baseline_report_sha256":ad,"current_report_sha256":bd,"result":result}
    if compact_review:
        payload["report_type"]="story_cue_drift_review"
        payload["result"]=compact_cue_review(result,b["voice_manifest"])
    data=json.dumps(payload,allow_nan=False,ensure_ascii=False,indent=2)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,delete=False,mode="w",encoding="utf-8") as f:tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","current","destination"):p.add_argument(name,type=Path)
    for key in ("timing-drift-ms","level-drift-db","packet-drift-ms"):p.add_argument("--max-"+key,type=float)
    p.add_argument("--cue-level-drift-db",action="append",default=[],metavar="INDEX=DB")
    p.add_argument("--compact-review",action="store_true")
    a=p.parse_args(argv)
    try:
        overrides={}
        for item in a.cue_level_drift_db:
            index,sep,value=item.partition("=")
            if not sep or int(index) in overrides:raise ValueError("Expected unique INDEX=DB")
            overrides[int(index)]=float(value)
        r=write_story_quality_comparison(a.baseline,a.current,a.destination,compact_review=a.compact_review,max_timing_drift_ms=a.max_timing_drift_ms,max_level_drift_db=a.max_level_drift_db,max_packet_drift_ms=a.max_packet_drift_ms,cue_level_drift_db=overrides)["result"]
        if a.compact_review:
            print(json.dumps({"status":r["status"],"actionable_cue_metrics":len(r["actionable_cue_metrics"]),"actionable_other_metrics":len(r["actionable_other_metrics"])}))
            return {"pass":0,"inconclusive":3,"fail":4}[r["status"]]
        print(json.dumps({"status":r["status"],"global_regression":r["global_regression"],"comparisons":len(r["comparisons"])}))
        return {"pass":0,"inconclusive":3,"fail":4}[r["status"]]
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError) as exc:
        print("Story comparison error: "+str(exc),file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
