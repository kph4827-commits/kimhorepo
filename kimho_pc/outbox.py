"""Durable local review queue. Only approved diffs and dedicated branches."""
import json,os,re,shutil,tempfile,uuid,zipfile
from pathlib import Path
from datetime import datetime,timezone
from kimho_pc.devtools import (Workspace,BRANCH_RE,ORIGIN,ALLOWED_FILES,git,git_exe,
    managed_repo,workspace_from_base,prepare_workspace,automatic_candidate,candidate,read_source)

SEED=Path(__file__).resolve().parents[1]/"source-seed.zip"

def diagnose(exc):
    msg=str(exc).lower()
    if isinstance(exc,ValueError) and any(k in msg for k in ("변경","패치","커밋 범위","일치하지")):
        return "승인 내용과 저장 파일을 확인하세요. 변경 감지로 업로드를 중단했습니다."
    if not git_exe():return "Git 미설치 · Git for Windows 설치 후 다시 연결하세요."
    if isinstance(exc,ValueError) and "공백" in msg:return "변경 줄 끝 공백 또는 충돌 표식을 확인하세요."
    timed=re.search(r"Git \[([a-z-]+)\] 작업 시간이 초과되었습니다 \((\d+)초\)",str(exc))
    if timed:return f"Git {timed[1]} 시간 초과 ({timed[2]}초) · 네트워크와 로그인 상태를 확인하세요."
    if "cannot lock ref" in msg or "index.lock" in msg or "shallow.lock" in msg:return "다른 Git 작업이 진행 중입니다. 종료 후 전체 병합을 다시 실행하세요."
    if "filename too long" in msg or "path too long" in msg:return "Windows 파일 경로 길이 초과 · Git for Windows의 긴 경로 지원을 확인하세요."
    if "couldn't find remote ref" in msg or "not our ref" in msg or "unadvertised object" in msg:return "원격 기준 커밋을 찾을 수 없습니다. 지금 동기화 후 해당 파일의 수정안을 다시 생성하세요."
    if "dubious ownership" in msg:return "작업 폴더 소유자와 Windows 실행 계정을 확인하세요."
    if "no space left" in msg or "disk full" in msg:return "저장 공간이 부족합니다. 공간을 확보하고 재시도하세요."
    if "not a git repository" in msg:return "Git 저장소 인식 실패 · 로컬 소스를 유지합니다. 연결 확인으로 새 작업 저장소를 준비하세요."
    if any(x in msg for x in ("403","denied","permission","access rights")):return "접근 거부 · kimhorepo 쓰기 권한과 로그인 계정을 확인하세요."
    if any(x in msg for x in ("authentication","401","username","credential","terminal prompts","cancelled")):return "인증 필요 · GitHub 로그인 버튼에서 Git Credential Manager로 로그인하세요."
    if any(x in msg for x in ("resolve host","connect","timed out","timeout","시간이 초과","ssl","certificate")):return "네트워크 오류 · 인터넷, 프록시, 인증서 설정을 확인하세요."
    if "sha256" in msg or "object format" in msg:return "SHA-256 저장소 지원이 필요합니다. Git for Windows를 업데이트하세요."
    if "author identity" in msg or "auto-detect email" in msg:return "Git 작성자 확인 실패 · 전체 병합으로 앱 작성자 설정을 다시 적용하세요."
    if "non-fast-forward" in msg or "rejected" in msg:return "원격 브랜치가 변경됐습니다. 강제 푸시 없이 로컬 커밋을 유지합니다."
    step=re.search(r"Git \[([a-z-]+)\] 종료 코드 (-?\d+)",str(exc))
    if step:
        part,code=step.groups()
        advice={"fetch":"지금 동기화로 공유 브랜치 수신을 확인하세요.","ls-remote":"GitHub 연결 및 인증을 확인하세요.",
                "push":"GitHub 로그인과 공유 브랜치 쓰기 권한을 확인하세요.","worktree":"작업 폴더 권한과 여유 공간을 확인하세요.",
                "commit":"로컬 커밋과 Git 설치 상태를 확인하세요.","show":"기준 커밋에 원본 파일이 있는지 확인하세요."}
        return f"Git {part} 실패 ({code}) · "+advice.get(part,"로컬 저장 점검 후 전체 병합으로 재시도하세요.")
    from kimho_pc.batch_state import failure
    return failure(exc)[:360]+" · 기능개선에서 병합 사전 검사를 실행하세요."

def detail(exc):
    from kimho_pc.batch_state import failure
    message=diagnose(exc)
    cause=failure(exc)[:400]
    return message if cause in message else message+" · "+cause


def from_seed(root,seed=None):
    if git_exe():
        try:return extract_seed(root,seed,True)
        except (RuntimeError,ValueError,OSError) as exc:
            w=extract_seed(root,seed,False)
            w.reason=diagnose(exc)
            return w
    return extract_seed(root,seed,False)

def extract_seed(root,seed,use_git):
    root=Path(root);seed=seed or SEED
    suffix=datetime.now(timezone.utc).strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:8]
    branch="kimho-pc-improve/"+suffix
    target=root/"dev-worktrees"/suffix
    target.mkdir(parents=True)
    with zipfile.ZipFile(seed) as z:
        base=z.read("base").decode().strip()
        if not re.fullmatch("[a-f0-9]{64}",base):raise ValueError("번들 기준 커밋 오류")
        if use_git:
            git(target,"init","--object-format=sha256",".")
            git(target,"remote","add","origin",ORIGIN)
            for name in z.namelist():
                if re.fullmatch(r"objects/(?:pack/pack-[0-9a-f]+\.(?:idx|pack|rev)|[a-f0-9]{2}/[a-f0-9]{62})",name):
                    path=target/".git"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
            (target/".git"/"shallow").write_bytes((base+"\n").encode())
            git(target,"checkout","-b",branch,base)
        else:
            for rel in ALLOWED_FILES:
                if "files/"+rel not in z.namelist():continue
                path=target/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read("files/"+rel))
    w=Workspace(target,branch,base);w.source="EXE 내장 소스";return w

def prepare(root,offline=False):
    notice=""
    if not offline and git_exe():
        try:return prepare_workspace(root)
        except Exception as exc:notice=diagnose(exc)
    try:repo=managed_repo(root) if git_exe() else None
    except (RuntimeError,OSError,ValueError) as exc:
        repo=None;notice=diagnose(exc)
    if repo:
        try:
            try:base=git(repo,"rev-parse","--verify","refs/kimho-cache/latest^{commit}")
            except RuntimeError:base=git(repo,"rev-parse","--verify","FETCH_HEAD^{commit}")
            w=workspace_from_base(repo,Path(root)/"dev-worktrees",base)
            w.source="마지막 수신 소스";w.notice=notice;return w
        except Exception:pass
    w=from_seed(root);w.notice=notice;return w

def path_for(root,ident):
    if not isinstance(ident,str) or not re.fullmatch(r"[0-9]{8}-[0-9a-f]{8}",ident):raise ValueError("저장 ID 오류")
    return Path(root)/"outbox"/ident

def persist(folder,record):
    tmp=folder/("record-"+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(record,f,ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,folder/"record.json")
    finally:tmp.unlink(missing_ok=True)

def records(root):
    rows=[]
    for f in sorted((Path(root)/"outbox").glob("*/record.json"),reverse=True):
        try:
            item=json.loads(f.read_text(encoding="utf8"))
            if item["state"] in ("patch","commit","sent") and item["id"]==f.parent.name and item["file"] in ALLOWED_FILES and isinstance(item["diff"],str):rows.append(item)
        except (ValueError,OSError,KeyError,TypeError):continue
    return rows

def pending(root):
    return [r for r in records(root) if r["state"]!="sent"]

def duplicate(root,w,edit):
    for row in pending(root):
        if row.get("base")!=w.base or row["file"]!=edit.relative or row["diff"]!=edit.diff:continue
        try:
            folder=path_for(root,row["id"])
            if (folder/"change.patch").read_bytes()==edit.diff.encode() and read_source(folder,edit.relative)==edit.result:return row
        except (OSError,ValueError):pass
    return None

def save(root,w,edit,*,automatic=False):
    w_id=w.branch.split("/")[-1];folder=path_for(root,w_id)
    folder.mkdir(parents=True,exist_ok=True)
    if not BRANCH_RE.fullmatch(w.branch) or edit.relative not in ALLOWED_FILES:raise ValueError("저장 대상 오류")
    import hashlib
    original=read_source(w.root,edit.relative)
    if hashlib.sha256(original.encode()).hexdigest()!=edit.base_digest:raise ValueError("검토 후 원본이 변경되어 저장을 중단했습니다.")
    if original==edit.result:raise ValueError("변경 없음")
    (folder/"original.txt").write_bytes(original.encode())
    (folder/"change.patch").write_bytes(edit.diff.encode())
    path=folder/edit.relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(edit.result.encode())
    row=dict(id=w_id,original_sha256=edit.base_digest,automatic=automatic,branch=w.branch,base=w.base,file=edit.relative,sha=None,state="patch",diff=edit.diff,source=getattr(w,"source","GitHub"))
    if getattr(w,"reason",None):row["reason"]=w.reason
    persist(folder,row)
    if git_exe() and (w.root/".git").exists():
        try:
            row["sha"]=w.apply_commit(edit);row["state"]="commit";persist(folder,row)
        except Exception as exc:
            row["reason"]=diagnose(exc);persist(folder,row)
    return row

def upload(root,ident,expected):
    folder=path_for(root,ident);row=json.loads((folder/"record.json").read_text(encoding="utf8"))
    if row["state"]=="sent" or row["branch"]!="kimho-pc-improve/"+ident or row["file"] not in ALLOWED_FILES or not expected or expected!=row["diff"]:raise ValueError("저장된 변경과 승인한 차이가 다릅니다.")
    if not git_exe():raise RuntimeError("Git for Windows 설치 후 다시 시도하세요.")
    if row["state"]=="commit":
        work=row.get("work",ident)
        path_for(root,work)
        current=Path(root)/"dev-worktrees"/work
        missing=not (current/".git").exists()
        if not missing:
            try:git(current,"rev-parse","--git-dir")
            except RuntimeError as exc:
                if "not a git repository" not in str(exc).lower():raise
                missing=True
        if missing:
            row["state"]="patch"
            row["sha"]=None
            persist(folder,row)
    if row["state"]=="patch":
        # Reconstruct exactly the recorded base, never apply blindly to a moved branch.
        w=prepare_workspace(root)
        if w.base!=row["base"]:
            if not re.fullmatch("[0-9a-f]{64}",row["base"]):raise ValueError("기준 커밋 오류")
            git(w.root,"fetch","--no-tags","origin",row["base"],timeout=120)
            w=workspace_from_base(managed_repo(root),Path(root)/"dev-worktrees",row["base"])
        rel=row["file"]
        if (folder/"change.patch").read_bytes()!=expected.encode():raise ValueError("저장한 패치가 변경되었습니다.")
        import difflib,hashlib,ast
        from kimho_pc.devtools import Candidate
        orig=read_source(w.root,rel);new=read_source(folder,rel)
        diff="".join(difflib.unified_diff(orig.splitlines(True),new.splitlines(True),fromfile="a/"+rel,tofile="b/"+rel))
        if diff!=expected:raise ValueError("원본 또는 저장 파일 변경 감지")
        edit=Candidate(rel,hashlib.sha256(orig.encode()).hexdigest(),new,diff)
        row["sha"]=w.apply_commit(edit);row["state"]="commit";row["work"]=w.root.name;row["actual"]=w.branch
        persist(folder,row)
    branch=row.get("actual",row["branch"]);work=row.get("work",ident)
    path_for(root,work)
    w=Workspace(Path(root)/"dev-worktrees"/work,branch,row["base"],row["sha"])
    w.clean()
    if git(w.root,"rev-parse","HEAD^")!=w.base or git(w.root,"diff","--name-only",w.base,"HEAD")!=row["file"]:raise ValueError("커밋 범위 변경 감지")
    import difflib
    # Verify the exact reviewed patch against Git's immutable parent and child.
    from kimho_pc.devtools import git_blob
    before,after=[git_blob(w.root,x,row["file"]) for x in (w.base,w.committed)]
    if "".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile="a/"+row["file"],tofile="b/"+row["file"]))!=expected:raise ValueError("승인한 패치와 커밋 불일치")
    url=w.push();row["state"]="sent";row["sent_at"]=datetime.now(timezone.utc).isoformat();row["url"]=url
    persist(folder,row)
    return w.committed,url

def local_check(root):
    root=Path(root);folder=root/"outbox"
    lines=[]
    try:
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryFile(dir=folder) as f:
            f.write(b"kimho");f.flush();f.seek(0)
            if f.read()!=b"kimho":raise OSError()
        lines.append("로컬 저장 가능 · 업로드 대기 "+str(len(pending(root)))+"건")
    except OSError:lines.append("저장 실패 · 디스크 공간과 폴더 쓰기 권한을 확인하세요.")
    try:
        with zipfile.ZipFile(SEED) as z:
            src=z.read("files/kimho_pc/quality.py")
            if not src:raise ValueError()
            lines.append("내장 채팅 소스 확인 · "+z.read("base").decode("ascii")[:12])
    except (KeyError,OSError,ValueError,zipfile.BadZipFile):lines.append("내장 소스 미확인 · 배포 EXE를 확인하세요.")
    if not git_exe():return lines+["Git 미설치 · 패치로 보관 가능"]
    try:
        lines.append(git(root,"--version",timeout=8))
        lines.append("커밋 작성자 · Kimho AI PC (앱 전용)")
        repo=managed_repo(root)
        if repo:lines.append("로컬 Git 저장소 확인 · "+repo.name)
        elif (root/"dev-repository.git").exists():lines.append("저장소 손상 또는 설정 오류 · 연결 확인 시 별도 저장소로 복구")
        else:lines.append("첫 연결 전 · 연결 확인 시 저장소 생성")
    except (ValueError,RuntimeError,OSError) as exc:lines.append(diagnose(exc))
    return lines

def backup(root,ident):
    import io
    folder=path_for(root,ident)
    row=next((r for r in pending(root) if r["id"]==ident),None)
    if not row or row["file"] not in ALLOWED_FILES:raise ValueError("대기 항목을 찾지 못했습니다.")
    data=io.BytesIO()
    with zipfile.ZipFile(data,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(row["file"],read_source(folder,row["file"]))
        z.writestr("change.patch",row["diff"])
        z.writestr("base.json",json.dumps({key:row.get(key) for key in ("id","base","file","sha","source")},ensure_ascii=False,indent=2))
    return data.getvalue()

class BatchSource:
    """Pin a batch to its first revision, using separate worktrees per task."""
    def __init__(self,offline):
        self.offline=offline
        self.first=None
    def __call__(self,root):
        if self.first is None:
            self.first=prepare(root,self.offline)
            return self.first
        label=getattr(self.first,"source","GitHub")
        if label=="EXE 내장 소스":
            w=from_seed(root)
        else:
            repo=managed_repo(root)
            if not repo:raise ValueError("저장소 변경 감지 · 로컬 소스만 사용하여 다시 시도하세요.")
            w=workspace_from_base(repo,Path(root)/"dev-worktrees",self.first.base)
        if w.base!=self.first.base:raise ValueError("일괄 작업 기준 커밋 불일치")
        w.source=label;w.notice=getattr(self.first,"notice","")
        return w

def note_failure(root,ident,reason):
    try:
        folder=path_for(root,ident)
        row=json.loads((folder/"record.json").read_text(encoding="utf8"))
        if row["state"] in ("patch","commit"):
            row["reason"]=reason
            row["failed_at"]=datetime.now(timezone.utc).isoformat()
            row["attempts"]=int(row.get("attempts",0))+1
            persist(folder,row)
    except (ValueError,OSError,KeyError,TypeError):pass

def sent_history(root):
    result=[]
    for path in (Path(root)/"outbox").glob("*/record.json"):
        try:
            row=json.loads(path.read_text(encoding="utf8"))
            if row["state"]!="sent" or not re.fullmatch(r"[a-f0-9]{64}",row["sha"]) or row["file"] not in ALLOWED_FILES:continue
            result.append(dict(sha=row["sha"],file=row["file"],date=row.get("sent_at") or datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat()))
        except (ValueError,OSError,KeyError,TypeError):continue
    return sorted(result,key=lambda x:str(x["date"]),reverse=True)[:50]

def backup_all(root):
    import io
    data=io.BytesIO();rows=pending(root)
    if not rows:raise ValueError("대기 항목이 없습니다.")
    with zipfile.ZipFile(data,"w",zipfile.ZIP_DEFLATED) as z:
        index=[]
        for row in rows:
            key=row["id"];folder=path_for(root,key)
            if row["file"] not in ALLOWED_FILES:raise ValueError("대상 파일 오류")
            z.writestr(key+"/"+row["file"],read_source(folder,row["file"]))
            z.writestr(key+"/change.patch",row["diff"])
            index.append({k:row.get(k) for k in ("id","base","file","sha","source","automatic")})
        z.writestr("index.json",json.dumps(index,ensure_ascii=False,indent=2))
    return data.getvalue()
