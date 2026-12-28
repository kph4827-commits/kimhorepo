"""Rank a bounded local benchmark report without encoding again.

Exit 0 measured ranking, 3 timing inconclusive, 2 invalid input.
"""
import argparse,hashlib,json,sys
from pathlib import Path
from .benchmark_ranking import rank_benchmark_profiles
from .benchmark_report import _atomic_report
from .benchmark_regression import _mode

def write_benchmark_ranking(source,destination,*,max_relative_mad=.1):
    source=Path(source).resolve(strict=True);dest=Path(destination)
    if source==dest.resolve():raise ValueError("Output aliases input")
    with source.open("rb") as f:raw=f.read(16*1024**2+1)
    if len(raw)>16*1024**2:raise ValueError("Benchmark report exceeds 16 MiB")
    report=json.loads(raw);scenes=report["scenes"]
    if not isinstance(scenes,list) or not 1<=len(scenes)<=12:raise ValueError("Expected 1–12 scenes")
    if len({s["name"] for s in scenes})!=len(scenes):raise ValueError("Duplicate scene name")
    for scene in scenes:
        rows=scene["measurements"]
        if not isinstance(rows,list) or not 2<=len(rows)<=16:raise ValueError("Expected 2–16 profiles per scene")
        for row in rows:
            p=row["profile"]
            if type(p["crf"]) is not int or not 0<=p["crf"]<=51 or not isinstance(p["preset"],str) or not 1<=len(p["preset"])<=32:raise ValueError("Invalid encoding profile")
    if not isinstance(report.get("environment"),dict) or not report["environment"]:raise ValueError("Missing benchmark environment")
    result=rank_benchmark_profiles(report,max_relative_mad=max_relative_mad)
    payload={"schema_version":1,"report_type":"benchmark_ranking","source_sha256":hashlib.sha256(raw).hexdigest(),
             "input_mode":_mode(report),"environment":report["environment"],"max_relative_mad":max_relative_mad,
             "status":"inconclusive" if result["timing_inconclusive"] else "measured","result":result}
    return _atomic_report(payload,dest)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("destination",type=Path)
    p.add_argument("--max-relative-mad",type=float,default=.1);a=p.parse_args(argv)
    try:
        r=write_benchmark_ranking(a.source,a.destination,max_relative_mad=a.max_relative_mad)
        print(json.dumps({"status":r["status"],"profiles":len(r["result"]["profiles"]),"frontier":r["result"]["frontier"]}))
        return 3 if r["status"]=="inconclusive" else 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError,OverflowError) as exc:
        print("Benchmark ranking error: "+str(exc),file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
