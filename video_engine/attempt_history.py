"""Bounded read-only aggregation of sanitized per-run attempt records."""
import json,os,stat,math
from .attempt_log_retention import _NAME,_TERMINAL

def summarize_attempt_history(directory,*,max_entries=10000):
    """Return aggregate observations, never raw log names, IDs, paths or messages."""
    if type(max_entries) is not int or not 1<=max_entries<=100000:raise ValueError("Invalid scan bound")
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
            for category,duration,delay in parsed:attempts[category]+=1;elapsed+=duration;backoff+=delay
    return {"schema_version":1,"read_only":True,"runs":runs,"attempts":attempts,"ignored_entries":ignored,
            "retention_diagnostics":diagnostics,"recorded_attempt_seconds":elapsed,"planned_backoff_seconds":backoff}
