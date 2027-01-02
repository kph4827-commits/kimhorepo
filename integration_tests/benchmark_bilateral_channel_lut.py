"""Previous generic-axis LUT versus direct-channel LUT on deterministic HD RGB.
Each variant runs in a fresh process, three iterations. RSS includes process overhead.
"""
import hashlib,json,resource,statistics,subprocess,sys,time,math
import numpy as np
from PIL import Image
from video_engine.blender_smoke import _bilateral_denoise_image

def baseline(im,sigma,*,stripe_rows=64):
    """Bounded 3x3 edge-aware RGB filtering; keep alpha and use a 256-entry range LUT."""
    import numpy as np
    from PIL import Image
    if type(sigma) not in (int,float) or not math.isfinite(sigma) or not 1<=sigma<=80:raise ValueError("Invalid bilateral denoise setting")
    if type(stripe_rows) is not int or not 1<=stripe_rows<=256:raise ValueError("Invalid bilateral stripe size")
    rgb=np.asarray(im if im.mode=="RGB" else im.convert("RGB"),dtype=np.uint8)
    h,w=rgb.shape[:2]
    padded=np.pad(rgb,((1,1),(1,1),(0,0)),mode="edge")
    out=np.empty_like(rgb)
    scale=2*float(sigma)**2
    # Integer RGB differences have only 256 possible values. Do exp once per
    # value, not once per neighbor pixel, and reuse the same table in each stripe.
    levels=np.arange(256,dtype=np.float32)
    ranges=np.exp(-(levels*levels)/scale)
    cross=ranges*.5;corner=ranges*.25
    offsets=tuple((dy,dx,cross if dy==0 or dx==0 else corner) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx)
    for top in range(0,h,stripe_rows):
        end=min(h,top+stripe_rows)
        center=rgb[top:end].astype(np.float32)
        accum=center.copy()
        weights=np.ones((end-top,w),dtype=np.float32)
        for dy,dx,table in offsets:
            neighbor=padded[top+1+dy:end+1+dy,1+dx:w+1+dx].astype(np.float32)
            delta=np.max(np.abs(neighbor-center),axis=2).astype(np.uint8)
            factor=table[delta]
            weights+=factor
            accum+=neighbor*factor[...,None]
        out[top:end]=np.rint(accum/weights[...,None]).clip(0,255).astype(np.uint8)
    result=Image.fromarray(out,"RGB")
    if im.mode=="RGBA":result.putalpha(im.getchannel("A"))
    return result

if len(sys.argv)>1:
    name=sys.argv[1]
    im=Image.fromarray(np.random.default_rng(2026).integers(0,256,(1080,1920,3),dtype=np.uint8))
    runs=[];digest=None
    fn=baseline if name=="generic16" else _bilateral_denoise_image
    for _ in range(3):
        t=time.perf_counter();result=fn(im,35,stripe_rows=16);runs.append(time.perf_counter()-t)
        h=hashlib.sha256(result.tobytes()).hexdigest();assert digest is None or h==digest;digest=h
    print(json.dumps({"variant":name,"median_seconds":round(statistics.median(runs),4),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"sha256":digest}))
else:
    rows=[json.loads(subprocess.check_output([sys.executable,__file__,name],text=True)) for name in ("generic16","channel16")]
    assert len({r["sha256"] for r in rows})==1
    print(json.dumps(rows))
