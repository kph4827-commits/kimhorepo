"""Bounded local PNG scene manifests for CPU benchmark input."""
import json
import hashlib
from pathlib import Path
from math import isfinite
from PIL import Image
from .encoding_suite import BenchmarkScene

def load_benchmark_manifest(manifest,*,cache_bytes=0,details=None):
    """Resolve only PNG paths within the manifest directory, never URLs.

    Frames are read afresh for every trial, so the benchmark input digest
    detects changes. Return scenes and protected source paths.
    """
    if type(cache_bytes) is not int or not 0<=cache_bytes<=128*1024**2:raise ValueError("Invalid preflight cache budget")
    if details is not None and not isinstance(details,dict):raise ValueError("Expected details mapping")
    path=Path(manifest).resolve(strict=True);root=path.parent
    if path.stat().st_size>65536:raise ValueError("Manifest exceeds 64 KiB")
    obj=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj,dict) or not isinstance(obj.get("scenes"),list) or not 1<=len(obj["scenes"])<=4:raise ValueError("Expected 1–4 scenes")
    seen=set();scenes=[];sources={path};total=0;retained=0;summaries=[]
    def image_at(p,geometry=None):
        if p.stat().st_size>16*1024**2:raise ValueError("PNG file too large")
        with Image.open(p) as im:
            w,h=im.size
            if im.format!="PNG" or getattr(im,"n_frames",1)!=1 or not (2<=w<=1280 and 2<=h<=720 and w%2==h%2==0):raise ValueError("Invalid benchmark PNG")
            if geometry is not None and (w,h)!=geometry:raise ValueError("Frame geometry changed")
            return (w,h),im.convert("RGBA").tobytes()
    for row in obj["scenes"]:
        if not isinstance(row,dict):raise ValueError("Invalid scene")
        name=row.get("name");fps=row.get("fps");files=row.get("frames")
        if not isinstance(name,str) or not name.strip() or name in seen or type(fps) not in (int,float) or not isfinite(fps) or not 1<=fps<=60 or not isinstance(files,list) or not files:raise ValueError("Invalid scene settings")
        seen.add(name);total+=len(files)
        if total>120:raise ValueError("Maximum 120 total frames")
        paths=[]
        for file in files:
            if not isinstance(file,str) or Path(file).is_absolute():raise ValueError("Frame paths must be relative")
            p=(root/file).resolve(strict=True)
            if not p.is_relative_to(root) or not p.is_file() or p.suffix.lower()!=".png":raise ValueError("Expected contained local PNG")
            paths.append(p);sources.add(p)
        geometry,first=image_at(paths[0])
        hashes=[];snapshot=[];stats=[]
        for i,p in enumerate(paths):
            before=p.stat()
            raw=first if i==0 else image_at(p,geometry)[1]
            # Re-read first frame in cache mode to bind it to the captured stat.
            if i==0 and cache_bytes:raw=image_at(p,geometry)[1]
            after=p.stat()
            identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
            if identity(before)!=identity(after):raise ValueError("Frame changed during preflight")
            hashes.append(hashlib.sha256(raw).digest());stats.append(identity(after))
            if cache_bytes:
                retained+=len(raw)
                if retained>cache_bytes:raise ValueError("Preflight cache budget exceeded")
                snapshot.append(raw)
        summaries.append({"name":name,"frames":len(paths),"width":geometry[0],"height":geometry[1],"fps":fps,
                          "ordered_frame_digest_sha256":hashlib.sha256(b"".join(hashes)).hexdigest()})
        def frames(paths=tuple(paths),geometry=geometry,hashes=tuple(hashes),snapshot=tuple(snapshot),stats=tuple(stats)):
            for i,(p,expected) in enumerate(zip(paths,hashes)):
                if p.resolve(strict=True)!=p:raise ValueError("Frame path changed")
                if snapshot:
                    st=p.stat()
                    if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=stats[i]:raise ValueError("Cached frame source changed")
                    raw=snapshot[i]
                else:
                    raw=image_at(p,geometry)[1]
                    if hashlib.sha256(raw).digest()!=expected:raise ValueError("Frame changed since preflight")
                yield raw
        scenes.append(BenchmarkScene(name,frames,*geometry,fps))
    if details is not None:details.update(input_mode="cached_preflight" if cache_bytes else "stream",cached_bytes=retained,scenes=summaries)
    return tuple(scenes),sources
