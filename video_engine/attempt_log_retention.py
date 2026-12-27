"""Read-only, bounded retention planning for per-run render attempt logs."""
import json
import math
import os
from pathlib import Path
import re
import stat
import time

_NAME=re.compile(r"render-attempt-([0-9a-f]{32})\.json\Z")
_TERMINAL={"completed","encoder_failure","cancelled","lease_lost","other_failure"}

def plan_attempt_log_retention(directory,*,keep=20,min_age_seconds=86400,max_entries=10000,now=None):
    """List old finalized logs eligible for cleanup; never delete or mutate.

    Preserve newest keep valid finalized logs, all active/unknown logs, and
    all foreign or non-regular entries. Age is based on filesystem mtime.
    If the directory exceeds the scan bound, raise instead of issuing a plan.
    """
    if type(keep) is not int or keep<0 or type(max_entries) is not int or not 1<=max_entries<=100000:raise ValueError("Invalid retention limits")
    now=time.time() if now is None else now
    if not math.isfinite(now) or not math.isfinite(min_age_seconds) or min_age_seconds<0:raise ValueError("Invalid retention age")
    root=Path(directory);valid=[];ignored=0
    with os.scandir(root) as entries:
        for i,entry in enumerate(entries,1):
            if i>max_entries:raise ValueError("Retention scan limit exceeded")
            match=_NAME.fullmatch(entry.name)
            if not match or not entry.is_file(follow_symlinks=False):ignored+=1;continue
            try:
                st=entry.stat(follow_symlinks=False)
                if not stat.S_ISREG(st.st_mode) or st.st_size>1048576:ignored+=1;continue
                # Refuse symlinks replaced between scan and open where supported.
                fd=os.open(entry.path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
                with os.fdopen(fd,"rb") as f:
                    opened=os.fstat(f.fileno())
                    if not stat.S_ISREG(opened.st_mode) or (opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns)!=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns):ignored+=1;continue
                    raw=f.read(1048577)
                if len(raw)>1048576:ignored+=1;continue
                obj=json.loads(raw)
                if not isinstance(obj,dict) or type(obj.get("schema_version")) is not int or obj["schema_version"]!=1 or obj.get("run_id")!=match[1] or obj.get("status") not in _TERMINAL or not isinstance(obj.get("attempts"),list):ignored+=1;continue
            except (OSError,ValueError,TypeError):ignored+=1;continue
            valid.append({"name":entry.name,"size_bytes":st.st_size,"mtime_ns":st.st_mtime_ns,"status":obj["status"]})
    valid.sort(key=lambda row:(row["mtime_ns"],row["name"]),reverse=True)
    candidates=[row for row in valid[keep:] if now-row["mtime_ns"]/1e9>=min_age_seconds]
    return {"dry_run":True,"finalized_logs":len(valid),"ignored_entries":ignored,
            "retained_logs":len(valid)-len(candidates),"candidate_bytes":sum(r["size_bytes"] for r in candidates),
            "candidates":candidates}
