"""Bounded deterministic CPU encoding benchmark command.

Run with python -m video_engine.benchmark_cli. Exit 0: stable measurement,
2: invalid input/execution error, 3: inconclusive, 4: regression.
Optional baseline comparison uses matching input and environment identity.
"""
import argparse
import hashlib
from tempfile import TemporaryDirectory
import json
import sys
import subprocess
from pathlib import Path
from .benchmark_report import run_stable_benchmark_report
from .encoding_suite import BenchmarkScene
from .encode import CPUEncodingProfile

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--width",type=int,default=320)
    parser.add_argument("--height",type=int,default=180)
    parser.add_argument("--frames",type=int,default=24)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--crf",type=int,default=23)
    parser.add_argument("--preset",default="medium")
    parser.add_argument("--repetitions",type=int,default=3)
    parser.add_argument("--max-suites",type=int,default=3)
    parser.add_argument("--max-relative-mad",type=float,default=.1)
    parser.add_argument("--time-budget",type=float)
    parser.add_argument("--scene-manifest",type=Path)
    parser.add_argument("--cache-mib",type=int,default=0)
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--max-time-increase",type=float,default=.2)
    parser.add_argument("--max-size-increase",type=float,default=.1)
    parser.add_argument("--max-mse-increase",type=float,default=1.)
    args=parser.parse_args(argv)
    try:
        w,h,n=args.width,args.height,args.frames
        if not (2<=w<=1280 and 2<=h<=720 and w%2==h%2==0 and 1<=n<=120 and 1<=args.fps<=60 and 3<=args.repetitions<=10):
            raise ValueError("CLI bounds: even dimensions <=1280x720, 1–120 frames, 1–60 fps, 3–10 repetitions")
        profile=CPUEncodingProfile(args.crf,args.preset)
        def frames():
            from PIL import Image,ImageDraw
            for i in range(n):
                image=Image.new("RGBA",(w,h),(18,40,70,255))
                draw=ImageDraw.Draw(image)
                box=max(1,min(w,h)//4)
                x=i*7%max(1,w-box);y=i*3%max(1,h-box)
                draw.rectangle((x,y,x+box-1,y+box-1),fill=(220,80,40,255))
                yield image.tobytes()
        scene=BenchmarkScene("synthetic-moving-box-v1",frames,w,h,args.fps)
        scenes=[scene];limit=n;protected=set();baseline=None;manifest_digest=None;manifest_details={}
        if not 0<=args.cache_mib<=128 or (args.cache_mib and args.scene_manifest is None):raise ValueError("Cache requires a manifest and 0–128 MiB")
        if args.scene_manifest is not None:
            from .benchmark_manifest import load_benchmark_manifest
            if args.scene_manifest.stat().st_size>65536:raise ValueError("Manifest too large")
            manifest_digest=hashlib.sha256(args.scene_manifest.read_bytes()).hexdigest()
            scenes,protected=load_benchmark_manifest(args.scene_manifest,cache_bytes=args.cache_mib*1024**2,details=manifest_details);limit=120
            if hashlib.sha256(args.scene_manifest.read_bytes()).hexdigest()!=manifest_digest:raise ValueError("Manifest changed during preflight")
        if args.baseline is not None:
            b=args.baseline.resolve(strict=True);protected.add(b)
            if b.stat().st_size>16*1024**2:raise ValueError("Baseline report too large")
            baseline=json.loads(b.read_text(encoding="utf-8"))
        if args.destination.resolve() in protected:raise ValueError("Report destination aliases input")
        def run(dest):
            return run_stable_benchmark_report(scenes,[profile],dest,repetitions=args.repetitions,max_frames=limit,
                max_relative_mad=args.max_relative_mad,max_suites=args.max_suites,time_budget_seconds=args.time_budget)
        staged=baseline is not None or args.scene_manifest is not None
        if staged:
            with TemporaryDirectory(dir=args.destination.parent) as d:report=run(Path(d)/"staged.json")
        else:report=run(args.destination)
        if manifest_digest is not None:
            if hashlib.sha256(args.scene_manifest.read_bytes()).hexdigest()!=manifest_digest:raise ValueError("Manifest changed during benchmark")
            report["manifest_provenance"]={"sha256":manifest_digest,"scene_count":len(scenes),**manifest_details}

        output={"stability":report["stability"]}
        code=0 if report["stability"]["status"]=="stable" else 3
        if baseline is not None:
            from .benchmark_regression import compare_benchmark_reports
            comparison=compare_benchmark_reports(baseline,report,max_time_increase=args.max_time_increase,
                max_size_increase=args.max_size_increase,max_mse_increase=args.max_mse_increase,max_relative_mad=args.max_relative_mad)
            output["comparison"]=comparison
            if any(row["regressions"] for row in comparison["comparisons"]):code=4
            elif not comparison["passed"]:code=3
        if staged:
            from .benchmark_report import _atomic_report
            if baseline is not None:report["baseline_comparison"]=comparison
            _atomic_report(report,args.destination)
        print(json.dumps(output,allow_nan=False))
        return code
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        print(f"Benchmark error: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
