"""Inspect source pins and optionally create a new, explicitly refreshed manifest."""
import argparse,hashlib,json,os,re,sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from .quality_batch import _report_bytes

def refresh_quality_manifest(source,*,refresh_to=None):
    source=Path(source).resolve(strict=True);root=source.parent
    with source.open("rb") as f:raw=f.read(65537)
    if len(raw)>65536:raise ValueError("Manifest too large")
    obj=json.loads(raw);cases=obj["cases"]
    if obj.get("schema_version")!=1 or not isinstance(cases,list) or not 1<=len(cases)<=12:raise ValueError("Expected pinned manifest")
    changes=[];names=set();protected={source};new_cases=[]
    dest=Path(refresh_to) if refresh_to is not None else None
    if dest is not None and (dest.parent.resolve()!=root or dest.exists() or dest.is_symlink()):raise ValueError("Refresh requires distinct new manifest in same directory")
    for item in cases:
        name=item["name"];pins=item["source_pins"];label=item.get("label")
        if not isinstance(name,str) or not name.strip() or name in names or (label is not None and (not isinstance(label,str) or not label.strip() or len(label)>120)):raise ValueError("Invalid case")
        names.add(name)
        if not isinstance(pins,dict) or set(pins)!={"baseline","current"} or any(v is not None and (not isinstance(v,str) or not re.fullmatch("[0-9a-f]{64}",v)) for v in pins.values()):raise ValueError("Invalid source pins")
        observed={};states={}
        for side in ("baseline","current"):
            val=item[side]
            if not isinstance(val,str) or Path(val).is_absolute():raise ValueError("Invalid source path")
            original=root/val;resolved=original.resolve()
            if not resolved.is_relative_to(root) or original.is_symlink() or any(p.is_symlink() for p in original.parents if p!=root and p.is_relative_to(root)):raise ValueError("Source escapes root or uses symlink")
            if resolved==source:raise ValueError("Manifest aliases input")
            protected.add(resolved)
            if resolved.exists():observed[side]=_report_bytes(resolved)[1]
            else:observed[side]=None
            old,new=pins[side],observed[side]
            states[side]="unchanged" if old==new else "appeared" if old is None else "missing" if new is None else "changed"
        changes.append({"case":name,"sides":states,"changed":any(v!="unchanged" for v in states.values())})
        new_cases.append(dict(item,source_pins=observed))
    count=sum(c["changed"] for c in changes)
    if dest is not None:
        if dest.resolve() in protected:raise ValueError("Refresh output aliases source")
        data=json.dumps(dict(obj,cases=new_cases),ensure_ascii=False,allow_nan=False,indent=2)+"\n"
        if len(data.encode("utf-8"))>65536:raise ValueError("Refreshed manifest too large")
        tmp=None
        try:
            with NamedTemporaryFile(dir=root,delete=False,mode="w",encoding="utf-8") as f:tmp=Path(f.name);f.write(data)
            # Publish atomically without replacing an existing file even if created during scan.
            os.link(tmp,dest)
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
    return {"manifest_sha256":hashlib.sha256(raw).hexdigest(),"changed_cases":count,"cases":changes,"refreshed":dest is not None}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("--refresh-to",type=Path);a=p.parse_args(argv)
    try:
        r=refresh_quality_manifest(a.source,refresh_to=a.refresh_to);print(json.dumps(r,ensure_ascii=False));return 0 if r["refreshed"] or not r["changed_cases"] else 3
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        print("Invalid pinned manifest or refresh destination",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
