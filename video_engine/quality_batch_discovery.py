"""Build reproducible bounded batch manifests from two local report directories."""
import argparse,json,os,sys,unicodedata
from pathlib import Path
from tempfile import NamedTemporaryFile
from .quality_batch import _report_bytes

def discover_quality_batch(baseline_dir,current_dir,destination,*,max_entries=1000,pin_sources=False,labels=None):
    """Match exact .json names (union, not intersection); never silently drop unpaired reports.

    Both directories must be below the manifest parent. Reject symlink reports,
    case/Unicode-folded name collisions and oversized sets before writing.
    Discovery is nonrecursive and does not certify report contents.
    """
    if type(max_entries) is not int or not 1<=max_entries<=10000:raise ValueError("Invalid scan limit")
    if type(pin_sources) is not bool:raise ValueError("Invalid pin policy")
    labels={} if labels is None else labels
    if not isinstance(labels,dict) or any(not isinstance(v,str) or not v.strip() or len(v)>120 for v in labels.values()):raise ValueError("Invalid case labels")
    dest=Path(destination);root=dest.parent.resolve(strict=True)
    dirs=[]
    for value in (baseline_dir,current_dir):
        path=Path(value)
        resolved=path.resolve(strict=True)
        if path.is_symlink() or not resolved.is_dir() or not resolved.is_relative_to(root) or resolved==root:raise ValueError("Expected report directory below manifest parent")
        if dest.resolve().is_relative_to(resolved):raise ValueError("Manifest output inside source directory")
        dirs.append(resolved)
    if dirs[0]==dirs[1] or dirs[0].is_relative_to(dirs[1]) or dirs[1].is_relative_to(dirs[0]):raise ValueError("Source directories overlap")
    names=set();folded={};scanned=0;discovered=[]
    for directory in dirs:
        found={}
        with os.scandir(directory) as entries:
            for entry in entries:
                scanned+=1
                if scanned>max_entries:raise ValueError("Discovery scan limit exceeded")
                if not entry.name.lower().endswith(".json"):continue
                if not entry.is_file(follow_symlinks=False):raise ValueError("Nonregular report entry")
                if len(entry.name.encode("utf-8"))>255:raise ValueError("Report name too long")
                key=unicodedata.normalize("NFC",entry.name).casefold()
                old=folded.setdefault(key,entry.name)
                if old!=entry.name:raise ValueError("Ambiguous report name collision")
                names.add(entry.name)
                found[entry.name]=_report_bytes(Path(entry.path))[1] if pin_sources else None
                if len(names)>12:raise ValueError("Expected at most 12 report pairs")
        discovered.append(found)
    if not names:raise ValueError("No JSON reports found")
    if not set(labels)<=names:raise ValueError("Label refers to unknown case")
    cases=[{"name":name,"baseline":(dirs[0]/name).relative_to(root).as_posix(),"current":(dirs[1]/name).relative_to(root).as_posix()} for name in sorted(names)]
    for case in cases:
        name=case["name"]
        if name in labels:case["label"]=labels[name]
        if pin_sources:case["source_pins"]={"baseline":discovered[0].get(name),"current":discovered[1].get(name)}
    payload={"schema_version":1,"cases":cases}
    data=json.dumps(payload,ensure_ascii=False,indent=2)+"\n"
    if len(data.encode("utf-8"))>65536:raise ValueError("Manifest too large")
    tmp=None
    try:
        with NamedTemporaryFile(dir=root,delete=False,mode="w",encoding="utf-8") as f:tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return payload

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline_dir","current_dir","destination"):p.add_argument(name,type=Path)
    p.add_argument("--max-entries",type=int,default=1000);p.add_argument("--pin-sources",action="store_true");p.add_argument("--label",action="append",default=[]);a=p.parse_args(argv)
    try:
        labels={}
        for item in a.label:
            name,sep,value=item.partition("=")
            if not sep or name in labels:raise ValueError("Expected unique case=label")
            labels[name]=value
        r=discover_quality_batch(a.baseline_dir,a.current_dir,a.destination,max_entries=a.max_entries,pin_sources=a.pin_sources,labels=labels)
        print(json.dumps({"cases":len(r["cases"])}));return 0
    except (OSError,ValueError,UnicodeError) as exc:
        print("Quality discovery error: "+str(exc),file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
