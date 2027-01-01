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
    from kimho_pc.runtime import provisioning_lock
    Path(root).mkdir(parents=True,exist_ok=True)
    with provisioning_lock(Path(root),lambda *_:None,name=".fetch.lock",label="Git 수신"):
        return _fetch_locked(root,interactive)

def _fetch_locked(root,interactive=False):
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

def function_map(source):
    """Identify the outer function or class method independently of line shifts."""
    result={}
    def visit(nodes,prefix):
        for n in nodes:
            if isinstance(n,ast.ClassDef):visit(n.body,prefix+n.name+".")
            if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            key=prefix+n.name
            result[key]=None if key in result else n
    visit(ast.parse(source).body,"")
    return result

def bounds(node):
    return min([node.lineno]+[d.lineno for d in node.decorator_list]),node.end_lineno

def function_text(source,node):
    a,b=bounds(node)
    return "".join(source.splitlines(True)[a-1:b])

def changed_function(old,new):
    before=function_map(old);after=function_map(new)
    names=[k for k,n in before.items() if n and after.get(k) and ast.dump(n)!=ast.dump(after[k])]
    if len(names)!=1:raise Conflict("한 함수로 변경 범위를 확정할 수 없습니다.")
    name=names[0]
    def rest(src,node):
        tree=ast.parse(src)
        for f in ast.walk(tree):
            if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)) and f.lineno==node.lineno:
                f.body=[ast.Pass()]
        return ast.dump(tree)
    if rest(old,before[name])!=rest(new,after[name]):
        raise Conflict("함수 계약 또는 다른 소스가 함께 변경되었습니다.")
    return name,before[name],after[name]

def project_check(root,override=None):
    """Compile tracked Python without executing it, then resolve explicit local imports."""
    paths=git(root,"ls-files","-z","--","*.py",raw=True).split("\0")
    modules={};imports=[]
    for rel in filter(None,paths):
        path=Path(root)/rel
        if path.is_symlink() or not path.resolve().is_relative_to(Path(root).resolve()):
            raise Conflict(rel+" · 검사 경로 오류")
        try:
            data=override[1] if override and override[0]==rel else path.read_bytes()
            compile(data,rel,"exec",dont_inherit=True)
            tree=ast.parse(data,filename=rel)
        except (SyntaxError,ValueError) as exc:
            raise Conflict(f"{rel} · {getattr(exc,'lineno',0)}행 컴파일 실패") from exc
        key=rel[:-3].replace("/",".").removesuffix(".__init__")
        names=set()
        for n in ast.walk(tree):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):names.add(n.name)
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store):names.add(n.id)
            if isinstance(n,(ast.Import,ast.ImportFrom)):
                names.update(a.asname or a.name.split(".")[0] for a in n.names)
                if isinstance(n,ast.ImportFrom) and not n.level and n.module:
                    imports.append((rel,n.lineno,n.module,n.names))
        modules[key]=names
    for rel,line,mod,items in imports:
        if mod not in modules or "__getattr__" in modules[mod] or "*" in modules[mod]:continue
        for a in items:
            if a.name!="*" and a.name not in modules[mod] and mod+"."+a.name not in modules:
                raise Conflict(f"{rel}:{line} · {mod}.{a.name} 가져오기 실패")
    return len(modules)

def reconcile(root,rel,old,new,current,repair):
    from kimho_pc.devtools import automatic_candidate
    if current==new:return current,False
    # Keep the approved patch intact on disk. Only remove new whitespace when
    # the parsed code (including string literals) is identical.
    lines=new.splitlines(True)
    trimmed="".join(line.rstrip(" \t\r\n")+("\n" if line.endswith("\n") else "") for line in lines)
    try:trim_ok=trimmed!=new and ast.dump(ast.parse(trimmed))==ast.dump(ast.parse(new))
    except SyntaxError:trim_ok=False
    if trim_ok:
        original=old.splitlines(True)
        for tag,i,j,a,b in difflib.SequenceMatcher(None,original,lines,autojunk=False).get_opcodes():
            if tag!="equal":lines[a:b]=trimmed.splitlines(True)[a:b]
        new="".join(lines)
    try:
        merged=combine(current,old,new)
        if merged==current:return current,False
        check_globals(current,merged,rel)
        compile(merged,rel,"exec")
        name,_,proposed=changed_function(current,merged)
        previous=function_map(current)[name]
        first,last=bounds(previous)
        if automatic_candidate(root,rel,first,last,function_text(merged,proposed)).result!=merged:
            raise Conflict("선택 범위 밖에 변경이 있습니다.")
        if repair and "import " in function_text(merged,proposed):project_check(root,(rel,merged))
        return merged,False
    except (SyntaxError,ValueError) as exc:
        problem=str(exc)
    try:
        name,before,after=changed_function(old,new)
        intended=function_text(new,after)
    except SyntaxError:
        # The source and patch matched but do not parse. Only repair inside a
        # uniquely identified original function, never a complete module.
        lines=old.splitlines(True);updated=new.splitlines(True)
        chunks=[(i,j) for op,i,j,_,_ in difflib.SequenceMatcher(None,lines,updated,autojunk=False).get_opcodes() if op!="equal"]
        choices=[(k,n) for k,n in function_map(old).items() if n and chunks and all(bounds(n)[0]-1<=i and j<=n.end_lineno for i,j in chunks)]
        if len(choices)!=1:raise Conflict("문법 오류 위치를 함수 하나로 제한할 수 없습니다.")
        name,before=choices[0];after=None
        intended="".join(updated[bounds(before)[0]-1:before.end_lineno+len(updated)-len(lines)])
    active=function_map(current).get(name)
    if not active:raise Conflict("현재 버전에서 원래 함수를 찾을 수 없습니다.")
    a,b=bounds(active)
    original=function_text(old,before)
    latest=function_text(current,active)
    if after and ast.dump(active)==ast.dump(after):return current,False
    # Reapply just the function when only neighbouring code moved.
    if after and ast.dump(active)==ast.dump(before):
        try:
            adjusted=automatic_candidate(root,rel,a,b,intended).result
            if repair and "import " in intended:project_check(root,(rel,adjusted))
            return adjusted,True
        except (ValueError,SyntaxError):pass
    if repair is None:raise Conflict("같은 함수 충돌 또는 검사 실패 · AI 재작성 설정 확인")
    delta="".join(difflib.unified_diff(original.splitlines(True),intended.splitlines(True),n=1))
    if len(delta)>1050:raise Conflict("자동 재작성 범위를 초과한 변경입니다.")
    replacement=repair(root,rel,a,b,delta,problem)
    revised=automatic_candidate(root,rel,a,b,replacement).result
    if ast.dump(active)!=ast.dump(before):
        # Do not accept an AI rewrite that discards other clients' additions.
        added=set(latest.splitlines())-set(original.splitlines())
        if not added.issubset(set(function_text(revised,function_map(revised)[name]).splitlines())):
            raise Conflict("다른 PC의 수정 내용을 보존할 수 없습니다.")
    return revised,True

def stage(root,w,row,repair=None):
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
    merged,rebuilt=reconcile(w.root,rel,old,new,current,repair)
    if rebuilt:row["rebuilt"]=True
    source_path(w.root,rel).write_bytes(merged.encode())
    git(w.root,"add","--",rel)

def send(root,records,failed=0,repair=None):
    if not records or len(records)>50:raise ValueError("1~50건 선택")
    for attempt in range(3):
        w=fresh(root);w.clean()
        for row in records:
            try:stage(root,w,row,repair)
            except (ValueError,SyntaxError) as exc:
                raise Conflict(row["file"]+" · "+str(exc)[:240]) from exc
        files=git(w.root,"diff","--cached","--name-only").splitlines()
        if not set(files)<=set(x["file"] for x in records):raise ValueError("범위 오류")
        if files:
            checked=project_check(w.root)
            for row in records:row["checked"]=checked
            git(w.root,"diff","--cached","--check")
            label=", ".join(files[:2])+(" 외 "+str(len(files)-2)+"개" if len(files)>2 else "")
            commit_source(w.root,"Kimho PC · "+label,
                          f"saved={len(records)} failed={int(failed)} python={checked} rebuilt={sum(bool(r.get('rebuilt')) for r in records)} base={w.base}\n"+"\n".join(files))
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
