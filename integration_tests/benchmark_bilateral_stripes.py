"""Compare the previous exponential filter to the new LUT on a deterministic HD image.

Each variant runs in a fresh process and calculates identical output hashes.
Peak RSS includes process overhead; timing is a small synthetic workload, not renderer speed.
"""
import hashlib,json,resource,statistics,subprocess,sys,time
import numpy as np
from PIL import Image
from video_engine.blender_smoke import _bilateral_denoise_image

def baseline(im,sigma):
    rgb=np.asarray(im.convert("RGB"),dtype=np.uint8)
    h,w=rgb.shape[:2];padded=np.pad(rgb,((1,1),(1,1),(0,0)),mode="edge");out=np.empty_like(rgb)
    scale=2*float(sigma)**2
    for top in range(0,h,64):
        end=min(h,top+64);center=rgb[top:end].astype(np.float32);accum=center.copy()
        weights=np.ones((end-top,w),dtype=np.float32)
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if not (dy or dx):continue
                neighbor=padded[top+1+dy:end+1+dy,1+dx:w+1+dx].astype(np.float32)
                delta=np.max(np.abs(neighbor-center),axis=2)
                factor=(.5 if dy==0 or dx==0 else .25)*np.exp(-(delta*delta)/scale)
                weights+=factor;accum+=neighbor*factor[...,None]
        out[top:end]=np.rint(accum/weights[...,None]).clip(0,255).astype(np.uint8)
    return Image.fromarray(out,"RGB")

if len(sys.argv)>1:
    name=sys.argv[1]
    im=Image.fromarray(np.random.default_rng(2026).integers(0,256,(1080,1920,3),dtype=np.uint8))
    runs=[];digest=None
    for _ in range(3):
        t=time.perf_counter()
        result=baseline(im,35) if name=="baseline64" else _bilateral_denoise_image(im,35,stripe_rows=16 if name=="lut16" else 64)
        runs.append(time.perf_counter()-t)
        h=hashlib.sha256(result.tobytes()).hexdigest()
        assert digest is None or digest==h
        digest=h
    print(json.dumps({"variant":name,"median_seconds":round(statistics.median(runs),4),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"sha256":digest}))
else:
    rows=[json.loads(subprocess.check_output([sys.executable,__file__,name],text=True)) for name in ("baseline64","lut64","lut16")]
    assert len({r["sha256"] for r in rows})==1
    print(json.dumps(rows))
