"""Compare two bounded local quality JSON reports and atomically export decisions.

Exit 0 pass, 2 invalid or incompatible input, 3 unverified coverage,
4 observed quality/metric failure.
"""
import argparse,json,sys
from pathlib import Path
from .quality_report import write_quality_regression_report

def read_report(path):
    path=Path(path)
    with path.open("rb") as f:raw=f.read(16*1024**2+1)
    if len(raw)>16*1024**2:raise ValueError("Quality report exceeds 16 MiB")
    return json.loads(raw)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("baseline","current","destination"):p.add_argument(field,type=Path)
    p.add_argument("--max-mae-increase",type=float)
    p.add_argument("--max-timing-increase-ms",type=float)
    p.add_argument("--max-gap-increase-ms",type=float)
    a=p.parse_args(argv)
    try:
        if a.destination.resolve() in (a.baseline.resolve(),a.current.resolve()):raise ValueError("Output aliases input")
        baseline,current=read_report(a.baseline),read_report(a.current)
        report=write_quality_regression_report(baseline,current,a.destination,max_mae_increase=a.max_mae_increase,
            max_timing_increase_ms=a.max_timing_increase_ms,max_gap_increase_ms=a.max_gap_increase_ms)
        result=report["result"];comp=current["comparison"]
        failed=bool(comp["timing_bad_frames"] or comp["pixel_bad_frames"] or comp.get("structural_bad_frames",0) or comp["reference_gaps"]["excess_intervals"] or any(r["regressions"] for r in result["metric_deltas"]))
        code=0 if result["passed"] else 4 if failed else 3
        print(json.dumps({"status":{0:"pass",3:"inconclusive",4:"failure"}[code],"passed":result["passed"]}))
        return code
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        print(f"Quality comparison error: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
