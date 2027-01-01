"""Persist unfinished goals only. No credentials, approvals, or executable commands."""
import json,os,uuid
from pathlib import Path

def load(root):
    path=Path(root)/"unfinished.json"
    try:
        if path.is_symlink() or path.stat().st_size>160000:raise ValueError()
        data=json.loads(path.read_text(encoding="utf8"))
        remaining,failed,offline=data["remaining"],data["failed"],data["offline"]
        if type(offline)!=bool or not all(isinstance(x,list) for x in (remaining,failed)):raise ValueError()
        goals=remaining+failed
        if len(goals)>50 or not all(isinstance(x,str) and x.strip() and "\n" not in x for x in goals) or len("\n".join(goals))>12000:raise ValueError()
        return remaining,failed,offline
    except (OSError,ValueError,KeyError,TypeError):return [],[],False

def write(root,remaining,failed,offline):
    path=Path(root)/"unfinished.json"
    if not remaining and not failed:
        path.unlink(missing_ok=True)
        return
    tmp=path.with_suffix("."+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(dict(remaining=remaining,failed=failed,offline=offline),f,ensure_ascii=False)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
