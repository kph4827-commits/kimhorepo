"""Bounded local PNG scene manifests for CPU benchmark input."""
import json
import hashlib
from pathlib import Path
from math import isfinite
from PIL import Image
from .encoding_suite import BenchmarkScene

def load_benchmark_manifest(manifest):
    """Resolve only PNG paths within the manifest directory, never URLs.

    Frames are read afresh for every trial, so the benchmark input digest
    detects changes. Return scenes and protected source paths.
    """
    path=Path(manifest).resolve(strict=True);root=path.parent
    if path.stat().st_size>65536:raise ValueError("Manifest exceeds 64 KiB")
    obj=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj,dict) or not isinstance(obj.get("scenes"),list) or not 1<=len(obj["scenes"])<=4:raise ValueError("Expected 1–4 scenes")
    seen=set();scenes=[];sources={path};total=0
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
        hashes=[hashlib.sha256(first).digest()]
        for p in paths[1:]:
            hashes.append(hashlib.sha256(image_at(p,geometry)[1]).digest())
        def frames(paths=tuple(paths),geometry=geometry,hashes=tuple(hashes)):
            for p,expected in zip(paths,hashes):
                if p.resolve(strict=True)!=p:raise ValueError("Frame path changed")
                raw=image_at(p,geometry)[1]
                if hashlib.sha256(raw).digest()!=expected:raise ValueError("Frame changed since preflight")
                yield raw
        scenes.append(BenchmarkScene(name,frames,*geometry,fps))
    return tuple(scenes),sources
