"""Bounded deterministic CPU encoding benchmark command.

Run with python -m video_engine.benchmark_cli. Exit 0: stable measurement,
2: invalid input/execution error, 3: inconclusive. Stability is not a
performance-regression verdict.
"""
import argparse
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
        report=run_stable_benchmark_report([scene],[profile],args.destination,repetitions=args.repetitions,max_frames=n,
            max_relative_mad=args.max_relative_mad,max_suites=args.max_suites,time_budget_seconds=args.time_budget)
        print(json.dumps(report["stability"],allow_nan=False))
        return 0 if report["stability"]["status"]=="stable" else 3
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        print(f"Benchmark error: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
