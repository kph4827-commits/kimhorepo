"""Bounded read-only aggregation of sanitized per-run attempt records."""
import json,os,stat,math
from pathlib import Path
from tempfile import NamedTemporaryFile
from .attempt_log_retention import _NAME,_TERMINAL

def summarize_attempt_history(directory,*,max_entries=10000,since_epoch=None,until_epoch=None,bucket_seconds=None):
    """Return aggregate observations, never raw log names, IDs, paths or messages."""
    if type(max_entries) is not int or not 1<=max_entries<=100000:raise ValueError("Invalid scan bound")
    for bound in (since_epoch,until_epoch):
        if bound is not None and (type(bound) not in (int,float) or not math.isfinite(bound)):raise ValueError("Invalid mtime bound")
    if since_epoch is not None and until_epoch is not None and since_epoch>=until_epoch:raise ValueError("Invalid mtime window")
    if bucket_seconds is not None and (type(bucket_seconds) is not int or not 60<=bucket_seconds<=30*86400):raise ValueError("Invalid bucket seconds")
    buckets={}
    outside=recovered=eligible=0
    categories=sorted(_TERMINAL|{"running","retry_wait"})
    runs=dict.fromkeys(categories,0);attempts=dict.fromkeys(sorted(_TERMINAL),0)
    elapsed=0.;backoff=0.;ignored=0;diagnostics={"available":0,"unavailable":0,"absent":0}
    with os.scandir(directory) as entries:
        for i,entry in enumerate(entries,1):
            if i>max_entries:raise ValueError("History scan limit exceeded")
            match=_NAME.fullmatch(entry.name)
            if not match or not entry.is_file(follow_symlinks=False):ignored+=1;continue
            try:
                expected=entry.stat(follow_symlinks=False)
                if (since_epoch is not None and expected.st_mtime<since_epoch) or (until_epoch is not None and expected.st_mtime>=until_epoch):
                    outside+=1;continue
                if expected.st_size>1048576:raise ValueError("Oversized log")
                fd=os.open(entry.path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
                with os.fdopen(fd,"rb") as f:
                    before=os.fstat(f.fileno())
                    identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
                    if not stat.S_ISREG(before.st_mode) or identity(before)!=identity(expected):raise ValueError("Log replaced")
                    raw=f.read(1048577)
                    if identity(os.fstat(f.fileno()))!=identity(before) or len(raw)>1048576:raise ValueError("Log changed")
                row=json.loads(raw);status=row["status"];records=row["attempts"]
                if type(row["schema_version"]) is not int or row["schema_version"]!=1 or row["run_id"]!=match[1] or status not in runs or not isinstance(records,list) or len(records)>5:raise ValueError("Invalid log")
                parsed=[]
                for k,r in enumerate(records,1):
                    category=r["status"];duration=r["elapsed_seconds"];delay=r["backoff_seconds"]
                    if type(r["attempt"]) is not int or r["attempt"]!=k or category not in attempts or any(type(x) not in (int,float) or not math.isfinite(x) or x<0 or x>86400 for x in (duration,delay)):raise ValueError("Invalid attempt")
                    parsed.append((category,duration,delay))
                last=parsed[-1][0] if parsed else None
                if status=="completed" and last!="completed":raise ValueError("Inconsistent completed log")
                if status in ("retry_wait","encoder_failure") and last!="encoder_failure":raise ValueError("Inconsistent retry log")
                if status=="running" and parsed:raise ValueError("Inconsistent running log")
                if status in ("cancelled","lease_lost","other_failure") and last not in (status,"encoder_failure"):raise ValueError("Inconsistent terminal log")
                diagnostic=row.get("retention_diagnostics")
                d="absent" if diagnostic is None else diagnostic.get("status")
                if d not in diagnostics:raise ValueError("Invalid diagnostics")
            except (OSError,ValueError,KeyError,AttributeError,TypeError):ignored+=1;continue
            runs[status]+=1;diagnostics[d]+=1
            retried=status in _TERMINAL and len(parsed)>=2 and any(p[0]=="encoder_failure" for p in parsed[:-1])
            if retried:eligible+=1;recovered+=status=="completed"
            if bucket_seconds is not None:
                start=math.floor(expected.st_mtime/bucket_seconds)*bucket_seconds
                b=buckets.setdefault(start,{"start_epoch":start,"end_epoch":start+bucket_seconds,"runs":dict.fromkeys(categories,0),"retried_terminal_runs":0,"recovered_runs":0})
                if len(buckets)>1000:raise ValueError("History bucket limit exceeded")
                b["runs"][status]+=1
                if retried:b["retried_terminal_runs"]+=1;b["recovered_runs"]+=status=="completed"
            for category,duration,delay in parsed:attempts[category]+=1;elapsed+=duration;backoff+=delay
    for b in buckets.values():
        n=b["retried_terminal_runs"];b["recovery_rate"]=b["recovered_runs"]/n if n else None
    return {"schema_version":1,"read_only":True,
            "bucket_seconds":bucket_seconds,"mtime_buckets":[buckets[k] for k in sorted(buckets)],
            "mtime_window":{"since_inclusive":since_epoch,"until_exclusive":until_epoch,"outside_entries":outside},
            "retried_terminal_runs":eligible,"recovered_runs":recovered,"recovery_rate":recovered/eligible if eligible else None,"runs":runs,"attempts":attempts,"ignored_entries":ignored,
            "retention_diagnostics":diagnostics,"recorded_attempt_seconds":elapsed,"planned_backoff_seconds":backoff}


def write_attempt_history_report(directory,destination,**options):
    """Atomically export a sanitized snapshot outside the scanned directory."""
    root=Path(directory).resolve(strict=True);dest=Path(destination)
    if dest.resolve().is_relative_to(root):raise ValueError("Report must be outside history directory")
    result=summarize_attempt_history(root,**options)
    data=json.dumps(result,allow_nan=False,indent=2)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return result
