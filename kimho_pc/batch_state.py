"""Persist unfinished goals and the latest local processing report."""
import json,os,uuid,re

def failure(exc):
    raw=str(exc).strip() or "상세 메시지 없음 · 로컬 설치 상태와 연결을 확인하세요."
    raw=re.sub(r"(?i)https?://[^/\s]*@","https://***@",raw)
    raw=re.sub(r"(?i)(?:gh[pousr]_|github_pat_)\w+|bearer\s+\S+","[숨김]",raw)
    raw=re.sub(r"(?i)\b(?:authorization|password|access_token|token|api[_-]?key)\s*[:=]\s*(?:basic\s+)?[^\s&]+","[숨김]",raw)
    raw=re.sub(r"(?i)https?://[^\s]+","[URL]",raw)
    return f"{type(exc).__name__} · {raw[:1100]}"

from pathlib import Path

def load(root,*,tickets=None,progress=None):
    path=Path(root)/"unfinished.json"
    try:
        if path.is_symlink() or path.stat().st_size>400000:raise ValueError()
        data=json.loads(path.read_text(encoding="utf8"))
        remaining,failed,offline=data["remaining"],data["failed"],data["offline"]
        if type(offline)!=bool or not all(isinstance(x,list) for x in (remaining,failed)):raise ValueError()
        goals=remaining+failed
        if len(goals)>50 or not all(isinstance(x,str) and x.strip() and "\n" not in x for x in goals) or len("\n".join(goals))>12000:raise ValueError()
        if progress is not None and (remaining or failed):
            completed=data.get("completed",0)
            if type(completed) is int and 0<=completed<=50-len(remaining):progress["completed"]=completed
        if tickets is not None and (remaining or failed) and not offline:
            pending=data.get("saved",{})
            if isinstance(pending,dict) and len(pending)<=50 and all(isinstance(k,str) and isinstance(v,str) and len(v)==64 for k,v in pending.items()):
                tickets.update(pending)
        return remaining,failed,offline
    except (OSError,ValueError,KeyError,TypeError):return [],[],False

def atomic_json(path,data):
    tmp=path.with_suffix("."+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(data,f,ensure_ascii=False)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def save_report(root,remaining,failed,completed,rows,results):
    atomic_json(Path(root)/"last-run.json",dict(remaining=remaining,failed=failed,completed=completed,rows=rows[-50:],results=[x[:2500] for x in results[-50:]]))

def load_report(root,remaining,failed,progress):
    rows,results=_report(Path(root)/"last-run.json",remaining,failed,progress)
    if failed and not rows:
        rows,_=_report(Path(root)/"unfinished.json",remaining,failed,progress)
    return rows,results

def _report(path,remaining,failed,progress):
    try:
        if path.is_symlink() or path.stat().st_size>1200000:return [],[]
        data=json.loads(path.read_text(encoding="utf8"))
        if data["remaining"]!=remaining or data["failed"]!=failed:return [],[]
        completed=data["completed"];rows=data["rows"];results=data["results"]
        if type(completed)!=int or not 0<=completed<=50-len(remaining) or len(failed)>completed:return [],[]
        if remaining and completed!=progress["completed"]:return [],[]
        if not isinstance(rows,list) or len(rows)>completed or not isinstance(results,list) or len(results)>completed:return [],[]
        if not all(isinstance(r,dict) and all(isinstance(r.get(k),str) and len(r[k])<=2000 for k in ("task","file","status","note","time")) for r in rows):return [],[]
        if not all(isinstance(r,str) and len(r)<=2500 for r in results):return [],[]
        progress["completed"]=completed
        return rows,results
    except (OSError,ValueError,KeyError,TypeError):return [],[]

def write(root,remaining,failed,offline,*,tickets=None,completed=0,failure_rows=()):
    path=Path(root)/"unfinished.json"
    if not remaining and not failed:
        path.unlink(missing_ok=True)
        return
    rows=[{k:r[k][:limit] for k,limit in (("task",2000),("status",20),("file",250),("time",20),("note",350))}
          for r in failure_rows if r["status"]=="실패" and r["task"] in failed][-50:]
    atomic_json(path,dict(rows=rows,results=[],remaining=remaining,failed=failed,offline=offline,completed=completed,saved=tickets if not offline else {}))
