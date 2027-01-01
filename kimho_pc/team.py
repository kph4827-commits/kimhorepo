"""Shared PC integration ref. Only validated outbox files enter the index."""
import ast, difflib, hashlib, re, tempfile, uuid
from datetime import datetime,timezone
from pathlib import Path
from kimho_pc import outbox
from kimho_pc.devtools import (git,git_blob,check_globals,commit_source,BASE_REF,ALLOWED_FILES,managed_repo,
                               workspace_from_base,read_source,source_path,approved_origin)
REF="refs/heads/kimho-pc-sync/live"
SHA=re.compile("[0-9a-f]{64}")
class Conflict(ValueError):pass

def tip(repo):
    approved_origin(repo)
    rows=git(repo,"ls-remote","--heads","origin",REF,BASE_REF,timeout=35)
    heads={k:v for v,k in (line.split() for line in rows.splitlines()) if SHA.fullmatch(v)}
    return heads[REF] if REF in heads else heads[BASE_REF]

def fetch_latest(root,interactive=False):
    repo=managed_repo(root,create=True)
    approved_origin(repo)
    ref=REF if git(repo,"ls-remote","--heads","origin",REF,timeout=35,interactive=interactive) else BASE_REF
    local="refs/kimho-fetch/"+uuid.uuid4().hex
    git(repo,"fetch","--no-write-fetch-head","--no-tags","--depth=50","origin",ref+":"+local,timeout=150,interactive=interactive)
    base=git(repo,"rev-parse",local)
    git(repo,"update-ref","refs/kimho-cache/latest",base)
    git(repo,"update-ref","-d",local)
    return repo,base

def describe(repo,base):
    from kimho_pc.areas import SECTIONS,TARGETS
    if not SHA.fullmatch(base):raise ValueError("잘못된 커밋")
    paths=set(git(repo,"ls-tree","-r","--name-only",base,"--",*SECTIONS).splitlines())
    history=[]; touched={};prefixes=tuple(k+"/" for k in (*SECTIONS,"kimho_pc"))
    for line in git(repo,"log","-50","--first-parent","--format=@@%H %s","--name-only",base).splitlines():
        if line.startswith("@@") and SHA.fullmatch(line[2:66]):
            history.append(line[2:167]);touched[line[2:66]]=[]
        elif line and history and line.startswith(prefixes):
            paths_for_commit=touched[history[-1][:64]]
            if len(paths_for_commit)<8:paths_for_commit.append(line[:180])
    # Compare the actual checked-out revision with its first parent.
    changed=[]
    if len(history)>1:
        changed=git(repo,"diff","--no-renames","--name-only",base+"^",base,"--",*SECTIONS).splitlines()
    return dict(sha=base,touched=touched,changed=changed[:100],changed_count=len(changed),counts={k:sum(p.startswith(k+"/") for p in paths) for k in SECTIONS},
                available=[p for p in TARGETS if p in paths],
                history=[x[:165] for x in history if SHA.fullmatch(x[:64])])

def catalog(root):
    return describe(*fetch_latest(root))

def fresh(root,interactive=False):
    repo,base=fetch_latest(root,interactive)
    w=workspace_from_base(repo,Path(root)/"dev-worktrees",base)
    w.source="GitHub";return w

class Sources:
    def __call__(self,root):
        try:return fresh(root)
        except Exception as exc:
            w=outbox.prepare(root,True);w.notice=outbox.diagnose(exc);return w

def combine(current,old,new):
    if current==old or current==new:return new
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,value in zip(("current","old","new"),(current,old,new)):
            (p/name).write_bytes(value.encode())
        try:return git(p,"merge-file","-p","current","old","new",raw=True).replace("\r\n","\n")
        except RuntimeError as e:raise Conflict("같은 줄을 수정했습니다. 로컬 원본을 보존했습니다.") from e

def stage(root,w,row):
    rel=row["file"];folder=outbox.path_for(root,row["id"])
    if rel not in ALLOWED_FILES or not SHA.fullmatch(row["base"]):raise ValueError("경로 오류")
    try:old=git_blob(w.root,row["base"],rel)
    except RuntimeError:
        git(w.root,"fetch","--no-write-fetch-head","--no-tags","--depth=1","origin",row["base"],timeout=120)
        old=git_blob(w.root,row["base"],rel)
    new=read_source(folder,rel)
    diff="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="a/"+rel,tofile="b/"+rel))
    if not diff or diff!=row["diff"] or diff.encode()!=(folder/"change.patch").read_bytes():
        raise ValueError("저장한 패치와 소스가 다릅니다.")
    current=read_source(w.root,rel)
    merged=combine(current,old,new)
    check_globals(current,merged,rel)
    compile(merged,rel,"exec")
    source_path(w.root,rel).write_bytes(merged.encode())
    git(w.root,"add","--",rel)

def send(root,records,failed=0):
    if not records or len(records)>50:raise ValueError("1~50건 선택")
    for attempt in range(3):
        w=fresh(root);w.clean()
        for row in records:
            try:stage(root,w,row)
            except (Conflict,SyntaxError) as exc:raise Conflict(row["file"]+" 병합 충돌 · 전송 보류") from exc
        files=git(w.root,"diff","--cached","--name-only").splitlines()
        if not set(files)<=set(x["file"] for x in records):raise ValueError("범위 오류")
        if files:
            git(w.root,"diff","--cached","--check")
            label=", ".join(files[:2])+(" 외 "+str(len(files)-2)+"개" if len(files)>2 else "")
            commit_source(w.root,"Kimho PC · "+label,
                          f"saved={len(records)} failed={int(failed)} base={w.base}\n"+"\n".join(files))
        sha=git(w.root,"rev-parse","HEAD")
        if files:
            try:git(w.root,"push","--no-follow-tags","--recurse-submodules=no","origin",sha+":"+REF,timeout=150)
            except RuntimeError:
                if tip(w.root)==sha:pass
                elif attempt<2 and tip(w.root)!=w.base:continue
                else:raise
        if tip(w.root)!=sha:continue
        for item in records:
            row=dict(item,state="sent",sha=sha,branch=REF[11:],local_sha=item.get("sha"),
                     sent_at=datetime.now(timezone.utc).isoformat(),url="https://github.com/kph4827-commits/kimhorepo/commit/"+sha)
            outbox.persist(outbox.path_for(root,row["id"]),row)
        return sha,bool(files)
    raise Conflict("다른 PC가 먼저 전송했습니다. 잠시 후 다시 시도하세요.")

def fingerprint(row):
    return hashlib.sha256((row["base"]+"\0"+row["file"]+"\0"+row["diff"]).encode()).hexdigest()

def retry_rows(root):
    rows=[]
    for row in outbox.pending(root):
        if row.get("sync_ticket") and row.get("attempts",0)<4 and row["sync_ticket"]==fingerprint(row):
            rows.append(row)
    return rows[:50]
