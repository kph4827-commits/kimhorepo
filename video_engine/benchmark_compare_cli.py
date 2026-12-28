"""Offline CPU benchmark report comparison. No new encodes.

Exit 0 pass, 2 invalid/incompatible, 3 inconclusive, 4 regression.
"""
import argparse,json,sys
from pathlib import Path
from .benchmark_report import _atomic_report
from .benchmark_regression import compare_benchmark_reports,_mode

def read_report(path):
    with Path(path).open("rb") as f:raw=f.read(16*1024**2+1)
    if len(raw)>16*1024**2:raise ValueError("Benchmark report exceeds 16 MiB")
    return json.loads(raw)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","current","destination"):p.add_argument(name,type=Path)
    p.add_argument("--max-time-increase",type=float,default=.2)
    p.add_argument("--max-size-increase",type=float,default=.1)
    p.add_argument("--max-mse-increase",type=float,default=1.)
    p.add_argument("--max-relative-mad",type=float,default=.1)
    p.add_argument("--time-noise-seconds",type=float,default=0.)
    a=p.parse_args(argv)
    try:
        if a.destination.resolve() in (a.baseline.resolve(),a.current.resolve()):raise ValueError("Output aliases input")
        baseline,current=read_report(a.baseline),read_report(a.current)
        gates={k:getattr(a,k) for k in ("max_time_increase","max_size_increase","max_mse_increase","max_relative_mad","time_noise_seconds")}
        result=compare_benchmark_reports(baseline,current,**gates)
        code=4 if any(r["regressions"] for r in result["comparisons"]) else 3 if not result["passed"] else 0
        payload={"schema_version":1,"report_type":"benchmark_comparison","input_mode":_mode(current),
                 "gates":gates,"status":{0:"pass",3:"inconclusive",4:"regression"}[code],"result":result}
        _atomic_report(payload,a.destination)
        print(json.dumps({"status":payload["status"],"pairs":len(result["comparisons"])}))
        return code
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as exc:
        print(f"Benchmark comparison error: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
