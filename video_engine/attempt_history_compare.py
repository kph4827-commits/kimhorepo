"""Compare compatible sanitized mtime-bucket snapshots, never infer causation."""
import argparse,json,math,hashlib,os,sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from .attempt_log_retention import _TERMINAL

def _bucket_index(report):
    if report.get("schema_version")!=1 or report.get("read_only") is not True:raise ValueError("Invalid history snapshot")
    seconds=report["bucket_seconds"];window=report["mtime_window"]
    if type(seconds) is not int or not 60<=seconds<=30*86400:raise ValueError("Bucketed snapshot required")
    if not isinstance(window,dict):raise ValueError("Invalid mtime window")
    since,until=window["since_inclusive"],window["until_exclusive"]
    for t in (since,until):
        if t is not None and (type(t) not in (int,float) or not math.isfinite(t)):raise ValueError("Invalid mtime window")
    if since is not None and until is not None and since>=until:raise ValueError("Invalid mtime window")
    cats=_TERMINAL|{"running","retry_wait"}
    def check_row(row):
        counts=row["runs"];n=row["retried_terminal_runs"];r=row["recovered_runs"];rate=row["recovery_rate"]
        if set(counts)!=cats or any(type(v) is not int or v<0 for v in counts.values()):raise ValueError("Invalid run counts")
        if type(n) is not int or type(r) is not int or not 0<=r<=n<=sum(counts[k] for k in _TERMINAL) or r>counts["completed"]:raise ValueError("Invalid recovery counts")
        if n==0:
            if rate is not None:raise ValueError("Invalid zero-denominator rate")
        elif type(rate) not in (int,float) or not math.isfinite(rate) or abs(rate-r/n)>1e-12:raise ValueError("Inconsistent recovery rate")
    check_row(report)
    rows=report["mtime_buckets"]
    if not isinstance(rows,list) or len(rows)>1000:raise ValueError("Invalid bucket count")
    result={}
    for b in rows:
        start,end=b["start_epoch"],b["end_epoch"]
        if type(start) is not int or type(end) is not int or start%seconds or end!=start+seconds or start in result:raise ValueError("Invalid bucket boundaries")
        if (since is not None and end<=since) or (until is not None and start>=until):raise ValueError("Bucket outside mtime window")
        check_row(b)
        if not sum(b["runs"].values()):raise ValueError("Empty sparse bucket")
        result[start]=b
    if any(sum(b["runs"][k] for b in rows)!=report["runs"][k] for k in cats) or any(sum(b[k] for b in rows)!=report[k] for k in ("retried_terminal_runs","recovered_runs")):raise ValueError("Bucket totals do not reconcile")
    return (seconds,since,until),result

def compare_attempt_history_snapshots(baseline,current):
    """Compare equal windows/bucket sizes. Missing observations are not zeros."""
    try:
        pa,a=_bucket_index(baseline);pb,b=_bucket_index(current)
        if pa!=pb:raise ValueError("Incompatible mtime bucket policy")
        rows=[]
        for start in sorted(a.keys()|b.keys()):
            x,y=a.get(start),b.get(start)
            row={"start_epoch":start,"end_epoch":start+pa[0],"status":"comparable" if x is not None and y is not None else "missing_baseline" if x is None else "missing_current"}
            if x is not None and y is not None:
                row["run_count_deltas"]={k:y["runs"][k]-x["runs"][k] for k in sorted(x["runs"])}
                row["retried_terminal_runs_delta"]=y["retried_terminal_runs"]-x["retried_terminal_runs"]
                row["recovered_runs_delta"]=y["recovered_runs"]-x["recovered_runs"]
                row["recovery_rate_delta"]=None if x["recovery_rate"] is None or y["recovery_rate"] is None else y["recovery_rate"]-x["recovery_rate"]
            else:row.update(run_count_deltas=None,retried_terminal_runs_delta=None,recovered_runs_delta=None,recovery_rate_delta=None)
            rows.append(row)
        matched=sorted(a.keys()&b.keys());union=a.keys()|b.keys()
        def summarize(index):
            observed=sum(sum(index[k]["runs"].values()) for k in matched)
            denominator=sum(index[k]["retried_terminal_runs"] for k in matched)
            numerator=sum(index[k]["recovered_runs"] for k in matched)
            all_observed=sum(sum(row["runs"].values()) for row in index.values())
            return {"observed_runs":observed,"retried_terminal_runs":denominator,"recovered_runs":numerator,
                    "recovery_rate":numerator/denominator if denominator else None,
                    "observed_run_coverage":observed/all_observed if all_observed else None}
        baseline_summary,current_summary=summarize(a),summarize(b)
        x,y=baseline_summary["recovery_rate"],current_summary["recovery_rate"]
        summary={"matched_buckets":len(matched),"union_buckets":len(union),"bucket_coverage":len(matched)/len(union) if union else None,
                 "baseline_bucket_count":len(a),"current_bucket_count":len(b),"baseline":baseline_summary,"current":current_summary,
                 "recovery_rate_delta":None if x is None or y is None else y-x}
        return {"schema_version":1,"report_type":"attempt_history_comparison","bucket_seconds":pa[0],"since_epoch":pa[1],"until_epoch":pa[2],
                "status":"comparable" if rows and all(r["status"]=="comparable" for r in rows) else "incomplete",
                "buckets":rows,"matched_summary":summary,"notes":"Observed file-mtime snapshots; retention, updates and sampling affect counts. No causal or runtime-performance claim."}
    except (KeyError,TypeError,AttributeError) as exc:raise ValueError("Invalid history snapshot") from exc

def export_attempt_history_trend(baseline,current,*,min_bucket_coverage=None,min_retried_runs=None,min_matched_run_coverage=None):
    """Compact fixed UTC epoch buckets; missing observations remain null."""
    if min_bucket_coverage is not None and (type(min_bucket_coverage) not in (int,float) or not math.isfinite(min_bucket_coverage) or not 0<=min_bucket_coverage<=1):raise ValueError("Invalid coverage floor")
    if min_retried_runs is not None and (type(min_retried_runs) is not int or min_retried_runs<1):raise ValueError("Invalid observation floor")
    if min_matched_run_coverage is not None and (type(min_matched_run_coverage) not in (int,float) or not math.isfinite(min_matched_run_coverage) or not 0<=min_matched_run_coverage<=1):raise ValueError("Invalid matched run coverage")
    comparison=compare_attempt_history_snapshots(baseline,current)
    evidence=comparison["matched_summary"];reasons=[]
    if min_bucket_coverage is not None and (evidence["bucket_coverage"] is None or evidence["bucket_coverage"]<min_bucket_coverage):reasons.append("bucket_coverage_below_floor")
    if min_retried_runs is not None and any(evidence[k]["retried_terminal_runs"]<min_retried_runs for k in ("baseline","current")):reasons.append("retried_runs_below_floor")

    if min_matched_run_coverage is not None and any(evidence[k]["observed_run_coverage"] is None or evidence[k]["observed_run_coverage"]<min_matched_run_coverage for k in ("baseline","current")):reasons.append("matched_run_coverage_below_floor")
    _,a=_bucket_index(baseline);_,b=_bucket_index(current)
    def values(row):
        if row is None:return None
        return {"observed_runs":sum(row["runs"].values()),
                "retried_terminal_runs":row["retried_terminal_runs"],
                "recovered_runs":row["recovered_runs"],"recovery_rate":row["recovery_rate"]}
    return {"schema_version":1,"report_type":"attempt_history_trend",
            "bucket_seconds":comparison["bucket_seconds"],"time_basis":"UTC epoch file mtime",
            "status":"incomplete" if reasons else comparison["status"],"coverage":evidence,"evidence_gate":{"reasons":reasons,"min_bucket_coverage":min_bucket_coverage,"min_retried_runs":min_retried_runs,"min_matched_run_coverage":min_matched_run_coverage},
            "buckets":[{"start_epoch":r["start_epoch"],"end_epoch":r["end_epoch"],
                        "status":r["status"],"recovery_rate_delta":r["recovery_rate_delta"],"baseline":values(a.get(r["start_epoch"])),
                        "current":values(b.get(r["start_epoch"]))} for r in comparison["buckets"]]}

def write_attempt_history_comparison(baseline,current,destination,*,compact_trend=False,min_bucket_coverage=None,min_retried_runs=None,min_matched_run_coverage=None):
    dest=Path(destination)
    if dest.resolve() in (Path(baseline).resolve(),Path(current).resolve()):raise ValueError("Output aliases input")
    def read(p):
        with Path(p).open("rb") as f:raw=f.read(16*1024**2+1)
        if len(raw)>16*1024**2:raise ValueError("History report exceeds 16 MiB")
        return json.loads(raw),hashlib.sha256(raw).hexdigest()
    a,ad=read(baseline);b,bd=read(current)
    if not compact_trend and (min_bucket_coverage is not None or min_retried_runs is not None or min_matched_run_coverage is not None):raise ValueError("Evidence gates require compact trend")
    r=export_attempt_history_trend(a,b,min_bucket_coverage=min_bucket_coverage,min_retried_runs=min_retried_runs,min_matched_run_coverage=min_matched_run_coverage) if compact_trend else compare_attempt_history_snapshots(a,b);r.update(baseline_sha256=ad,current_sha256=bd)
    data=json.dumps(r,allow_nan=False,indent=2)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,delete=False,mode="w",encoding="utf-8") as f:tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return r

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","current","destination"):p.add_argument(name,type=Path)
    p.add_argument("--compact-trend",action="store_true")
    p.add_argument("--min-bucket-coverage",type=float);p.add_argument("--min-retried-runs",type=int)
    p.add_argument("--min-matched-run-coverage",type=float)
    a=p.parse_args(argv)
    try:
        r=write_attempt_history_comparison(a.baseline,a.current,a.destination,compact_trend=a.compact_trend,min_bucket_coverage=a.min_bucket_coverage,min_retried_runs=a.min_retried_runs,min_matched_run_coverage=a.min_matched_run_coverage)
        print(json.dumps({"status":r["status"],"buckets":len(r["buckets"])}));return 0 if r["status"]=="comparable" else 3
    except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError):
        print("Invalid history comparison",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
