"""Crash recovery for unapproved code drafts, separate from the upload queue."""
import json,os,re,time,uuid
from pathlib import Path
from kimho_pc.devtools import Workspace,automatic_candidate,BRANCH_RE
from kimho_pc.research import plan_for,pick_target

def record_path(root,w):
    if not BRANCH_RE.fullmatch(w.branch):raise ValueError("잘못된 브랜치")
    ident=w.branch.split("/")[-1]
    if w.root.resolve()!=(Path(root)/"dev-worktrees"/ident).resolve():raise ValueError("작업 폴더 불일치")
    return Path(root)/"reviews"/(ident+".json")

def remember(root,draft,edit,task):
    w=draft.workspace
    f=record_path(root,w);f.parent.mkdir(exist_ok=True)
    tmp=f.with_suffix("."+uuid.uuid4().hex+".tmp")
    tmp.write_text(json.dumps(dict(branch=w.branch,base=w.base,goal=task,replacement=draft.replacement,
        digest=edit.base_digest,created=time.time_ns(),source=getattr(w,"source","GitHub")),ensure_ascii=False),encoding="utf8")
    os.replace(tmp,f)

def forget(root,w):
    try:record_path(root,w).unlink(missing_ok=True)
    except (OSError,ValueError):pass

def restore(root):
    root=Path(root).resolve();valid=[];errors=0
    for f in (root/"reviews").glob("*.json"):
        try:
            if f.is_symlink() or f.stat().st_size>50000:raise ValueError()
            d=json.loads(f.read_text(encoding="utf8"))
            if not BRANCH_RE.fullmatch(d["branch"]) or d["branch"]!="kimho-pc-improve/"+f.stem:raise ValueError()
            if not re.fullmatch("[0-9a-f]{64}",d["base"]) or not isinstance(d["goal"],str) or len(d["goal"])>500:raise ValueError()
            if (root/"outbox"/f.stem/"record.json").exists():continue
            work=root/"dev-worktrees"/f.stem
            if work.resolve(strict=True)!=work:raise ValueError("작업 폴더 재지정 감지")
            w=Workspace(work,d["branch"],d["base"]);w.source=d["source"]
            target=pick_target(work,plan_for(d["goal"]))
            edit=automatic_candidate(work,*target,d["replacement"])
            if edit.base_digest!=d["digest"]:raise ValueError()
            valid.append((int(d["created"]),(w,edit,d["goal"])))
        except (ValueError,TypeError,OSError,KeyError,SyntaxError,RecursionError,OverflowError):errors+=1
    valid.sort(key=lambda item:item[0])
    return [item for _,item in valid],errors
