"""Verified first-run Windows CPU model/runtime provisioning. No API key or cloud chat."""
from __future__ import annotations
from contextlib import contextmanager
import tempfile, stat
import ctypes, hashlib, json, os, shutil, socket, ssl, subprocess, sys, time, urllib.error, urllib.request, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

MODEL_URL="https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/8e42d41f70cb6c571f58c3f31bd9287b372d97cc/Qwen3-0.6B-Q4_K_M.gguf"
MODEL_SHA="b0638f08417a2d3c8652760462eb5407c6e30173cf9608ad0820757a281eea0e"
MODEL_SIZE=396704416
ENGINE_URL="https://github.com/ggml-org/llama.cpp/releases/download/b13638/llama-b13638-bin-win-cpu-x64.zip"
ENGINE_SHA="a95433848762a7c73f20f34df741c4b537e4b4b64b7807c09fd927f0ff731079"
ENGINE_SIZE=27764963
VC_REDIST_URL="https://aka.ms/vc14/vc_redist.x64.exe"
VC_DLLS=("MSVCP140.dll","VCRUNTIME140.dll","VCRUNTIME140_1.dll")

def missing_vc_runtime(system_dir=None, loader=None):
    """Check the DLLs in Windows System32, not PyInstaller's temporary DLLs."""
    if system_dir is None:
        if os.name != "nt":return []
        system_dir=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"
    if loader is None:
        loader=ctypes.WinDLL
    missing=[]
    for name in VC_DLLS:
        path=Path(system_dir)/name
        try:
            if not path.is_file():raise OSError("Not installed")
            loader(str(path),winmode=0x00000800)
        except OSError:missing.append(name)
    return missing

def require_vc_runtime():
    missing=missing_vc_runtime()
    if missing:
        raise RuntimeError("Microsoft Visual C++ x64 런타임 필요: "+", ".join(missing)+
                           ". 공식 설치 후 앱을 다시 실행하세요: "+VC_REDIST_URL)


def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def valid(path,size,digest):
    return path.is_file() and path.stat().st_size==size and sha(path)==digest

def allowed(url):
    u=urlsplit(url);host=(u.hostname or "").lower()
    return u.scheme=="https" and u.username is None and u.password is None and u.port in (None,443) and (
        host in ("github.com","huggingface.co","hf.co") or host.endswith((".githubusercontent.com",".huggingface.co",".hf.co")))

class VerifiedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError("Blocked unsafe download redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def public_tls_context():
    """Keep OS roots and add the packaged Mozilla public CA bundle."""
    import certifi
    context=ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context

def windows_tls_context():
    """Use native Windows chain building, including managed enterprise roots."""
    import truststore
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

def missing_issuer(error):
    reason=error.reason if isinstance(error,urllib.error.URLError) else error
    if not isinstance(reason,ssl.SSLCertVerificationError):return False
    code=getattr(reason,"verify_code",None)
    # OpenSSL issuer-chain failures and CryptoAPI untrusted root / incomplete chain.
    return isinstance(code,int) and (code in (2,20,21) or (code & 0xffffffff) in (0x800B0109,0x800B010A))

def download_tls_factories():
    return (windows_tls_context,public_tls_context) if os.name=="nt" else (public_tls_context,)

def open_download(request,timeout=45):
    """Open only approved HTTPS with strict certificate and hostname checks."""
    if not allowed(request.full_url):raise ValueError("Unapproved source")
    factories=download_tls_factories()
    for i,factory in enumerate(factories):
        context=factory()
        if context.verify_mode!=ssl.CERT_REQUIRED or not context.check_hostname:
            raise RuntimeError("Unsafe HTTPS configuration")
        opener=urllib.request.build_opener(VerifiedRedirect(),urllib.request.HTTPSHandler(context=context))
        try:
            return opener.open(request,timeout=timeout)
        except (urllib.error.URLError,ssl.SSLCertVerificationError) as error:
            reason=error.reason if isinstance(error,urllib.error.URLError) else error
            if missing_issuer(error) and i+1<len(factories):continue
            if isinstance(reason,ssl.SSLCertVerificationError):
                host=urlsplit(request.full_url).hostname
                detail=getattr(reason,"verify_message",None) or str(reason)
                raise RuntimeError(f"HTTPS 인증서 검증 실패 ({host}): {detail}. Windows 날짜/시간 및 신뢰된 루트 인증서를 확인하세요. 회사 보안망에서는 관리자에게 문의하세요.") from error
            raise

def download(url,target,size,digest,progress):
    if not allowed(url):raise ValueError("Unapproved source")
    part=target.with_suffix(target.suffix+".part")
    if target.is_symlink() or part.is_symlink():raise ValueError("다운로드 경로의 심볼릭 링크는 허용되지 않습니다.")
    if valid(target,size,digest):progress(size,size);return
    target.parent.mkdir(parents=True,exist_ok=True)
    offset=part.stat().st_size if part.exists() else 0
    if offset>=size:
        if valid(part,size,digest):os.replace(part,target);progress(size,size);return
        part.unlink(missing_ok=True);offset=0
    if shutil.disk_usage(target.parent).free<size-offset+64*1024*1024:raise OSError("디스크 여유 공간 부족")
    headers={"User-Agent":"KimhoAI-PC/0.1.7","Accept-Encoding":"identity"}
    if offset:headers["Range"]=f"bytes={offset}-"
    with open_download(urllib.request.Request(url,headers=headers),timeout=45) as response:
        if response.status==200:
            offset=0
            if shutil.disk_usage(target.parent).free<size+64*1024*1024:raise OSError("디스크 여유 공간 부족")
        elif response.status!=206 or response.headers.get("Content-Range")!=f"bytes {offset}-{size-1}/{size}":
            if offset:part.unlink(missing_ok=True)
            raise ValueError("Invalid resume response")
        if response.headers.get("Content-Length") and int(response.headers["Content-Length"])!=size-offset:raise ValueError("Size mismatch")
        with part.open("ab" if offset else "wb") as out:
            count=offset
            progress(count,size)
            while data:=response.read(256*1024):
                count+=len(data)
                if count>size:raise ValueError("Download too large")
                out.write(data);progress(count,size)
            out.flush();os.fsync(out.fileno())
    if part.stat().st_size!=size:raise OSError("Download interrupted; retry to resume")
    if not valid(part,size,digest):part.unlink(missing_ok=True);raise ValueError("SHA-256 mismatch")
    os.replace(part,target)

def download_with_retry(url,target,size,digest,progress):
    """Retry a recoverable transfer once, without relaxing integrity or TLS."""
    for attempt in range(2):
        try:
            return download(url,target,size,digest,progress)
        except urllib.error.HTTPError as exc:
            if exc.code == 416:
                part=target.with_suffix(target.suffix+".part")
                if part.is_file() and not part.is_symlink():part.unlink()
            elif exc.code not in (408,429,500,502,503,504):
                raise
            if attempt:raise
        except (urllib.error.URLError,TimeoutError,ConnectionError,ValueError) as exc:
            if isinstance(exc,urllib.error.URLError) and isinstance(exc.reason,ssl.SSLCertVerificationError):raise
            if isinstance(exc,ValueError) and str(exc) not in ("SHA-256 mismatch","Invalid resume response","Size mismatch","Download too large"):raise
            if attempt:raise
        except OSError as exc:
            if str(exc)!="Download interrupted; retry to resume" or attempt:raise
        time.sleep(.5)

@contextmanager
def provisioning_lock(root,progress,*,name=".prepare.lock",label="AI 준비"):
    # A file lock is released by the OS even after an interrupted process.
    with (root/name).open("a+b") as f:
        if not f.tell():f.write(b"0");f.flush()
        until=time.monotonic()+180
        while True:
            f.seek(0)
            try:
                if sys.platform=="win32":
                    import msvcrt
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic()>=until:raise RuntimeError("다른 창의 작업이 진행 중입니다. 완료 후 다시 시도하세요.")
                progress("다른 창의 "+label+" 완료 대기",0,1)
                time.sleep(.4)
        try:yield
        finally:
            f.seek(0)
            if sys.platform=="win32":msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)

def expected_engine(z,crt):
    if sum(x.file_size for x in z.infolist())>512*1024*1024:raise ValueError("Archive too large")
    files={};servers=[]
    for item in z.infolist():
        path=PurePosixPath(item.filename.replace(chr(92),"/"))
        if path.is_absolute() or ".." in path.parts or ":" in str(path):raise ValueError("Invalid ZIP path")
        if item.is_dir():continue
        if path.name=="llama-server.exe":servers.append(path)
        if path in files:raise ValueError("duplicate ZIP member")
        with z.open(item) as stream:
            digest=hashlib.sha256()
            for chunk in iter(lambda:stream.read(1<<20),b""):digest.update(chunk)
        files[path]=digest.hexdigest()
    if len(servers)!=1:raise ValueError("Server not present")
    server=servers[0]
    if crt:
        for name,digest in crt.items():files[server.parent/name]=digest
    return server,files

def matches_engine(folder,files):
    try:
        remaining={Path(p):v for p,v in files.items()}
        todo=[folder]
        while todo:
            path=todo.pop();info=path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&0x400:return False
            if stat.S_ISDIR(info.st_mode):todo.extend(path.iterdir());continue
            digest=remaining.pop(path.relative_to(folder),None)
            if not digest or not stat.S_ISREG(info.st_mode) or sha(path)!=digest:return False
        return not remaining
    except OSError:return False

def extract_engine(archive,destination,*,bundle=None):
    # Never remove, rename or write into a pre-existing engine. It may be in use.
    destination.parent.mkdir(parents=True,exist_ok=True)
    crt=crt_manifest(bundle) if bundle else {}
    with zipfile.ZipFile(archive) as z:
        server,files=expected_engine(z,crt)
        for folder in [destination,*destination.parent.glob(destination.name+"-ready-*")]:
            if matches_engine(folder,files):return folder/server
        try:
            destination.mkdir()
            fresh=destination
        except FileExistsError:
            fresh=Path(tempfile.mkdtemp(prefix=destination.name+"-ready-",dir=destination.parent))
        try:
            for item in z.infolist():
                if item.is_dir():continue
                path=PurePosixPath(item.filename.replace(chr(92),"/"))
                file=fresh/path;file.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as source,file.open("xb") as out:shutil.copyfileobj(source,out)
            exe=fresh/server
            if bundle:stage_crt(exe.parent,bundle)
            if not matches_engine(fresh,files):raise RuntimeError("실행 엔진 검증 실패. 기존 파일을 보존했습니다.")
            return exe
        except Exception:
            shutil.rmtree(fresh,ignore_errors=True)
            raise

# App-local Microsoft redistributable files bundled from Visual Studio's
# designated Redist directory (not copied from Windows System32).
CRT_ALLOWED={"msvcp140.dll","msvcp140_1.dll","msvcp140_2.dll","msvcp140_atomic_wait.dll","msvcp140_codecvt_ids.dll","vcruntime140.dll","vcruntime140_1.dll","vcruntime140_threads.dll","concrt140.dll"}
CRT_REQUIRED={name.lower() for name in VC_DLLS}

BUNDLED_CRT=Path(__file__).resolve().parents[1]/"kimho_crt"

def bundled_crt():
    return BUNDLED_CRT

def crt_manifest(bundle):
    bundle=Path(bundle) if bundle else bundled_crt()
    if not bundle.is_dir():return {}
    manifest=json.loads((bundle/"manifest.json").read_text(encoding="utf-8-sig"))
    if not isinstance(manifest,dict) or not CRT_REQUIRED.issubset(manifest) or not set(manifest).issubset(CRT_ALLOWED):
        raise RuntimeError("번들 C++ 런타임 목록 오류")
    for name,digest in manifest.items():
        source=bundle/name
        if not source.is_file() or source.is_symlink() or not isinstance(digest,str) or len(digest)!=64 or sha(source)!=digest:
            raise RuntimeError("번들 C++ 런타임 무결성 오류: "+name)
    return manifest

def stage_crt(destination,bundle=None):
    bundle=Path(bundle) if bundle else bundled_crt()
    manifest=crt_manifest(bundle)
    if not manifest:return False
    for name,digest in manifest.items():
        target=Path(destination)/name
        shutil.copyfile(bundle/name,target)
        if sha(target)!=digest:raise RuntimeError("C++ 런타임 복사 오류")
    return True

def clean_child_env():
    env=os.environ.copy()
    base=getattr(sys,"_MEIPASS",None)
    if base:
        root=os.path.normcase(os.path.abspath(base))
        paths=[]
        for entry in env.get("PATH","").split(os.pathsep):
            if not entry:continue
            value=os.path.normcase(os.path.abspath(entry))
            if value!=root and not value.startswith(root+os.sep):paths.append(entry)
        env["PATH"]=os.pathsep.join(paths)
    return env

def external_popen(command,**kwargs):
    # PyInstaller sets DLL directory for its own process; external binaries
    # must use their own app-local or standard Windows libraries instead.
    base=getattr(sys,"_MEIPASS",None)
    if os.name=="nt" and base:
        kernel=ctypes.windll.kernel32
        if not kernel.SetDllDirectoryW(None):raise OSError("Windows DLL 검색 경로 초기화 실패")
        try:return subprocess.Popen(command,env=clean_child_env(),**kwargs)
        finally:kernel.SetDllDirectoryW(str(base))
    return subprocess.Popen(command,env=clean_child_env(),**kwargs)

MODELS={
    "large":("qwen3-8b-q4km.gguf","https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf",5027783488,"d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"),
    "max":("qwen3-32b-q4km.gguf","https://huggingface.co/Qwen/Qwen3-32B-GGUF/resolve/main/Qwen3-32B-Q4_K_M.gguf",19762149024,"efd971561896866f0e910cce52761ca77b1b138090c7f15fe284676d57d1f689"),
    "fast":("qwen3-06b-q4km.gguf",MODEL_URL,MODEL_SIZE,MODEL_SHA),
    "quality":("qwen3-4b-q4km.gguf","https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",2497280256,"7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5")
}

BOOT_LIMITS={"fast":(8192,180),"quality":(4096,360),"large":(8192,600),"max":(8192,1000)}
# Extra budget for KV cache, working buffers and other programs.
RESERVE={"large":3,"max":5}

def available_ram():
    if os.name!="nt":return None
    class Status(ctypes.Structure):
        _fields_=[("length",ctypes.c_uint32),("load",ctypes.c_uint32),("total",ctypes.c_uint64),
                  ("available",ctypes.c_uint64),("other",ctypes.c_uint64*5)]
    info=Status();info.length=ctypes.sizeof(info)
    return info.available if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)) else None

def limits(root,profile):
    name,_,size,_=MODELS[profile]
    free=available_ram();disk=shutil.disk_usage(root if root.exists() else root.parent).free
    model=Path(root)/name
    def length(path):
        try:return path.stat().st_size if path.is_file() else 0
        except OSError:return 0
    existing=length(model)
    offset=length(model.with_suffix(".gguf.part"))
    need=(0 if existing==size else size-min(offset,size))+512*1024**2
    minimum=size+RESERVE.get(profile,1)*1024**3
    return dict(ram=free,disk=disk,minimum=minimum,space=need,bytes=size,
                fits=free is not None and free>=minimum and disk>=need)

def check_capacity(root,profile):
    if profile not in RESERVE:return
    m=limits(root,profile)
    if not m["fits"]:
        raise RuntimeError(f"큰 모델을 시작하려면 사용 가능 RAM {m['minimum']/2**30:.1f} GiB, 디스크 {m['space']/2**30:.1f} GiB 이상이 필요합니다. 작은 모델을 선택하거나 다른 앱을 종료하세요.")

class LocalRuntime:
    def __init__(self,root):
        self.root=Path(root);self.process=None;self.port=None;self.profile="fast";self.active_profile=None
    def prepare(self,progress,*,offline=False):
        if os.name!="nt":raise RuntimeError("This portable runtime targets Windows 64-bit.")
        # An app-local redistributable avoids requiring an administrator install.
        if not bundled_crt().is_dir():require_vc_runtime()
        self.root.mkdir(parents=True,exist_ok=True)
        with provisioning_lock(self.root,progress):
            return self._prepare_locked(progress,offline)
    def _prepare_locked(self,progress,offline):
        check_capacity(self.root,self.active_profile or self.profile)
        filename,url,size,digest=MODELS[self.active_profile or self.profile]
        archive=self.root/"llama-b13638.zip";model=self.root/filename
        if offline:
            if not valid(archive,ENGINE_SIZE,ENGINE_SHA) or not valid(model,size,digest):
                raise RuntimeError("오프라인 복구에 필요한 검증된 파일이 없습니다. 수동 AI 시작으로 복구하세요.")
            progress("AI 실행 엔진",ENGINE_SIZE,ENGINE_SIZE)
            progress("AI 모델",size,size)
        else:
            download_with_retry(ENGINE_URL,archive,ENGINE_SIZE,ENGINE_SHA,lambda n,t:progress("AI 실행 엔진",n,t))
            download_with_retry(url,model,size,digest,lambda n,t:progress("AI 모델",n,t))
        progress("AI 엔진 파일 검증",0,1)
        exe=extract_engine(archive,self.root/"llama-b13638",bundle=bundled_crt())
        progress("AI 엔진 파일 검증",1,1)
        return exe,model
    def start(self,progress,*,offline=False):
        self.stop();self.active_profile=self.profile
        try:exe,model=self.prepare(progress,offline=offline)
        except (RuntimeError,OSError) as exc:
            if self.profile=="fast" or "종료 요청" in str(exc):raise
            name,_,size,digest=MODELS["fast"]
            if not valid(self.root/name,size,digest):raise
            progress("선택한 모델 준비 실패 · 저장된 0.6B로 연결",0,1)
            self.active_profile="fast"
            exe,model=self.prepare(progress,offline=True)
            return self._boot(exe,model,progress,*BOOT_LIMITS["fast"])
        context,seconds=BOOT_LIMITS[self.profile]
        if self.profile=="quality":
            context=getattr(self,"quality_context",context)
            if context>=8192:seconds=600
        try:return self._boot(exe,model,progress,context,seconds)
        except (TimeoutError,RuntimeError) as exc:
            if "DLL" in str(exc) or "종료 요청" in str(exc):raise
            progress("AI 시작 실패 · 메모리 절약 모드로 재시도",0,1)
            if self.profile=="quality" and context>4096:
                progress("고급 4B 유지 · 4096 토큰으로 다시 준비",0,1)
                try:return self._boot(exe,model,progress,4096,480)
                except (TimeoutError,RuntimeError) as retry:
                    if "DLL" in str(retry) or "종료 요청" in str(retry):raise
            if self.profile!="fast":
                filename,_,size,digest=MODELS["fast"]
                fast=self.root/filename
                if valid(fast,size,digest):
                    progress("모델 로딩 실패 · 검증된 0.6B로 이번 세션만 전환",0,1)
                    self.active_profile="fast"
                    return self._boot(exe,fast,progress,4096,180)
            return self._boot(exe,model,progress,2048,240)

    @staticmethod
    def available_cpus():
        count=getattr(os,"process_cpu_count",os.cpu_count)() or 1
        if os.name=="nt" and count<=64:
            mask=ctypes.c_size_t();system=ctypes.c_size_t()
            if ctypes.windll.kernel32.GetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.byref(mask),ctypes.byref(system)) and mask.value:
                count=min(count,mask.value.bit_count())
        return max(1,count)

    @staticmethod
    def worker_threads(percent=100):
        return max(1,LocalRuntime.available_cpus()*percent//100)

    def _boot(self,exe,model,progress,context,limit):
        with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
        log_path=self.root/f"engine-start-{os.getpid()}-{context}-{model.stem}.log"
        threads=self.worker_threads(getattr(self,"cpu_percent",100))
        self.active_threads=threads;self.active_context=context
        ram=available_ram() or 0
        # llama-server divides the context pool across slots. Preserve per-chat budget.
        slots=2 if self.active_profile in ("fast","quality") and context>=8192 and threads>=4 and ram>=(6 if self.active_profile=="fast" else 10+context//4096)*1024**3 else 1
        self.active_slots=slots
        args=[str(exe),"-m",str(model),"--alias","local","--host","127.0.0.1","--port",str(port),"-c",str(context*slots),"--parallel",str(slots),"-t",str(threads),"--threads-batch",str(threads),"--reasoning","off"]
        with log_path.open("wb") as log:
            self.process=external_popen(args,cwd=str(exe.parent),stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=flags)
        # Publish the port only once the model is healthy.
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            started=time.monotonic();notice=0
            while time.monotonic()-started<limit:
                elapsed=int(time.monotonic()-started)
                if elapsed>=notice:
                    progress(f"AI 모델 로딩 · {elapsed}초 / 최대 {limit}초 · 문맥 {context}",0,1)
                    notice=elapsed+5
                exit_code=self.process.poll()
                if exit_code is not None:
                    if exit_code & 0xffffffff == 0xC0000135:
                        raise RuntimeError("Windows DLL 누락: Visual C++ x64 설치/복구 후 다시 시작하세요: "+VC_REDIST_URL)
                    raise RuntimeError(f"AI 엔진 종료 (0x{exit_code & 0xffffffff:08X}). CPU/메모리 또는 실행 엔진 호환성 점검 필요. 엔진 기록: {log_path}")
                try:
                    with opener.open(f"http://127.0.0.1:{port}/health",timeout=1) as r:
                        if r.status==200:self.port=port;return port
                except OSError:pass
                time.sleep(.5)
            raise TimeoutError("AI 모델 시작 제한시간 초과 · 빠른 모델(0.6B)로 변경하거나 다른 AI 창을 종료하세요. 엔진 기록: "+str(log_path))
        except Exception:self.stop();raise
    def healthy(self,timeout=3):
        from kimho_pc.inference import NoRedirect
        if not self.is_alive():return False
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        try:
            with opener.open(f"http://127.0.0.1:{self.port}/health",timeout=timeout) as r:
                return r.status==200
        except OSError:return False

    def is_alive(self):
        process=self.process
        return self.port is not None and process is not None and process.poll() is None
    def stop(self):
        p=self.process;self.process=None;self.port=None
        if p is not None and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
