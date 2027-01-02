"""Reproducible local smoke benchmark for budgeted image-to-MP4 rendering.

Run from project root: python -m scripts.benchmark_budgeted --width 3840 --height 2160
Uses temporary original synthetic image/video and never stores a test artifact.
"""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image,ImageDraw
from video_engine.project import make_movie
from video_engine.render_budgeted import plan_buffers


def benchmark(width,height,frames=2,fps=2,memory_mib=768,tile_rows=None,workers=1):
    if type(frames) is not int or frames<1 or type(fps) is not int or fps<1:
        raise ValueError("Positive frame count and fps required")
    im=Image.new("RGB",(320,180),(22,26,56))
    draw=ImageDraw.Draw(im)
    draw.rectangle((20,20,140,140),fill=(215,120,30))
    draw.ellipse((180,30,260,110),fill=(30,210,160))
    budget=memory_mib*1024**2
    plan=plan_buffers(width,height,budget,cpu_limit=workers,scratch_buffers=12)
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"smoke.mp4"
        # nextafter avoids a one-frame overflow from floating point multiplication.
        from math import nextafter
        n=make_movie([im],p,width=width,height=height,fps=fps,
            seconds=nextafter(frames/fps,0),transition=0,budgeted=True,cpu_limit=workers,memory_bytes=budget,tile_rows=tile_rows)
        args=["ffprobe","-v","error","-select_streams","v:0","-show_entries",
              "stream=codec_name,width,height,pix_fmt,nb_frames","-of","json",str(p)]
        stream=json.loads(subprocess.check_output(args))["streams"][0]
        if n!=frames or int(stream["nb_frames"])!=frames or (stream["width"],stream["height"])!=(width,height):
            raise RuntimeError("Unexpected encoded dimensions or frame count")
        result={"resolution":f"{width}x{height}","frames":n,"tile_rows":tile_rows,"workers":plan.workers,
                "seconds":round(time.perf_counter()-start,3),"bytes":p.stat().st_size,
                "estimated_buffers_mib":round(plan.estimated_bytes/1024**2,2),"stream":stream}
        try:
            import resource,sys
            if sys.platform.startswith("linux"):
                result["python_peak_rss_mib"]=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2)
        except ImportError:
            pass
        return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--width",type=int,default=1920)
    parser.add_argument("--height",type=int,default=1080)
    parser.add_argument("--frames",type=int,default=2)
    parser.add_argument("--fps",type=int,default=2)
    parser.add_argument("--memory-mib",type=int,default=768)
    parser.add_argument("--tile-rows",type=lambda x:x if x=="auto" else int(x))
    parser.add_argument("--workers",type=int,default=1)
    args=parser.parse_args()
    print(json.dumps(benchmark(args.width,args.height,args.frames,args.fps,args.memory_mib,args.tile_rows,args.workers),indent=2))

if __name__=="__main__":
    main()
