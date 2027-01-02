"""Shared PC integration ref. Only validated outbox files enter the index."""
import time, random
import ast, difflib, hashlib, re, tempfile, uuid
from datetime import datetime,timezone
from pathlib import Path
from kimho_pc import outbox,align,realign
from kimho_pc.devtools import (git,git_blob,check_globals,commit_source,BASE_REF,ALLOWED_FILES,managed_repo,
                               workspace_from_base,read_source,source_path,approved_origin)
REF="refs/heads/kimho-pc-sync/live"
SHA=re.compile("[0-9a-f]{64}")
class Conflict(ValueError):pass

class RevisionConflict(Conflict):
    def __init__(self,revision,reason):
        super().__init__(reason)
        self.revision=revision

def tip(repo):
    approved_origin(repo)
    rows=git(repo,"ls-remote","--heads","origin",REF,BASE_REF,timeout=35)
    heads={k:v for v,k in (line.split() for line in rows.splitlines()) if SHA.fullmatch(v)}
    if REF not in heads and BASE_REF not in heads:raise Conflict("GitHub에서 공유 브랜치와 초기 기준 브랜치를 찾지 못했습니다. 연결과 읽기 권한을 확인하세요.")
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
        except RuntimeError as e:
            value=align.disjoint(current,old,new)
            if value is not None:return value
            from kimho_pc.merge_text import named_options
            value=named_options(current,old,new)
            if value is not None:return value
            try:value=align.merge_expressions(current,old,new)
            except (ValueError,SyntaxError):value=None
            if value is not None:return value
            raise Conflict("같은 줄을 수정했습니다. 로컬 원본을 보존했습니다.") from e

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
                if isinstance(n,ast.ImportFrom):
                    mod=align.relative_module(rel,n)
                    if mod:imports.append((rel,n.lineno,mod,n.names,n.level))
        modules[key]=names
    packages={m.rsplit(".",1)[0] for m in modules if "." in m}
    for rel,line,mod,items,level in imports:
        if level and mod not in modules and mod not in packages:
            raise Conflict(f"{rel}:{line} · 이전 모듈 {mod} 없음")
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
        compile(merged,rel,"exec")
        name,_,proposed=changed_function(current,merged)
        previous=function_map(current)[name]
        first,last=bounds(previous)
        validated=automatic_candidate(root,rel,first,last,function_text(merged,proposed)).result
        if validated!=merged:
            changed_function(current,validated)
            check_globals(current,validated,rel)
            return validated,True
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
    if after:
        try:composed=align.merge_expressions(latest,original,intended)
        except (SyntaxError,ValueError):composed=None
        if composed:
            if composed.strip()==latest.strip():return current,False
            try:return automatic_candidate(root,rel,a,b,composed).result,True
            except (ValueError,SyntaxError):pass
    # Reapply just the function when only neighbouring code moved.
    if after and ast.dump(active)==ast.dump(before):
        try:
            adjusted=automatic_candidate(root,rel,a,b,intended).result
            if repair and "import " in intended:project_check(root,(rel,adjusted))
            return adjusted,True
        except (ValueError,SyntaxError):pass
    if repair is None:raise Conflict("같은 함수 충돌 또는 검사 실패 · AI 재작성 설정 확인")
    delta="".join(difflib.unified_diff(original.splitlines(True),intended.splitlines(True),n=1))
    if len(delta)>6000:raise Conflict("수정 범위가 큽니다. 함수를 나눠 검토하세요.")
    for attempt in range(2):
        try:
            try:replacement=repair(root,rel,a,b,delta,problem)
            except (RuntimeError,OSError) as exc:
                from kimho_pc.batch_state import failure
                raise Conflict("AI 재작성 실패 · "+failure(exc)[:240]) from exc
            from kimho_pc.devtools import NoChange
            try:revised=automatic_candidate(root,rel,a,b,replacement).result
            except NoChange as exc:raise Conflict("AI가 현재 소스를 그대로 반환해 로컬 수정안을 보존했습니다.") from exc
            if ast.dump(active)!=ast.dump(before):
                # Keep remote edits in order, including repeated lines. A set would
                # silently lose duplicate guards or allow a deleted line to reappear.
                old_lines=original.splitlines()
                live_lines=latest.splitlines()
                fixed=function_text(revised,function_map(revised)[name]).splitlines()
                cursor=iter(fixed)
                for tag,i,j,k,l in difflib.SequenceMatcher(None,old_lines,live_lines,autojunk=False).get_opcodes():
                    if tag=="equal":continue
                    if any(line.strip() and line not in cursor for line in live_lines[k:l]):
                        raise Conflict("다른 PC의 수정 내용을 보존할 수 없습니다.")
                    if any(line.strip() and line not in live_lines and line in fixed for line in old_lines[i:j]):
                        raise Conflict("다른 PC에서 삭제한 코드가 다시 추가되었습니다.")
            return revised,True
        except (ValueError,SyntaxError) as exc:
            if attempt or "AI 재작성 실패" in str(exc):raise
            problem=str(exc)[:240]
    raise Conflict("수정안 재검사 실패")

def stage(root,w,row,repair=None,*,paths,moves):
    rel=row["file"];folder=outbox.path_for(root,row["id"])
    if rel not in ALLOWED_FILES or not SHA.fullmatch(row["base"]):raise ValueError("경로 오류")
    new=read_source(folder,rel)
    if row["diff"].encode()!=(folder/"change.patch").read_bytes():raise ValueError("저장 패치가 변경되었습니다.")
    def lookup():
        try:return git_blob(w.root,row["base"],rel)
        except RuntimeError:
            # Old EXEs may still have the exact Git object locally.
            source=Path(root)/"dev-worktrees"/row["id"]
            if source.is_dir() and not source.is_symlink():
                return git_blob(source,row["base"],rel)
            raise
    old=align.original(folder,row,new,lookup)
    diff="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="a/"+rel,tofile="b/"+rel))
    if not diff or diff!=row["diff"] or diff.encode()!=(folder/"change.patch").read_bytes():
        raise ValueError("저장한 패치와 소스가 다릅니다.")
    paths.track(w.root,rel,row["base"])
    target,old,new,current,move=realign.relocate(w.root,rel,old,new,paths,row["base"])
    adapted=bool(move)
    if move:
        moves.add(move)
        row["resolved_file"]=target
        row["rebuilt"]=True
    if current!=old and current!=new:
        try:
            adjusted,proposal=align.aliases(old,current,new)
            if proposal!=new:
                old,new=adjusted,proposal
                adapted=True
        except SyntaxError:pass
        try:updated=realign.adapt_parameters(old,new,current)
        except (SyntaxError,ValueError):updated=None
        if updated:
            old,new=updated
            adapted=True
    if target in ALLOWED_FILES:
        merged,rebuilt=reconcile(w.root,target,old,new,current,repair)
    else:
        # A Git-confirmed rename is validated in isolation under the original
        # approved filename. Never grant the model access to a new target.
        with tempfile.TemporaryDirectory() as tmp:
            copy=Path(tmp)/rel
            copy.parent.mkdir(parents=True)
            copy.write_bytes(current.encode())
            merged,rebuilt=reconcile(Path(tmp),rel,old,new,current,None)
    if merged==current:return
    rebuilt=rebuilt or adapted
    if rebuilt:row["rebuilt"]=True
    if realign.read(w.root,target)!=current:raise Conflict("검사 중 원본 변경 감지")
    (Path(w.root)/target).write_bytes(merged.encode())
    git(w.root,"add","--",target)

def ordered_changes(root,records):
    """Order same-file edits by content, without relying on random worktree IDs."""
    from collections import Counter
    counts=Counter(r["file"] for r in records)
    outputs={}
    for row in records:
        rel=row["file"]
        if counts[rel]<2:continue
        if rel not in ALLOWED_FILES:raise Conflict("허용되지 않은 파일")
        data=read_source(outbox.path_for(root,row["id"]),rel)
        outputs.setdefault((rel,hashlib.sha256(data.encode()).hexdigest()),set()).add(row["id"])
    waiting=list(records)
    order=[]
    while waiting:
        pending={r["id"] for r in waiting}
        for r in waiting:
            parents=outputs.get((r["file"],r.get("original_sha256")),set())
            if not parents.intersection(pending):break
        else:raise Conflict("서로 되돌리는 수정안이 있습니다. 원본을 보존하고 전체 전송을 보류했습니다.")
        order.append(r)
        waiting.remove(r)
    return order

def mark_sent(root,item,sha):
    row=dict(item,state="sent",sha=sha,branch=REF[11:],local_sha=item.get("sha"),
             sent_at=datetime.now(timezone.utc).isoformat(),url="https://github.com/kph4827-commits/kimhorepo/commit/"+sha)
    row.pop("publish_candidate",None)
    row.pop("publish_fingerprint",None)
    outbox.persist(outbox.path_for(root,row["id"]),row)
    item.update(row)
    item.pop("publish_candidate",None)
    item.pop("publish_fingerprint",None)

def remember_push(root,records,sha):
    # Persist before the network write. After a crash, verify this exact commit
    # on the remote before reapplying the same patch.
    for row in records:
        row["publish_candidate"]=sha
        row["publish_fingerprint"]=fingerprint(row)
        outbox.persist(outbox.path_for(root,row["id"]),row)

def recover_push(root,rows,repo,head):
    known={}
    remaining=[]
    for row in rows:
        sha=row.get("publish_candidate")
        if not isinstance(sha,str) or not SHA.fullmatch(sha) or row.get("publish_fingerprint")!=fingerprint(row):
            remaining.append(row);continue
        if sha not in known:
            try:
                if sha!=head:git(repo,"merge-base","--is-ancestor",sha,head)
                known[sha]=True
            except RuntimeError:known[sha]=False
        if known[sha]:mark_sent(root,row,sha)
        else:remaining.append(row)
    return remaining

def send(root,records,failed=0,repair=None,progress=lambda message:None,*,isolate=False):
    if not records:raise ValueError("병합할 파일 없음")
    if len({r["id"] for r in records})!=len(records):raise Conflict("중복된 작업 번호")
    if any(r.get("publish_candidate") for r in records):
        progress("이전 푸시의 원격 반영 여부 확인 중")
        repo,head=fetch_latest(root)
        records=recover_push(root,records,repo,head)
        if not records:return head,False
    if isolate:
        # Isolate broken same-file chains before the global ordering step.
        blocked={}
        for path in dict.fromkeys(r["file"] for r in records):
            try:ordered_changes(root,[r for r in records if r["file"]==path])
            except (OSError,ValueError) as exc:blocked[path]=str(exc)[:160]
        if blocked:
            good=[r for r in records if r["file"] not in blocked]
            if not good:raise Conflict("병합할 수 있는 파일이 없습니다 · "+next(iter(blocked.values())))
            result=send(root,good,failed+len(records)-len(good),repair,progress,isolate=True)
            for row in records:
                if row["file"] in blocked:outbox.note_failure(root,row["id"],blocked[row["file"]])
            return result
    ordered=ordered_changes(root,records)
    if ordered!=records:progress("같은 파일의 선행 수정안부터 순서 복원")
    records=ordered
    for attempt in range(5):
        if attempt:time.sleep(random.uniform(.15,.45)*2**(attempt-1))
        progress("최신 전체 소스 수신 중" if not attempt else "다른 PC 변경 감지 · 최신본에 다시 병합 중")
        w=fresh(root);w.clean()
        if attempt and any(r.get("publish_candidate") for r in records):
            records=recover_push(root,records,w.root,w.base)
            if not records:return w.base,False
        stale=sum(r.get("base")!=w.base for r in records)
        if stale:progress(f"기준 버전이 다른 {stale}건 · 최신 전체 소스에 맞춰 변경 재구성")
        paths=realign.Sources(w.root)
        moves=set()
        errors=[];blocked={}
        for index,row in enumerate(records,1):
            if isolate and row["file"] in blocked:continue
            for field in ("rebuilt","resolved_file","dependencies"):row.pop(field,None)
            progress(f"{index}/{len(records)} · {row['file']} 병합 중")
            try:stage(root,w,row,repair,paths=paths,moves=moves)
            except (FileNotFoundError,ValueError,SyntaxError) as exc:
                from kimho_pc.batch_state import failure
                blocked[row["file"]]=failure(exc)[:260]
                errors.append(row["file"]+" · "+blocked[row["file"]])
        if errors:
            if attempt<4 and tip(w.root)!=w.base:continue
            if isolate:
                # Never keep staged fragments of a failed file or a dependent chain.
                good=[r for r in records if r["file"] not in blocked]
                if good:
                    progress("충돌 파일 제외 · 깨끗한 최신 소스에서 전체 재검사")
                    result=send(root,good,failed+len(records)-len(good),repair,progress)
                    for r in records:
                        if r["file"] in blocked:
                            r["blocked_at"]=w.base
                            for key in ("sync_ticket","sync_group","sync_size","sync_index"):r.pop(key,None)
                            outbox.persist(outbox.path_for(root,r["id"]),r)
                            outbox.note_failure(root,r["id"],blocked[r["file"]])
                    return result
            raise RevisionConflict(w.base,f"{len(errors)}건 충돌 · 전체 보류 · "+" / ".join(errors[:4]))
        if moves:progress("변경된 파일·함수 이름에 맞춰 전체 소스의 참조 정리 중")
        try:dependencies=realign.fix_imports(w.root,paths,moves)
        except (ValueError,SyntaxError) as exc:
            if attempt<4 and tip(w.root)!=w.base:continue
            raise RevisionConflict(w.base,str(exc)) from exc
        for row in records:row["dependencies"]=sorted(dependencies)
        progress("전체 프로젝트 문법·파일 간 참조 검사 중")
        try:checked=project_check(w.root)
        except Conflict as exc:
            if attempt<4 and tip(w.root)!=w.base:continue
            raise RevisionConflict(w.base,str(exc)) from exc
        for row in records:row["checked"]=checked
        files=git(w.root,"diff","--cached","--name-only").splitlines()
        if not set(files)<=({x.get("resolved_file",x["file"]) for x in records}|dependencies):raise ValueError("범위 오류")
        if files:
            progress(f"Python {checked}개 검사 완료 · {len(files)}개 파일 한 번에 커밋 중")
            git(w.root,"diff","--cached","--check")
            label=", ".join(files[:2])+(" 외 "+str(len(files)-2)+"개" if len(files)>2 else "")
            commit_source(w.root,"Kimho PC · "+label,
                          f"saved={len(records)} failed={int(failed)} python={checked} rebuilt={sum(bool(r.get('rebuilt')) for r in records)} base={w.base}\n"+"\n".join(files))
        sha=git(w.root,"rev-parse","HEAD")
        if files:
            progress("공유 브랜치 푸시 · 원격 커밋 확인 중")
            if tip(w.root)!=w.base:continue
            remember_push(root,records,sha)
            try:git(w.root,"push","--no-follow-tags","--recurse-submodules=no","origin",sha+":"+REF,timeout=150)
            except RuntimeError as exc:
                # A successful push may lose its HTTP response. Verify ancestry before replay.
                remote=tip(w.root)
                if remote==w.base:
                    if attempt<2 and re.search(r"timed? ?out|connection reset|early EOF|HTTP (502|503|504)|시간이 초과",str(exc),re.I):
                        progress("연결 지연 · 전송 상태 확인 후 재시도")
                        continue
                    raise
        if tip(w.root)!=sha:
            # An unrelated fast-forward immediately after the push must not reapply our patch.
            repo,latest=fetch_latest(root)
            try:git(repo,"merge-base","--is-ancestor",sha,latest)
            except RuntimeError:continue
        try:git(w.root,"update-ref","refs/kimho-cache/latest",sha,w.base)
        except RuntimeError:pass  # An independent refresh may already have moved the cache.
        for item in records:mark_sent(root,item,sha)
        return sha,bool(files)
    raise Conflict("다른 PC 변경이 계속되어 전송 대기 · 자동 전송 설정 시 재시도합니다.")

def fingerprint(row):
    return hashlib.sha256((row["base"]+"\0"+row["file"]+"\0"+row["diff"]).encode()).hexdigest()

def resumed_rows(root,tickets):
    if not tickets:return []
    entries={r["id"]:r for r in outbox.pending(root)}
    rows=[]
    for key,fingerprint_at_save in tickets.items():
        row=entries.get(key)
        if not row or not row.get("automatic") or fingerprint(row)!=fingerprint_at_save:
            raise Conflict("재개한 작업의 로컬 저장본이 변경되었습니다. 전체 병합에서 확인하세요.")
        rows.append(row)
    return rows

def retry_rows(root,head=None):
    groups={}
    for row in outbox.pending(root):
        blocked=row.get("blocked_at")
        if blocked and (not head or head==blocked or not SHA.fullmatch(head)):continue
        # A conflict is specific to the source revision. Keep the network retry cap
        # separate so a fresh revision can unblock a previously exhausted batch.
        if row.get("sync_ticket") and (blocked or row.get("network_failures",row.get("attempts",0))<4) and row["sync_ticket"]==fingerprint(row):
            groups.setdefault(row.get("sync_group",row["id"]),[]).append(row)
    sent={}
    if groups:
        for row in outbox.records(root):
            if row["state"]=="sent" and row.get("sync_group") in groups and row.get("sync_ticket")==fingerprint(row):
                sent.setdefault(row["sync_group"],set()).add(row["id"])
    for key,group in groups.items():
        count=len(group)+len(sent.get(key,()))
        if all(r.get("sync_size",1)==count for r in group):
            return sorted(group,key=lambda r:r.get("sync_index",0))
    return []

def preview_merge(root,records,progress=lambda message:None):
    """Try the actual patch chain on a detached checkout, never commit or publish."""
    from types import SimpleNamespace
    from kimho_pc.batch_state import failure
    if not records:raise Conflict("전송 대기 중인 로컬 저장본이 없습니다.")
    progress("사전 검사 · 공유 브랜치 수신 중")
    repo,head=fetch_latest(root)
    lines=["기준 "+head[:12]+" · 전송 없음 · AI 재작성 제외"]
    groups={}
    for row in records:groups.setdefault(row["file"],[]).append(dict(row))
    passed=0
    with tempfile.TemporaryDirectory(prefix="kimho-check-") as tmp:
        path=Path(tmp)/"check"
        git(repo,"worktree","add","--detach",str(path),head,timeout=120)
        try:
            w=SimpleNamespace(root=path,base=head)
            paths=realign.Sources(path)
            moves=set()
            for rel,group in groups.items():
                progress("사전 검사 · "+rel)
                try:
                    for row in ordered_changes(root,group):
                        stage(root,w,row,None,paths=paths,moves=moves)
                    lines.append("적용 가능 · "+rel+f" · {len(group)}건")
                    passed+=1
                except (OSError,SyntaxError,ValueError) as exc:
                    lines.append("확인 필요 · "+rel+" · "+failure(exc)[:300])
            if passed==len(groups):
                try:
                    realign.fix_imports(path,paths,moves)
                    checked=project_check(path)
                    git(path,"diff","--cached","--check")
                    lines.append(f"Python {checked}개 정적 검사 통과 · 실제 쓰기 권한은 전송 시 확인")
                except (ValueError,SyntaxError,OSError) as exc:
                    lines.append("전체 검사 실패 · "+failure(exc)[:300])
            else:lines.append("전체 검사는 보류했습니다. 충돌 파일 제외하고 병합 시 나머지를 다시 검사합니다.")
        finally:
            git(repo,"worktree","remove","--force",str(path),timeout=120)
    return "\n".join(lines)
