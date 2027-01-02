"""Allowlisted error events only. No exception text, stack, prompt, path or machine ID."""
import json,os,re,tempfile,threading,time,uuid
from datetime import datetime,timezone
from pathlib import Path
from kimho_pc.devtools import ORIGIN,git,approved_origin

REF="refs/heads/kimho-pc-logs"
AREAS={"chat","development","github-read","github-push","startup","engine","web","app","video"}
CODES={"git-push","git-fetch","git-worktree","git-commit","git-remote","git-index","git-ref","ai-merge","git-unknown","git-busy","missing-file","merge-conflict","git-rejected","source-mismatch","ai-timeout","folder-exists","git-folder","auth","network","runtime-dll","timeout","model","disk","syntax","validation","other","permission"}
def classify(exc):
    text=str(exc).lower()
    if isinstance(exc,FileNotFoundError):return "missing-file"
    if "ai 재작성 실패" in text:return "ai-merge"
    if "다른 창" in text or "index.lock" in text:return "git-busy"
    if any(x in text for x in ("충돌","merge conflict")):return "merge-conflict"
    if any(x in text for x in ("non-fast-forward","[rejected]")):return "git-rejected"
    if any(x in text for x in ("패치가 변경","기준 소스 손상","패치와 소스")):return "source-mismatch"
    if "로컬 ai 연결 또는 응답 제한시간" in text:return "ai-timeout"
    if getattr(exc,"winerror",None)==183 or "winerror 183" in text:return "folder-exists"
    if "not a git repository" in text:return "git-folder"
    if any(x in text for x in ("authentication","403","401","credential","username")):return "auth"
    if isinstance(exc,PermissionError):return "permission"
    if isinstance(exc,TimeoutError) or any(x in text for x in ("timeout","시간 초과","시간이 초과","timed out")):return "timeout"
    if isinstance(exc,ConnectionError) or any(x in text for x in ("resolve host","connect","ssl","네트워크")):return "network"
    if "dll" in text:return "runtime-dll"
    if "모델" in text or "model" in text:return "model"
    if isinstance(exc,SyntaxError):return "syntax"
    if isinstance(exc,ValueError):return "validation"
    if isinstance(exc,OSError):return "disk"
    step=re.search(r"git \[([a-z-]+)\]",text)
    if step:return {"push":"git-push","fetch":"git-fetch","worktree":"git-worktree","commit":"git-commit","ls-remote":"git-remote","add":"git-index","update-ref":"git-ref"}.get(step[1],"git-unknown")
    return "other"

def record(root,version,area,exc):
    folder=Path(root)/"error-queue";folder.mkdir(exist_ok=True,parents=True)
    key=uuid.uuid4().hex
    event=dict(id=key,utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               version=version,area=area if area in AREAS else "app",code=classify(exc))
    tmp=folder/(key+".tmp")
    with tmp.open("x",encoding="ascii") as f:json.dump(event,f)
    os.replace(tmp,folder/(key+".json"))
    return event

def pending(root):
    result=[]
    for path in (Path(root)/"error-queue").glob("*.json"):
        try:
            if path.is_symlink() or path.stat().st_size>1024:continue
            row=json.loads(path.read_text(encoding="ascii"))
            if not isinstance(row,dict) or set(row)!={"id","utc","version","area","code"}:continue
            if not all(isinstance(v,str) for v in row.values()):continue
            if row["id"]!=path.stem or not re.fullmatch("[0-9a-f]{32}",row["id"]):continue
            if not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",row["version"]):continue
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",row["utc"]):continue
            if row["area"] in AREAS and row["code"] in CODES:result.append(row)
        except (OSError,ValueError,TypeError):continue
    return sorted(result,key=lambda x:(x["utc"],x["id"]))

def send(root):
    rows=pending(root)[:100]
    if not rows:return 0,""
    with tempfile.TemporaryDirectory(prefix="kimho-errors-") as d:
        repo=Path(d)
        git(repo,"init","--object-format=sha256",".")
        git(repo,"remote","add","origin",ORIGIN);approved_origin(repo)
        base=git(repo,"ls-remote","--heads","origin",REF,timeout=20)
        parent=[]
        if base:
            git(repo,"fetch","--no-tags","--depth=1","origin",REF,timeout=40)
            sha=git(repo,"rev-parse","FETCH_HEAD")
            git(repo,"read-tree",sha);parent=["-p",sha]
        for row in rows:
            source=repo/"event.json"
            source.write_bytes((json.dumps(row,sort_keys=True)+"\n").encode("ascii"))
            blob=git(repo,"hash-object","-w","--no-filters","event.json")
            git(repo,"update-index","--add","--cacheinfo","100644",blob,"logs/pc/"+row["id"]+".json")
        tree=git(repo,"write-tree")
        if parent and tree==git(repo,"rev-parse",parent[-1]+"^{tree}"):commit=parent[-1]
        else:
            commit=git(repo,"-c","user.name=Kimho AI Diagnostics","-c","user.email=kimho-ai@users.noreply.github.com","commit-tree",tree,*parent,"-m","Kimho PC diagnostic events")
            git(repo,"push","--no-follow-tags","--recurse-submodules=no","origin",commit+":"+REF,timeout=40)
        if git(repo,"ls-remote","--heads","origin",REF,timeout=20).split()[:1]!=[commit]:
            raise RuntimeError("원격 기록 확인 실패")
        for row in rows:(Path(root)/"error-queue"/(row["id"]+".json")).unlink(missing_ok=True)
        return len(rows),commit

class Journal:
    def __init__(self,root,version):
        self.root=Path(root);self.version=version;self.flag=self.root/"share-errors.enabled"
        self.enabled=self.flag.is_file();self.running=False;self.lock=threading.RLock()
        self.rows=pending(root);self.message="전송 전";self.next_try=0
    def capture(self,area,exc):
        try:
            with self.lock:
                self.rows.append(record(self.root,self.version,area,exc))
                self.message="오류 기록 저장 · "+self.rows[-1]["code"]
        except Exception:self.message="오류 기록 저장 실패 · 폴더 권한 확인"
    def state(self):
        with self.lock:return dict(enabled=self.enabled,busy=self.running,count=len(self.rows),events=self.rows[-10:],message=self.message)
    def enable(self,value):
        with self.lock:
            if value:self.flag.touch(exist_ok=True)
            else:self.flag.unlink(missing_ok=True)
            self.enabled=value;self.next_try=0
    def tick(self,manual=False):
        with self.lock:
            if self.running or not self.rows or (not manual and (not self.enabled or self.next_try>time.monotonic())):return
            self.running=True;self.message="오류 기록 전송 중…"
        def work():
            try:
                n,sha=send(self.root)
                msg=f"전송 확인 {n}건 · {sha[:12]}"
            except Exception:
                msg="전송 보류 · GitHub 로그인과 연결 확인 후 다시 시도하세요."
            finally:
                with self.lock:
                    self.rows=pending(self.root);self.message=msg;self.running=False;self.next_try=time.monotonic()+300
        threading.Thread(target=work,daemon=True).start()
