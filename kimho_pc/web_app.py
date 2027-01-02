"""Local browser dashboard. Loopback, authenticated API, no arbitrary execution."""
from __future__ import annotations
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from kimho_pc.runtime import provisioning_lock, LocalRuntime, ENGINE_SIZE, MODEL_SIZE, VC_REDIST_URL
from kimho_pc.shared import SharedChat, PairingBridge
from kimho_pc import maintenance,commands
from kimho_pc.conversations import ConversationStore
from kimho_pc.inference import local_chat,TransportError
from kimho_pc.research import classify, plan_for, research, source_text, prompt_reference, DOCS
from kimho_pc.chat_development import make_draft, report
from kimho_pc.devtools import prepare_workspace, automatic_candidate
from kimho_pc.github_sync import ci_status, SHA
from kimho_pc.diagnostics import inspect_installation
from kimho_pc.updates import latest_release
from kimho_android.bridge.server import RenderQueue

from kimho_pc.runtime import MODELS,limits,check_capacity
from kimho_pc.quality import goals_for,STYLES
from kimho_pc import outbox,review_cache,batch_state,intent,error_log
from kimho_pc import team,handoff,areas
VERSION="0.21.0"
WEB_ROOT=Path(__file__).resolve().with_name("web")
MAX_REQUEST=192*1024
MODES={"auto","chat","web","develop"}

class RequestError(ValueError):
    def __init__(self,message,code=400,**extra):
        super().__init__(message);self.code=code;self.extra=extra

class BrowserApp:
    def __init__(self,root,*,runtime=None,shared=None,renderer=None,session=False):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.journal=error_log.Journal(self.root,VERSION)
        self.merge_report=""
        self.tabs={};self.tab_queue=[];self.active_tab=None;self.side_tab=None
        self.stopping=False;self.peers=[];self.next_housekeeping=0;self.cleaned=0
        self.instance=None;self.batch_root=self.root
        if session:
            self.instance=self.root/"sessions"/(str(os.getpid())+".json")
            self.instance.parent.mkdir(exist_ok=True)
            with provisioning_lock(self.root,lambda *_:None,name=".sessions.lock"):
                if not (self.root/"automatic-v21.configured").exists():
                    (self.root/"auto-sync.enabled").touch()
                    (self.root/"watch-source.enabled").touch()
                    (self.root/"review-before-save.enabled").unlink(missing_ok=True)
                    (self.root/"automatic-v21.configured").touch()
                self.heartbeat(False)
                if self.peers:
                    self.batch_root=self.instance.parent/("batch-"+secrets.token_hex(6))
                    self.batch_root.mkdir()
                self.heartbeat(False)
        self.reported_videos=set();self.browser_error_at=None
        self.runtime=runtime or LocalRuntime(self.root/"models")
        self.shared=shared or SharedChat(self.model_chat);self.render=renderer or RenderQueue(self.root/"renders")
        self.repair_flag=self.root/"repair-before-send.enabled"
        self.no_repair=self.root/"automatic-repair.disabled"
        self.sync_flag=self.root/"auto-sync.enabled"
        self.boot_flag=self.root/"auto-launch.enabled"
        self.pending_build=self.root/"pending-build.txt"
        self.watch_flag=self.root/"watch-source.enabled";self.next_read=0;self.reading=False;self.read_notice=""
        self.catalog={};self.team_status="자동 전송 꺼짐";self.next_poll=0;self.polling=False
        self.local_rules=self.root/"maintained-rules.enabled"
        self.auto_develop=not (self.root/"review-before-save.enabled").exists()
        self.shared.direct_answers=(self.root/"direct-answers.enabled").is_file()
        self.bridge=PairingBridge();self.conversations=ConversationStore(self.root/"conversations.sqlite3")
        self.lock=threading.RLock();self.busy=False;self.status="질문을 보내면 AI가 자동 준비됩니다."
        self.progress=None;self.pending=None;self.error=None;self.sources=[];self.preview=None
        self.workspace=None;self.edit=None;self.approval=None;self.last_sync=None;self.github="연결 전"
        self.run_rows=[]
        self.batch_counts={"completed":0}
        self.batch_tickets={}
        self.remaining,self.failed_goals,self.batch_offline=batch_state.load(self.batch_root,tickets=self.batch_tickets,progress=self.batch_counts)
        self.batch_active=False;self.pause_requested=False;self.batch_warning=""
        self.sent=outbox.sent_history(self.root);self.saved_changes=outbox.pending(self.root);self.queue=[];self.batch=[];self.profile="fast"
        self.run_rows,self.batch=batch_state.load_report(self.batch_root,self.remaining,self.failed_goals,self.batch_counts)
        try:
            saved=(self.root/"model-profile.txt").read_text(encoding="ascii").strip()
            if saved in MODELS:self.profile=saved
        except OSError:pass
        self.runtime.profile=self.profile
        try:
            config=json.loads((self.root/"cpu.json").read_text(encoding="utf8"))
            percent,context=config["percent"],config["context"]
            if type(percent)!=int or percent not in (25,50,75,100) or type(context)!=int or context not in (4096,8192,16384,32768):raise ValueError()
        except (OSError,ValueError,TypeError,KeyError):percent,context=100,8192
        self.runtime.cpu_percent=percent;self.runtime.quality_context=context
        self.pair_info=None;self.diagnostic="아직 점검하지 않았습니다.";self.release=None
        self.quit=threading.Event();self.worker=None
        self.engine_guard=threading.Lock()
        self.cold_flag=self.root/"keep-hot.disabled"
        self.warming=False;self.next_health=0;self.failures=0;self.restarts=0
        self.health_note="자동 점검 대기"
        self.samples=0;self.successes=0
        self.request_count=0;self.request_ok=0;self.request_limited=0;self.request_recovered=0;self.last_latency=None
        try:
            cached=(self.root/"last-github-sync.txt").read_text(encoding="ascii").strip()
            if SHA.fullmatch(cached):self.last_sync=cached
        except OSError:pass

        self.queue,skipped=review_cache.restore(self.root) if self.batch_root==self.root else ([],0)
        if self.queue:
            self.batch=[f"{i}. {item[2]} · 미승인 수정안 복원" for i,item in enumerate(self.queue,1)]
            self.status=f"미승인 수정안 {len(self.queue)}건 복원 · 기능개선 메뉴에서 검토하세요."
            self.activate(self.queue.pop(0))
        if skipped:self.status+=f" 원본 변경 또는 손상으로 {skipped}건 복원 보류."

        recovered={x[2] for x in self.queue}
        if self.preview:recovered.add(self.preview["goal"])
        self.remaining=[g for g in self.remaining if g not in recovered]
        if self.remaining:self.status+=f" 미완료 목표 {len(self.remaining)}건 · 기능개선에서 이어서 실행 가능"

    def heartbeat(self,busy):
        if not self.instance:return
        now=time.time()
        batch_state.atomic_json(self.instance,dict(at=now,busy=busy,version=VERSION))
        peers=[]
        for f in self.instance.parent.glob("*.json"):
            if f==self.instance or not f.stem.isdigit() or f.is_symlink():continue
            try:
                if f.stat().st_size>1024:continue
                entry=json.loads(f.read_text(encoding="utf8"))
                if 0<=now-entry["at"]<=12:peers.append({"pid":f.stem,"busy":bool(entry["busy"])})
                elif now-entry["at"]>86400:f.unlink(missing_ok=True)
            except (ValueError,KeyError,TypeError,OSError):pass
        self.peers=peers

    def tick_local(self):
        try:
            self.heartbeat(self.busy or bool(self.side_tab))
            if self.peers and not self.busy:
                self.saved_changes=outbox.pending(self.root);self.sent=outbox.sent_history(self.root)
            if time.monotonic()<self.next_housekeeping:return
            self.next_housekeeping=time.monotonic()+60
            cutoff=time.time()-86400
            for folder,pattern in [(self.root,"*.tmp"),(self.root/"models","engine-start-*.log"),(self.root/"outbox","*/record-*.tmp")]:
                for f in folder.glob(pattern):
                    if not re.fullmatch(r"(?:(?:last-run|unfinished|cpu)\.[a-f0-9]{32}|record-[a-f0-9]{32})\.tmp|engine-start-\d+-[\w.-]+\.log",f.name):continue
                    if f.is_symlink() or not f.resolve().is_relative_to(self.root.resolve()) or f.stat().st_mtime>=cutoff:continue
                    if f.name.startswith("engine-start-") and f.name.split("-")[2] in [str(os.getpid()),*(p["pid"] for p in self.peers)]:continue
                    f.unlink(missing_ok=True);self.cleaned+=1
        except OSError:pass

    def save_batch(self):
        try:
            batch_state.write(self.batch_root,self.remaining,self.failed_goals,self.batch_offline,tickets=self.batch_tickets,completed=self.batch_counts["completed"],failure_rows=self.run_rows)
            batch_state.save_report(self.batch_root,self.remaining,self.failed_goals,self.batch_counts["completed"],self.run_rows,self.batch)
            self.batch_warning=""
        except OSError:self.batch_warning="진행 내역 저장 실패 · 디스크와 폴더 권한을 확인하세요."

    def set_status(self,text,progress=None):
        with self.lock:self.status=text;self.progress=progress

    def model_cached(self,profile=None):
        profile=profile or self.profile
        try:
            return all(p.is_file() and p.stat().st_size==size for p,size in ((self.runtime.root/"llama-b13638.zip",ENGINE_SIZE),(self.runtime.root/MODELS[profile][0],MODELS[profile][2])))
        except OSError:return False

    def download_progress(self,name,n,total):
        if self.quit.is_set() or self.stopping:raise RuntimeError("종료 요청")
        def finite(value):
            return max(0,value) if type(value) in (int,float) and value<float("inf") else 0
        n,total=finite(n),finite(total)
        if total:n=min(total,n)
        if total==1:
            self.set_status("AI 엔진 시작 중…" if n else name+"…")
            return
        self.set_status(f"{name}: {n/1e6:.1f}/{total/1e6:.1f} MB",min(100,round((n/total)*100)) if total else None)
        if name=="AI 모델" and total and n==total:self.set_status("AI 모델 준비 완료 · 엔진 시작 중…")

    def responsive(self):
        try:
            return bool(self.runtime.is_alive() and getattr(self.runtime,"healthy",lambda:True)())
        except OSError:
            return False

    def ensure_runtime(self,offline=False,force=False):
        with self.engine_guard:
            if self.quit.is_set() or self.stopping:raise RuntimeError("종료 요청")
            if not force:
                for attempt in range(2):
                    if not self.runtime.is_alive():break
                    if self.responsive():
                        self.failures=0
                        self.health_note="정상"
                        return self.runtime.port
                    if not attempt and self.quit.wait(.25):raise RuntimeError("종료 요청")
            recovering=force or self.runtime.is_alive()
            self.set_status("로컬 AI 준비 중…")
            self.bridge.stop()
            with self.lock:self.pair_info=None
            port=self.runtime.start(self.download_progress,offline=True) if offline else self.runtime.start(self.download_progress)
            context=getattr(self.runtime,"active_context",4096)
            self.shared.history_bytes=8400*min(4,context//4096) if getattr(self.runtime,"active_profile",None)=="quality" and type(context)==int and context>=8192 else 8400
            if recovering:self.restarts+=1
            self.health_note="연결 확인";self.failures=0
            return port

    def infer(self,request,body,port,**kwargs):
        started=time.monotonic()
        previous=self.restarts
        self.request_count+=1
        try:
            result=self._infer_once_or_recover(request,body,port,**kwargs)
            if isinstance(result,dict) and result.get("quality_limited") is True:self.request_limited+=1
            else:self.request_ok+=1
            self.request_recovered+=int(self.restarts>previous)
            return result
        finally:self.last_latency=round(time.monotonic()-started,1)

    def _infer_once_or_recover(self,request,body,port,**kwargs):
        """Retry inference only. Never replay a save, merge, or remote submission."""
        try:
            return request(body,port,**kwargs)
        except Exception as exc:
            if not isinstance(exc,TransportError) and self.responsive():raise
            if self.quit.is_set() or self.pause_requested:raise
            self.journal.capture("engine",exc)
            self.set_status("AI 응답 중단 · 저장한 모델로 복구 후 한 번 재시도")
            current=self.runtime.port
            if (isinstance(exc,TransportError) and getattr(exc.__cause__,"code",None) in (429,503)
                    and current==port and current):
                self.set_status("AI 준비 상태 재확인 중…")
                for delay in (.25,.5,1):
                    if self.quit.wait(delay) or self.pause_requested:raise
                    if self.responsive():
                        self.set_status("기존 AI 연결 복구 · 요청 재시도")
                        response=request(body,current,**kwargs)
                        self.request_recovered+=1
                        return response
            if not current or current==port or not self.responsive():
                current=self.ensure_runtime(offline=True,force=True)
            return request(body,current,**kwargs)

    def model_chat(self,body,port):
        # Larger CPU-only models need a longer response window; keep fast model
        # requests bounded and honor the model actually running after fallback.
        profile=getattr(self.runtime,"active_profile",None) or self.profile
        timeout={"fast":300,"quality":480,"large":720,"max":900}.get(profile,300)
        context=getattr(self.runtime,"active_context",0)
        if profile=="quality" and type(context)==int and context>=8192:
            return local_chat(body,port,timeout=1200 if context>=32768 else 960,max_tokens=min(8192,context//4))
        return local_chat(body,port,timeout=timeout)

    def code_relay(self,body,port):
        if self.runtime.is_alive() and self.runtime.port:port=self.runtime.port
        return self.infer(self.model_chat,body,port)

    def health_summary(self):
        idle=f"대기 점검 {self.successes}/{self.samples}회" if self.samples else "대기 점검 전"
        if not self.request_count:return idle+" · AI 요청 전"
        return (f"실제 요청 성공 {self.request_ok}/{self.request_count}회 ({100*self.request_ok/self.request_count:.1f}%)"
                f" · 답변 보완 필요 {self.request_limited}회 · 복구 성공 {self.request_recovered}회 · 최근 처리 {self.last_latency if self.last_latency is not None else '진행 중'}초 · "+idle)

    def tick_engine(self):
        if (self.busy or self.side_tab or self.warming or self.quit.is_set() or self.pair_info or
            time.monotonic()<self.next_health or self.cold_flag.exists()):return
        self.next_health=time.monotonic()+15
        if not self.runtime.is_alive() and not (self.model_cached() or (self.profile!="fast" and self.model_cached("fast"))):return
        self.warming=True
        def monitor():
            try:
                with self.engine_guard:
                    if self.busy or self.quit.is_set() or self.pair_info:return
                    running=self.runtime.is_alive()
                    ok=running and self.responsive()
                    if running and not ok:
                        if self.quit.wait(.25) or self.busy:return
                        ok=self.responsive()
                    if running or self.health_note in ("정상","연결 확인"):
                        self.samples+=1;self.successes+=int(ok)
                    if ok:
                        self.health_note="정상";self.failures=0;return
                    if self.busy or self.cold_flag.exists():return
                    recovering=self.health_note not in ("자동 점검 대기","준비 중") or running
                    def progress(name,n,total):
                        if self.quit.is_set() or self.cold_flag.exists():raise RuntimeError("종료 요청")
                        self.health_note=name
                    self.health_note="준비 중"
                    self.runtime.start(progress,offline=True)
                    self.restarts+=int(recovering);self.failures=0;self.health_note="정상"
            except Exception as exc:
                self.failures+=1
                self.health_note="자동 준비 실패 · "+str(exc)[:130]
                self.next_health=time.monotonic()+min(300,15*2**min(5,self.failures))
            finally:self.warming=False
        self.monitor=threading.Thread(target=monitor,daemon=True)
        self.monitor.start()

    def bundle(self,rows):
        # Bind one confirmation to the exact review queue and local patches displayed.
        drafts=([(self.workspace,self.edit,self.preview["goal"])] if self.approval else [])+self.queue
        entries=[(w.branch,w.base,e.relative,e.diff) for w,e,_ in drafts]
        entries.extend((r["id"],r.get("base"),r["file"],r["diff"]) for r in rows)
        token=hashlib.sha256(json.dumps(entries,ensure_ascii=False).encode()).hexdigest()
        return {"token":token,"files":[x[2] for x in entries],
                "reviews":[{"file":e.relative,"diff":e.diff} for _,e,_ in drafts]}

    def publish_all(self,body):
        if body.get("confirmed") is not True:raise RequestError("일괄 전송 확인 필요")
        rows=outbox.pending(self.root)
        bundle=self.bundle(rows)
        if bundle["token"]!=body.get("token") or not bundle["files"]:
            self.saved_changes=rows
            raise RequestError("대기 목록이 변경되었습니다. 새 목록을 확인하세요.",409)
        def work():
            try:
                while self.approval:
                    w,e=self.workspace,self.edit
                    if (outbox.path_for(self.root,w.branch.split("/")[-1])/"record.json").exists():
                        raise RequestError("다른 창에서 이미 저장한 수정안입니다. 목록을 다시 여세요.")
                    rows.append(outbox.save(self.root,w,e))
                    with self.lock:self.advance()
                result=self.integrate(rows,isolate=True) if body.get("isolate") is True else self.integrate(rows)
                if body.get("from_chat") is True:self.add_exchange("전체 병합 후 푸시",result)
                self.set_status(result+" · 남은 대기 "+str(len(self.saved_changes))+"건")
            finally:
                with self.lock:self.saved_changes=outbox.pending(self.root)
        self.run("전체 수정안 검사 및 병합 중",work)

    def state(self):
        with self.lock:
            videos=self.render.snapshot()
            for item in videos:
                if item.get("state")=="failed" and item.get("id") not in self.reported_videos:
                    self.reported_videos.add(item.get("id"))
                    self.journal.capture("video",RuntimeError(item.get("error","")))
            capacity={key:limits(self.root/"models",key) for key in ("large","max")}
            tabs={k:dict(history=v["chat"].snapshot(),pending=v["pending"],error=v["error"],active=k in (self.active_tab,self.side_tab)) for k,v in self.tabs.items()}
            return {"peers":self.peers,"cleaned":self.cleaned,"slots":getattr(self.runtime,"active_slots",1),"stopping":self.stopping,"side_tab":self.side_tab,"merge_report":self.merge_report,"tabs":tabs,"active_tab":self.active_tab,"cpu_count":LocalRuntime.available_cpus(),"cpu_percent":self.runtime.cpu_percent,"quality_context":self.runtime.quality_context,
                    "active_threads":getattr(self.runtime,"active_threads",None),"active_context":getattr(self.runtime,"active_context",None),"run_rows":list(self.run_rows),"live_commands":[name for name,_ in commands.CATALOG if commands.control(name) in commands.LIVE],"commands":commands.CATALOG,"completed":self.batch_counts["completed"],"sample_summary":self.health_summary(),"warming":self.warming,"keep_hot":not self.cold_flag.exists(),"health_note":self.health_note,"restarts":self.restarts,"capacity":capacity,"repair":self.repair_flag.exists(),"automatic_repair":self.auto_develop and not self.no_repair.exists(),"bundle":self.bundle(self.saved_changes),"active_profile":getattr(self.runtime,"active_profile",None),"reading":self.reading,"watch":self.watch_flag.exists(),"read_notice":self.read_notice,"catalog":self.catalog,"targets":list(areas.TARGETS),"team":self.team_status,"auto_sync":self.sync_flag.exists(),"auto_launch":self.boot_flag.exists(),"bulk":intent.BULK,"journal":self.journal.state(),"auto_develop":self.auto_develop,"direct_answers":self.shared.direct_answers,"sent":list(self.sent),"remaining":list(self.remaining),"batch_active":self.batch_active,"paused":self.pause_requested,
                    "batch_offline":self.batch_offline,"batch_warning":self.batch_warning,"failed_goals":list(self.failed_goals),"outbox":self.saved_changes,"version":VERSION,"profile":self.profile,"batch":list(self.batch),"waiting":len(self.queue),"busy":self.busy,"status":self.status,"progress":max(0,min(100,self.progress)) if type(self.progress) in (int,float) and float("-inf")<self.progress<float("inf") else None,
                    "pending":self.pending,"error":self.error,"engine":self.runtime.is_alive(),
                    "history":self.shared.snapshot(),"sources":list(self.sources),
                    "preview":dict(self.preview) if self.preview else None,
                    "github":self.github,"last_sync":self.last_sync,"pair":self.pair_info,
                    "videos":videos,"diagnostic":self.diagnostic,"release":self.release,
                    "saved":[{"id":i,"title":t,"date":d} for i,t,d in self.conversations.list()]}

    def run(self,label,fn,prompt=None,retry=None):
        with self.lock:
            if self.busy or self.quit.is_set():raise RequestError("다른 작업이 실행 중입니다.",409)
            self.stopping=False;self.busy=True;self.pending=prompt;self.error=None;self.status=label;self.progress=None
            def worker():
                try:fn()
                except Exception as exc:
                    area={"develop":"development","web":"web","chat":"chat"}.get((retry or {}).get("mode"),"chat" if prompt else "app")
                    if "엔진" in str(exc) or "llama-" in str(exc):area="engine"
                    with self.lock:
                        reason=batch_state.failure(exc)
                        self.error={"prompt":prompt,"retry":retry,"message":label+" · "+reason}
                        self.status="작업 실패 · "+reason[:150]
                    self.journal.capture(area,exc)
                finally:
                    with self.lock:
                        self.busy=False;self.pending=None;self.progress=None;self.batch_active=False;self.pause_requested=False
                        if self.stopping:
                            self.status="작업 중지 완료 · 저장된 결과와 남은 작업은 유지됩니다."
                            self.stopping=False
                        self.next_tab()
            thread=threading.Thread(target=worker,daemon=True);thread.start();self.worker=thread

    def add_exchange(self,prompt,answer):
        self.shared.append_tool_exchange(prompt if len(prompt)<=1000 else prompt[:900]+"\n… 대용량 개선 목록 생략",answer[:16000])

    def finish_item(self,results,task,plan,status,note):
        with self.lock:
            self.run_rows.append(dict(task=task,file=plan.relative,status=status,note=note,time=time.strftime("%H:%M:%S")))
            if status=="실패":self.failed_goals.append(task)
            self.batch=(self.batch+[results[-1]])[-50:]
            self.remaining.pop(0)
            self.batch_counts["completed"]+=1
            self.save_batch()

    def batch_report(self):
        state=("멈춤 요청됨" if self.pause_requested else "진행 중") if self.batch_active else ("일시정지" if self.remaining else "대기")
        count=self.batch_counts["completed"]
        report=f"연속개선 {state} · 처리 {count}/{count+len(self.remaining)}건 · 실패 {len(self.failed_goals)}건"
        if self.remaining:
            report+="\n"+("현재" if self.batch_active else "다음")+" · "+self.remaining[0]
            report+="".join("\n대기 · "+task for task in self.remaining[1:6])
            if len(self.remaining)>6:report+=f"\n외 {len(self.remaining)-6}건"
        if not self.remaining and not self.failed_goals and self.batch:
            report+="\n최근 처리 · "+" / ".join(x.split(" · ")[0].split("\n")[0] for x in self.batch[-3:])
        if self.failed_goals:report+="\n실패 · "+" / ".join(self.failed_goals[:5])
        return report

    def queue_command(self,kind,prompt,consent,download):
        if kind=="results":return "\n\n".join(self.batch[-5:]) or "이번 실행에서 처리한 결과가 없습니다."
        if kind=="failures":
            details={r["task"]:r["time"]+" · "+r["note"] for r in self.run_rows if r["status"]=="실패"}
            notes=[t+" · "+details.get(t,"이전 기록에 원인 없음 · 실패만 재시도로 다시 확인") for t in self.failed_goals]
            if self.error:notes.append(self.error["message"])
            if "보류" in self.team_status or "오류" in self.team_status:notes.append(self.team_status)
            return "\n".join(notes) or "실패한 목표가 없습니다."
        if not self.remaining:return "대기 작업이 없습니다. ‘연속개선: 채팅 인식 개선; 영상 화질 개선’으로 시작하세요."
        done=self.batch_counts["completed"]
        protected=int(self.batch_active)
        queue=list(self.remaining)
        message="작업 목록 · "+("로컬 전용" if self.batch_offline else "온라인")
        if kind=="append":
            body=re.split("[:：]",prompt,maxsplit=1)[-1].strip()
            if not body or re.search(r"하지\s*(마|말)|취소|중지|중단|금지|보류|[?？]",body):
                raise RequestError("추가할 목표만 입력하세요. 예) 작업 추가: 영상 화질 개선")
            try:new=goals_for(body)
            except ValueError as e:raise RequestError(str(e)) from e
            if any(t.startswith("/") or commands.control(t) for t,_ in new):
                raise RequestError("명령 대신 개선할 기능을 적어 주세요.")
            known=set(queue+self.failed_goals)
            extra=[(t,p) for t,p in new if t not in known]
            if not extra:return "이미 목록에 있는 목표입니다. 실패 항목은 ‘실패만 재시도’를 사용하세요."
            queue.extend(t for t,p in extra)
            if done+len(queue)>50 or len("\n".join(queue+self.failed_goals))>12000:
                raise RequestError("한 묶음은 50건, 미완료와 실패 목표는 합쳐서 12,000자 이내입니다.")
            if not self.batch_offline and self.batch_active and not self.auto_develop:
                if consent is not True:raise RequestError("추가 목표 공개 검색어 · "+", ".join(p.query for _,p in extra),409,consent="public")
                if download is not True and not self.runtime.is_alive() and not self.model_cached() and any(t not in (intent.CHAT,*maintenance.GOALS) for t,_ in extra):
                    raise RequestError(self.download_message(),409,consent="download")
            message+=f" · {len(extra)}건 추가 · 중복 {len(new)-len(extra)}건"
        elif kind in ("priority","exclude"):
            pos=int(re.search("[0-9]+",commands.key(prompt))[0])-done-1
            if not protected<=pos<len(queue):raise RequestError("대기 중인 번호만 변경할 수 있습니다. ‘작업 목록’을 확인하세요.",409)
            if len(queue)==1 and kind=="exclude":raise RequestError("마지막 항목은 기능개선 메뉴에서 목록 비우기를 이용하세요.",409)
            task=queue.pop(pos)
            if kind=="priority":queue.insert(protected,task)
            message+=(" · 우선 처리 · " if kind=="priority" else " · 목록에서 제외 · ")+task
        if queue!=self.remaining:
            try:batch_state.write(self.batch_root,queue,self.failed_goals,self.batch_offline,tickets=self.batch_tickets,completed=done,failure_rows=self.run_rows)
            except OSError as e:raise RequestError("목록 저장 실패 · 기존 순서를 유지했습니다.",409) from e
            self.remaining=queue
            try:
                batch_state.save_report(self.batch_root,self.remaining,self.failed_goals,done,self.run_rows,self.batch)
                self.batch_warning=""
            except OSError:self.batch_warning="결과표 저장 실패 · 작업 목록은 저장했습니다."
        rows=[f"{done+i+1}번 {'진행 중' if i<protected else '대기'} · {task}" for i,task in enumerate(queue)]
        return message+"\n"+"\n".join(rows)

    def chat(self,prompt,mode,consent,download,style="normal",offline=False):
        if isinstance(prompt,str) and mode in ("auto","chat") and re.fullmatch(r"(?:/)?(?:현재\s*)?(?:작업|프로세스|전체작업)\s*(?:중지|종료|멈춰)(?:해줘|해주세요)?[.!]?",prompt.strip()):
            self.dispatch({"action":"stop-work"});return
        if style not in STYLES:raise RequestError("답변 설정 오류")
        limit=12000 if mode=="develop" else 1000
        if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=limit:raise RequestError(f"입력 범위는 1~{limit}자입니다.")
        prompt=prompt.strip()
        if mode not in MODES:raise RequestError("지원하지 않는 채팅 모드")
        control=commands.control(prompt) if mode!="web" else None
        if self.busy and not (self.batch_active and control in commands.LIVE):
            raise RequestError("현재 작업 중입니다. 연속개선 중에는 작업 목록, 작업 추가, 순서 변경, 일시정지가 가능합니다.",409)
        if control in commands.LIVE:
            if not self.busy and control!="failures":self.error=None
            if control=="pause":
                if self.batch_active and self.remaining:
                    self.pause_requested=True
                    reply="현재 항목을 마친 뒤 멈춥니다. ‘연속개선 재개’로 이어서 실행하세요."
                else:reply="진행 중인 개선 항목이 없습니다."
            elif control not in ("guide","report"):reply=self.queue_command(control,prompt,consent,download)
            else:reply=commands.HELP if control=="guide" else self.batch_report()
            self.add_exchange(prompt,reply)
            if not self.busy:self.set_status("명령어 안내" if control=="guide" else "연속개선 상태 확인")
            return
        def recognize(text,choice):
            if self.local_rules.exists() and choice in ("auto","chat") and not text.startswith("/"):
                text=re.sub(r"기능개션|기능계선|기능개산|기능개선좀요","기능개선",text)
            return intent.command(text,choice,self.shared.snapshot())
        detected,goal=recognize(prompt,mode)
        if detected=="merge_check":
            if offline:raise RequestError("최신 GitHub 소스 대조는 로컬 전용을 해제한 뒤 실행하세요.")
            if consent is not True:raise RequestError("GitHub에서 최신 소스를 받아 대기 파일을 검사합니다. 전송하지 않습니다.",409,consent="public")
            self.check_merge(prompt)
            return
        retry_failed=detected=="retry"
        if detected in ("resume","retry"):
            if retry_failed and self.remaining:raise RequestError("남은 작업을 먼저 재개하세요.",409)
            targets=self.failed_goals if retry_failed else self.remaining
            if not targets:
                self.add_exchange(prompt,"다시 실행할 실패 항목이 없습니다." if retry_failed else "이어갈 작업이 없습니다. ‘연속개선 시작’으로 새 목록을 실행하세요.")
                return
            detected="develop";goal="\n".join(targets);offline=self.batch_offline
        if detected=="optimize":
            if self.approval:raise RequestError("대기 중인 수정안을 먼저 검토해 주세요.",409)
            for setting in ("auto-develop","automatic-repair","keep-hot","direct-answers"):
                self.dispatch(dict(action=setting,enabled=True))
            self.add_exchange(prompt,"자동 개발, 자동 개발 코드 충돌 복구, 설치된 AI 미리 준비, 핵심 답변을 켰습니다. GitHub 자동 전송과 예약 설정은 유지합니다.")
            self.set_status("자체 개선 설정 적용 완료")
            return
        if detected in ("self_on","self_off","self_status"):
            if detected!="self_status":
                self.dispatch({"action":"auto-develop","enabled":detected=="self_on"})
            def report_mode():
                status="자체 기능개선 "+("켜짐" if self.auto_develop else "꺼짐 · 검토 후 저장")
                detail="GitHub 자동 전송 "+("켜짐" if self.sync_flag.exists() else "꺼짐")
                detail+=" · 자동 개발 충돌 복구 "+("켜짐" if self.repair_flag.exists() or self.auto_develop and not self.no_repair.exists() else "꺼짐")
                self.add_exchange(prompt,status+" · "+detail+"\n‘자체 기능개선 실행’으로 답변·채팅 인식·엔진을 한 번 점검합니다. 반복 예약은 시작하지 않습니다.")
                self.set_status(status)
            self.run("설정 확인 중",report_mode,prompt)
            return
        if detected=="inspect":
            if not goal:raise RequestError("확인할 문장을 입력해 주세요.")
            kind,value=recognize(goal,"auto")
            labels={"merge_check":"병합 사전 검사","optimize":"자체 개선 설정 최적화","queue":"작업 목록","append":"작업 추가","priority":"대기 순서 변경","exclude":"대기에서 제외","failures":"실패 내역","results":"최근 결과","guide":"명령어 안내","resume":"남은 작업 재개","pause":"일시정지","report":"진행 상황","retry":"실패만 재시도","self_on":"자체 기능개선 켜기","self_off":"자체 기능개선 끄기","self_status":"자체 기능개선 상태","develop":"기능개선","web":"웹 조사","publish_queue":"병합·푸시 확인","queue_status":"전송 대기 조회","engine_status":"엔진 점검","recover_engine":"엔진 재시작","github_connect":"GitHub 연결","github_status":"GitHub 상태","chat":"일반 대화"}
            result="인식 결과 · "+labels.get(kind,"미리보기")+" (실행 안 함)"
            if kind=="develop":
                result+="\n"+"\n".join(f"{i}. {task} → {plan.relative}" for i,(task,plan) in enumerate(goals_for(value),1))
            if kind=="develop" and maintenance.activates(goal):result+="\n전체 요청 실행 시 자체 기능개선을 켭니다."
            if kind=="develop":result+="\n예시 · 미리보기 1번만 실행해줘"
            self.run("인식 확인 중",lambda:(self.add_exchange(prompt,result),self.set_status("인식 확인 완료")),prompt)
            return
        if detected=="selection_error":
            self.run("선택 확인 중",lambda:(self.add_exchange(prompt,goal),self.set_status("선택한 작업 확인 필요")),prompt)
            return
        if detected=="publish_queue" and offline:raise RequestError("오프라인 모드입니다. 전송하려면 오프라인을 해제해 주세요.")
        if detected in ("queue_status","publish_queue"):
            rows=outbox.pending(self.root)
            bundle=self.bundle(rows)
            files=bundle["files"]
            summary=f"검토 {len(bundle['reviews'])}건 · 전송 대기 {len(rows)}건"
            summary+="\n"+"\n".join(dict.fromkeys(files))
            if files and detected=="publish_queue":
                raise RequestError(summary+"\n관련 파일의 가져오기 구문도 맞춰 공개 공유 브랜치에 한 번에 올릴까요?",409,consent="bundle",token=bundle["token"])
            self.run("대기 확인 중",lambda:(self.add_exchange(prompt,summary),self.set_status("전송 대기 확인 완료")),prompt)
            return
        if detected=="recover_engine":
            if self.pair_info:raise RequestError("먼저 휴대폰 연결을 종료하세요.")
            if not (self.model_cached() or self.model_cached("fast")):
                raise RequestError("설치된 모델이 없습니다. AI 준비를 눌러 주세요.")
            def recover():
                self.ensure_runtime(offline=True,force=True)
                self.add_exchange(prompt,"저장된 모델로 AI 엔진을 다시 시작했습니다.")
                self.set_status("AI 복구 완료")
            self.run("로컬 엔진 복구 중",recover,prompt)
            return
        if detected=="engine_status":
            def report_engine():
                status="준비 중" if self.warming else ("정상 응답" if self.responsive() else "연결 대기")
                self.add_exchange(prompt,f"AI 엔진 {status} · 선택 모델 {self.profile} · 실행 모델 {getattr(self.runtime,'active_profile',None) if self.runtime.is_alive() else '없음'} · 이번 실행 중 복구 {self.restarts}회 · {self.health_summary()}")
                self.set_status("AI 엔진 상태 확인 완료")
            self.run("엔진 확인 중…",report_engine,prompt)
            return
        activate=detected=="develop" and maintenance.activates(prompt)
        if activate:
            if self.approval:raise RequestError("기존 검토 항목을 먼저 승인하거나 폐기하세요.",409)
            check=goals_for(goal)
            if self.remaining and [x[0] for x in check]!=self.remaining:raise RequestError("미완료 작업을 먼저 이어서 실행하세요.",409)
            self.dispatch({"action":"auto-develop","enabled":True})
        automatic=detected=="develop" and self.auto_develop
        if detected=="develop" and mode in ("auto","chat") and self.approval and not automatic:
            self.set_status("이미 생성한 수정안이 있습니다 · 검토 후 다음 작업을 실행하세요.")
            self.add_exchange(prompt,"기존 수정안 검토가 먼저 필요합니다. 새로 실행하지 않았습니다.\n"+self.preview["goal"]+" · "+self.preview["file"]+"\n아래 ‘수정안 검토’를 눌러 승인 또는 폐기하세요.")
            return
        if detected=="develop" and mode in ("auto","chat") and self.remaining and "계속" in prompt:
            goal="\n".join(self.remaining);offline=self.batch_offline
        rule_only=detected=="develop" and all(t in (intent.CHAT,*maintenance.GOALS) for t in goal.splitlines())
        if detected in ("web","develop","github_connect","github_status") and consent is not True and not automatic and not (offline and detected=="develop"):
            if detected=="develop":
                plans=goals_for(goal)
                detail=f"공개 검색어: {', '.join(plan.query for _,plan in plans)}\nGitHub·위키백과·Python·NumPy·Pillow·OpenCV 공식 문서 및 kimhorepo 최신 소스를 조회합니다. 원본 소스는 변경하지 않습니다."
            elif detected=="web":detail=f"공개 검색어: {goal}\n위키백과와 GitHub에 검색어만 전송합니다. 개인정보를 포함하지 마세요."
            else:detail="공개 kimhorepo 소스/CI 조회 또는 기존 Git 자격증명을 이용한 푸시 모의 검사를 실행합니다."
            raise RequestError(detail,409,consent="public")
        if not offline and detected in ("chat","develop") and not rule_only and not automatic and not self.runtime.is_alive() and not self.model_cached() and download is not True:
            raise RequestError(self.download_message(),409,consent="download")
        if detected=="develop":
            plans=goals_for(goal)

            with self.lock:
                if self.remaining and not self.busy and [x[0] for x in plans]!=self.remaining:raise RequestError("남은 목표를 이어서 실행하거나 기능개선에서 목록을 비우세요.",409)
                if self.approval is not None and not automatic:raise RequestError("기존 수정안을 먼저 승인 또는 폐기하세요.",409)
        if detected=="web" and not 1<=len(goal)<=200:raise RequestError("공개 검색어는 1~200자입니다.")
        def work():
            with self.lock:self.sources=[]
            if detected=="web":
                self.set_status("공개 웹 자료 검색 중…")
                found=research(goal,technical=True)
                with self.lock:self.sources=[asdict(x) for x in found.sources]
                answer="실제 공개 웹 조회 결과\n"+source_text(found)
                if found.sources and self.runtime.is_alive():
                    self.set_status("웹 자료를 바탕으로 로컬 AI가 답변 중…")
                    try:
                        self.infer(self.shared.request,{"messages":[{"role":"user","content":prompt}]},self.runtime.port,
                            style=style,reference=prompt_reference(found),sources=[x.url for x in found.sources])
                    except Exception:self.add_exchange(prompt,answer)
                else:self.add_exchange(prompt,answer)
                self.set_status("공개 웹 조회 완료")
            elif detected=="develop":
                results=[];saved_count=0;reused=0;live_applied=False
                if (not self.remaining and not retry_failed) or not automatic or offline or not self.sync_flag.exists():self.batch_tickets.clear()
                sync_rows=team.resumed_rows(self.root,self.batch_tickets)
                port=None
                if not automatic and not retry_failed and plans[0][0] not in (intent.CHAT,*maintenance.GOALS,*maintenance.REVIEWED):
                    port=self.ensure_runtime(offline=True) if offline else self.ensure_runtime()
                with self.lock:
                    self.batch_active=True
                    if not self.remaining:
                        self.batch=[]
                        self.run_rows=[]
                        self.failed_goals=[]
                        self.batch_counts["completed"]=0
                    offset=self.batch_counts["completed"]
                    self.remaining=[x[0] for x in plans]
                    self.batch_offline=offline
                    self.save_batch()
                # Online tasks read the current shared branch before each change.
                source_batch=team.Sources() if not offline else outbox.BatchSource(offline)
                checked=None
                performed=set()
                while True:
                    with self.lock:
                        total=self.batch_counts["completed"]+len(self.remaining)
                        if self.pause_requested or not self.remaining:break
                        task=self.remaining[0]
                        index=len(results)+1
                    plan=plan_for(task)
                    performed.add(task)
                    def progress(label):self.set_status(f"{index+offset}/{total} · {label}",round((index+offset-1)*100/total))
                    try:
                        if task in maintenance.REVIEWED and (retry_failed or not offline or outbox.SEED.is_file()):
                            progress("기존 수정 사항과 소스 대조 중")
                            if checked is None:
                                try:checked=source_batch(self.root)
                                except Exception:
                                    if retry_failed:raise
                                    checked=False
                            if checked and not getattr(checked,"notice","") and maintenance.matches(checked.root,task,plan):
                                reused+=1
                                note=("로컬" if offline else "GitHub")+" 기준 "+checked.base[:12]+" · 수정된 함수와 일치"
                                results.append(f"{index}. {task} · {note}")
                                self.finish_item(results,task,plan,"반영됨",note)
                                continue
                        if task not in (intent.CHAT,*maintenance.GOALS) and (index>1 or port is None):
                            port=self.ensure_runtime(offline=True) if offline else self.ensure_runtime()
                        draft=make_draft(self.root,plan,task,port,self.code_relay,progress=progress,offline=offline,allow_local=True,prepare=source_batch)
                        if self.stopping:break
                        if draft.workspace and not offline and not getattr(draft.workspace,"notice","") and draft.workspace.base!=self.catalog.get("sha"):
                            try:self.catalog=team.describe(draft.workspace.root,draft.workspace.base)
                            except Exception:pass
                        with self.lock:
                            self.sources.extend(asdict(x) for x in draft.research.sources)
                            if draft.workspace and not self.approval:self.workspace=draft.workspace
                        if draft.workspace and getattr(draft.workspace,"notice",""):
                            self.github=draft.workspace.notice+" · "+draft.workspace.source+" 사용 중"
                        refs=[s.title for s in draft.research.sources if s.kind=="라이브러리 API"]
                        libraries="로컬 전용" if offline else "참고 API · "+(", ".join(refs) or "문서 미확인")
                        if getattr(draft,"unchanged",False) is True:
                            reused+=1
                            results.append(f"{index}. {task} · AI 제안이 현재 소스와 동일 · 커밋 생략")
                            self.finish_item(results,task,plan,"변경 없음","수정안 동일 · 기능 충족 여부 미검증")
                            continue
                        if getattr(draft,"already_applied",False):
                            reused+=1
                            local_only=offline or bool(getattr(draft.workspace,"notice",""))
                            note="기존 저장본 유지 · 로컬 소스에 이미 반영됨 · 원격 미검증" if local_only else "수신한 GitHub 소스에 이미 반영됨"
                            results.append(f"{index}. {task} · {plan.relative} · {note}")
                            self.finish_item(results,task,plan,"반영됨",note)
                            continue
                        if not draft.valid:raise ValueError(draft.error or "검증 실패")
                        edit=automatic_candidate(draft.workspace.root,*draft.target,draft.replacement)
                        if automatic:
                            progress("소스 검사 통과 · 내 PC에 저장 중…")
                            record=outbox.duplicate(self.root,draft.workspace,edit)
                            is_new=record is None
                            if is_new:
                                record=outbox.save(self.root,draft.workspace,edit,automatic=True)
                                saved_count+=1
                                checkpoint="자동 저장 · "+("커밋 "+record["sha"][:12] if record["sha"] else "패치 "+record["id"])
                            else:
                                reused+=1
                                checkpoint="기존 저장본 유지 · "+record["id"]
                            with self.lock:self.saved_changes=outbox.pending(self.root)
                            if self.sync_flag.exists() and not offline and is_new:
                                sync_rows.append(record)
                                self.batch_tickets[record["id"]]=team.fingerprint(record)
                            if getattr(draft,"rule_based",False):
                                try:
                                    (self.root/"direct-answers.enabled").touch(exist_ok=True)
                                    self.shared.direct_answers=True;live_applied=True
                                except OSError:checkpoint+=" · 답변 규칙 저장 실패"
                        else:
                            checkpoint="검토 대기 · 재시작 시 복원 가능"
                            try:review_cache.remember(self.root,draft,edit,task)
                            except (OSError,ValueError):checkpoint="이 세션에서만 검토 가능"
                            item=(draft.workspace,edit,task)
                            with self.lock:
                                if self.approval:self.queue.append(item)
                                else:self.activate(item)
                        plus=sum(line.startswith("+") and not line.startswith("+++") for line in edit.diff.splitlines())
                        minus=sum(line.startswith("-") and not line.startswith("---") for line in edit.diff.splitlines())
                        origin=getattr(draft.workspace,"source","GitHub")
                        kind="규칙 기반 수정" if getattr(draft,"direct_edit",False) else "기본 규칙 수정안" if getattr(draft,"rule_based",False) else "AI 수정안"
                        outcome="검토 대기" if not automatic else "저장" if is_new else "중복"
                        note=f"+{plus} / −{minus}줄 · {checkpoint}"
                        result=f"{index}. {task} · {kind} · {origin} · {libraries} · 웹 출처 {len(draft.research.sources)}개\n{edit.relative} · +{plus} / −{minus}줄 · 검사 통과 · {checkpoint}"
                    except Exception as exc:
                        if self.stopping:break
                        self.journal.capture("development",exc)
                        outcome="실패";note=batch_state.failure(exc)[:350]
                        result=f"{index}. {task}\n개선안 생성 실패 · {note}"
                    results.append(result)
                    self.finish_item(results,task,plan,outcome,note)
                summary=f"기능개선 실행 결과 · 수정안 {int(bool(self.approval))+len(self.queue)}건 · 이번 실패 {sum('개선안 생성 실패' in x for x in results)}건\n\n"+"\n\n".join(results)
                if automatic:
                    summary=f"기능개선 실행 결과 · 로컬 저장 {saved_count}건 · 중복 {reused}건 · 실패 {sum('개선안 생성 실패' in x for x in results)}건\n\n"+"\n\n".join(results)
                    if all(x in performed for x in (intent.CHAT,*maintenance.GOALS)) and not self.remaining and not self.failed_goals:
                        self.local_rules.touch(exist_ok=True)
                        summary+="\n내장 명령 인식 및 엔진 복구 규칙 적용 완료"
                    if activate:summary+="\n자체 기능개선 켜짐 · 새 명령부터 자동 저장합니다."
                    if live_applied:summary+="\n내장 핵심 답변 규칙 적용 완료 · 다음 질문부터 사용합니다."
                    if sync_rows and not self.remaining and not self.pause_requested and self.sync_flag.exists():
                        message=self.integrate(sync_rows,len(self.failed_goals),isolate=True)
                        summary=summary.replace("\n","\n"+message+"\n",1)
                    else:summary+="\n이번 작업은 자동 전송하지 않았습니다. 기능개선 → 업로드 대기에서 확인하세요."
                if "예약" in prompt:summary+="\n이번 작업만 실행했습니다. 반복 예약은 시작하지 않았습니다."
                if not automatic and self.approval and self.preview["goal"]==intent.CHAT:summary+="\n응답 규칙은 ‘이 PC 답변에 적용’으로 다음 질문부터 사용할 수 있습니다. 소스 승인은 별도입니다."
                if offset:summary+=f"\n누적 처리 {self.batch_counts['completed']}/{total}건 · 누적 실패 {len(self.failed_goals)}건"
                if self.remaining:summary+=f"\n남은 목표 {len(self.remaining)}건 · ‘연속개선 재개’로 이어서 실행하세요."
                elif self.failed_goals:summary+="\n‘실패만 재시도’로 실패 항목만 실행할 수 있습니다."
                if self.approval and not automatic:summary+="\n\n기능개선 · GitHub에서 변경을 순서대로 검토하세요. 전체 병합 버튼으로 한 번에 전송할 수 있습니다."
                if len(summary)>15000:summary=summary[:14500]+"\n… 전체 결과는 기능개선 메뉴에서 확인하세요."
                self.add_exchange(prompt,summary)
                if automatic and not self.remaining:
                    failed=sum("개선안 생성 실패" in x for x in results)
                    label="자동 개발 완료" if not failed else ("자동 개발 일부 실패" if saved_count or reused else "자동 개발 실패")
                    detail=next((r["note"] for r in reversed(self.run_rows) if r["status"]=="실패"),"")
                    self.set_status(f"{label} · 저장 {saved_count}건 · 중복 {reused}건 · 실패 {failed}건"+(" · "+detail[:120] if detail else ""))
                    return
                if reused and not self.remaining and not self.approval and not self.failed_goals:
                    self.set_status("변경 없음 · 작업별 기준 소스는 최근 결과에서 확인하세요.");return
                self.set_status("일시중지 · 남은 목표 "+str(len(self.remaining))+"건" if self.remaining else "수정안 검토 필요 · 승인 전 미적용" if self.approval else "수정안 생성 실패 · 원본 변경 없음")
            elif detected=="github_connect":
                self.connect_github(prompt)
            elif detected=="github_status":
                self.check_github(prompt)
            else:
                port=self.ensure_runtime(offline=True) if offline else self.ensure_runtime()
                self.set_status("로컬 AI가 답변을 생성 중…")
                self.infer(self.shared.request,{"messages":[{"role":"user","content":prompt}]},port,style=style)
                self.set_status("AI 답변 완료")
        self.run("요청 처리 중…",work,prompt,dict(action="chat",mode=mode,prompt=prompt,style=style,offline=offline))

    def download_message(self):
        return "무료 AI 엔진 및 모델 "+f"약 {(MODELS[self.profile][2]+ENGINE_SIZE)/1e9:.2f}GB"+" 다운로드가 필요합니다. 계속할까요?"

    def activate(self,item):
        self.workspace,self.edit,task=item
        self.approval=secrets.token_urlsafe(24)
        self.preview={"id":self.approval,"file":self.edit.relative,"branch":self.workspace.branch,
                      "goal":task,"diff":self.edit.diff,"committed":False}

    def advance(self):
        review_cache.forget(self.root,self.workspace)
        self.preview=None;self.approval=None;self.edit=None
        if self.queue:self.activate(self.queue.pop(0))
        else:self.batch=[]

    def connect_github(self,prompt,login=False):
        self.set_status("Git Credential Manager 로그인 대기…" if login else "GitHub 연결 점검 중…")
        lines=outbox.local_check(self.root);stage="Git 설치"
        try:
            if not outbox.git_exe():raise RuntimeError("Git 미설치")
            stage="원격 소스 수신"
            w=team.fresh(self.root,interactive=login)
            self.catalog=team.describe(w.root,w.base)
            if outbox.managed_repo(self.root).name.startswith("dev-recovered-"):lines.append("기존 폴더 보존 · 복구 저장소 사용 중")
            lines.append("소스 수신 성공 · "+w.base[:12])
            if not self.approval:self.workspace=w
            stage="쓰기 권한 모의 검사"
            lines.append(w.check_connection(interactive=login))
        except Exception as exc:
            self.journal.capture("github-read" if stage!="쓰기 권한 모의 검사" else "github-push",exc)
            lines.append(stage+" 실패 · "+outbox.detail(exc))
        message="\n".join(lines)
        with self.lock:self.github=message
        self.add_exchange(prompt,message);self.set_status("GitHub 점검 완료 · 기능개선 메뉴에서 결과 확인")

    def check_github(self,prompt):
        sha=self.last_sync or self.catalog.get("sha") or ((self.workspace.committed or self.workspace.base) if self.workspace else None)
        if not sha:raise RequestError("먼저 GitHub 연결 확인 또는 기능개선을 실행하세요.")
        self.set_status("GitHub Actions 실제 테스트 상태 조회 중…")
        result=ci_status(sha)
        with self.lock:self.github=result
        self.add_exchange(prompt,result);self.set_status("CI 결과 조회 완료")

    def check_merge(self,prompt=None):
        def inspect():
            try:
                with provisioning_lock(self.root,self.download_progress,name=".publish.lock",label="GitHub 검사"):
                    rows=outbox.pending(self.root)
                    self.saved_changes=rows
                    result=team.preview_merge(self.root,rows,self.set_status)
            except Exception as exc:
                self.journal.capture("github-read",exc)
                result="사전 검사 실패 · "+outbox.detail(exc)
            self.merge_report=time.strftime("%H:%M:%S")+" · "+result
            if prompt:self.add_exchange(prompt,self.merge_report)
            self.set_status("병합 사전 검사 · "+result.splitlines()[-1][:200])
        self.run("로컬 수정안과 GitHub 대조 중",inspect,prompt)

    def repair_change(self,root,rel,a,b,delta,problem):
        from kimho_pc.devtools import propose
        self.set_status("최신 소스에 맞춰 해당 함수 재작성 중 · 로컬 AI")
        if not self.runtime.is_alive() and not (self.model_cached() or self.model_cached("fast")):
            raise team.Conflict("로컬 모델을 먼저 준비한 후 전체 병합을 다시 눌러 주세요.")
        port=self.ensure_runtime(offline=True)
        return propose(root,rel,a,b,"Apply the intended change in the reference diff to the latest function. Keep all upstream changes. Fix validation errors with the smallest edit.",port,self.code_relay,delta,problem,repair=True)

    def integrate(self,rows,failed=0,*,isolate=False):
        phase="대기 파일 및 다른 창 확인"
        def step(message):
            nonlocal phase
            phase=message
            if self.stopping:raise team.Conflict("사용자가 전송을 중지했습니다. 미전송 변경은 로컬에 유지합니다.")
            self.set_status(message)
        self.merge_report=""
        self.set_status("공유 소스 수신 · 전체 프로젝트에 변경 통합 중")
        try:
            with provisioning_lock(self.root,self.download_progress,name=".publish.lock",label="GitHub 병합"):
                pending={r["id"]:r for r in outbox.pending(self.root)}
                if any(r["id"] not in pending or team.fingerprint(pending[r["id"]])!=team.fingerprint(r) for r in rows):
                    raise team.Conflict("다른 창에서 대기 목록 변경 · 다시 확인하세요.")
                rows=[pending[r["id"]] for r in rows]
                existing_group={r.get("sync_group") for r in rows}
                intact=len(existing_group)==1 and None not in existing_group and all(r.get("sync_ticket")==team.fingerprint(r) for r in rows)
                if self.sync_flag.exists() and not intact:
                    group=secrets.token_hex(12)
                    for index,r in enumerate(rows):
                        r.update(sync_group=group,sync_size=len(rows),sync_index=index,sync_ticket=team.fingerprint(r))
                        outbox.persist(outbox.path_for(self.root,r["id"]),r)
                automatic_repair=self.auto_develop and not self.no_repair.exists() and all(r.get("automatic") is True for r in rows)
                repair=self.repair_change if self.repair_flag.exists() or automatic_repair else None
                options={"isolate":True} if isolate else {}
                sha,changed=team.send(self.root,rows,failed,repair=repair,progress=step,**options)
                phase="원격 결과 저장"
                held=[r for r in rows if r.get("state")!="sent"]
                if isolate and held:rows=[r for r in rows if r.get("state")=="sent"]
            self.next_read=0;self.next_poll=0
            try:self.catalog=team.describe(team.managed_repo(self.root),sha)
            except Exception:pass
            self.last_sync=sha
            (self.root/"last-github-sync.txt").write_text(sha)
            self.pending_build.unlink(missing_ok=True)
            if changed and self.boot_flag.exists() and self.sync_flag.exists():
                self.pending_build.write_text(sha)
            self.team_status="GitHub "+sha[:12]+(" · Windows 빌드 대기" if changed else " · 이미 반영됨")
            if changed:
                self.team_status+=f" · Python {rows[0].get('checked',0)}개 검사 · 재작성 {sum(bool(r.get('rebuilt')) for r in rows)}건"
            if isolate and held:self.team_status+=f" · 충돌 보존 {len(held)}건 · 업로드 대기에서 확인"
            dependencies=rows[0].get("dependencies",[])
            if dependencies:self.team_status+=f" · 연관 파일 {len(dependencies)}개 정리"
            self.github=self.team_status+"\n"+", ".join(sorted({r.get("resolved_file",r["file"]) for r in rows}|set(dependencies)))
        except Exception as exc:
            self.journal.capture("github-push",exc)
            reason=phase+" · "+(batch_state.failure(exc) if isinstance(exc,team.Conflict) else outbox.detail(exc))
            retry_key=secrets.token_hex(12)
            blocked=getattr(exc,"revision",None)
            if blocked and self.sync_flag.exists():
                reason+=" · 새 원격 커밋에서 재검사"
            unsent=[r for r in rows if r.get("state")!="sent"]
            for sync_index,row in enumerate(unsent):
                folder=outbox.path_for(self.root,row["id"])
                if row.get("state")!="sent" and self.sync_flag.exists():
                    if isinstance(exc,(RuntimeError,OSError,team.RevisionConflict)):
                        row["sync_index"]=sync_index
                        if blocked:
                            row["blocked_at"]=blocked
                            row["network_failures"]=0
                        else:
                            row.pop("blocked_at",None)
                            row["network_failures"]=row.get("network_failures",0)+1
                        row["sync_ticket"]=team.fingerprint(row);row["sync_group"]=retry_key;row["sync_size"]=len(unsent)
                    else:row.pop("sync_ticket",None)
                    if any(x["id"]==row["id"] and team.fingerprint(x)==team.fingerprint(row) for x in outbox.pending(self.root)):outbox.persist(folder,row)
                outbox.note_failure(self.root,row["id"],reason)
            self.team_status=self.github=("GitHub 반영 확인 · 로컬 후처리 오류 · " if not unsent else "GitHub 전송 보류 · ")+reason
        self.sent=outbox.sent_history(self.root);self.saved_changes=outbox.pending(self.root)
        self.next_poll=time.monotonic()+75
        return self.team_status

    def tick_sources(self):
        if self.reading or self.polling or time.monotonic()<self.next_read or not self.watch_flag.exists():return
        self.reading=True;self.next_read=time.monotonic()+15
        def watch():
            try:
                head=team.tip(team.managed_repo(self.root,create=True))
                previous=self.catalog.get("sha")
                incoming=team.catalog(self.root) if previous!=head else None
                with self.lock:
                    if self.quit.is_set() or not self.watch_flag.exists() or self.catalog.get("sha")!=previous:return
                    if incoming is not None:
                        self.catalog=incoming
                        if self.sync_flag.exists() and any(r.get("blocked_at") for r in self.saved_changes):
                            self.next_poll=0
                    self.read_notice=time.strftime("%H:%M:%S")+(" 새 소스 수신" if incoming else " 변경 없음")
                self.saved_changes=outbox.pending(self.root);self.sent=outbox.sent_history(self.root)
            except Exception as exc:
                if self.watch_flag.exists():self.read_notice="연결 실패 · "+outbox.detail(exc)
            finally:self.reading=False
        threading.Thread(target=watch,daemon=True).start()

    def tick_team(self):
        if self.busy or self.side_tab or self.polling or self.reading or not self.sync_flag.exists() or time.monotonic()<self.next_poll:return
        self.polling=True;self.next_poll=time.monotonic()+75
        def check():
            try:
                head=team.tip(team.managed_repo(self.root,create=True))
                previous=self.catalog.get("sha")
                if head!=previous:
                    incoming=team.catalog(self.root)
                    with self.lock:
                        if self.busy or self.catalog.get("sha")!=previous:return
                        self.catalog=incoming
                self.saved_changes=outbox.pending(self.root);self.sent=outbox.sent_history(self.root)
                self.team_status="공유 소스 "+head[:12]+" · 작업 전 다시 수신"
                with self.lock:
                    if self.busy or self.quit.is_set() or not self.sync_flag.exists():return
                    retry=team.retry_rows(self.root,head)
                    if retry and not self.remaining:
                        self.run("GitHub 전송 재시도 중",lambda:self.set_status(self.integrate(retry,isolate=True)));return
                if not self.boot_flag.exists() or not self.pending_build.exists():return
                sha=self.pending_build.read_text().strip()
                if head!=sha:
                    self.team_status="다른 PC 변경 감지 · 오래된 빌드 실행 보류";return
                asset=handoff.artifact(sha)
                if not asset:
                    self.team_status="Windows 빌드 확인 중 · "+sha[:12];return
                with self.lock:
                    if self.busy or self.pair_info or self.quit.is_set() or self.approval or self.remaining or any(v["state"] in ("queued","running") for v in self.render.snapshot()):return
                    if not self.boot_flag.exists() or not self.sync_flag.exists() or self.pending_build.read_text().strip()!=sha:return
                    def switch():
                        try:
                            from kimho_pc.runtime import provisioning_lock
                            with provisioning_lock(self.root,self.download_progress):
                                if not self.pending_build.exists() or self.pending_build.read_text().strip()!=sha or not self.boot_flag.exists():return
                                if team.tip(team.managed_repo(self.root))!=sha:return
                                handoff.launch(self,sha,asset)
                                if self.pending_build.exists() and self.pending_build.read_text().strip()==sha:self.pending_build.unlink(missing_ok=True)
                                self.quit.set()
                        except Exception:
                            self.next_poll=time.monotonic()+600
                            self.team_status="업데이트 시작 실패 · 기존 버전 유지"
                            self.set_status(self.team_status)
                    self.run("검증된 EXE 다운로드 중",switch)
            except ValueError as exc:
                self.team_status=str(exc)[:140]
                self.next_poll=time.monotonic()+600
            except Exception as exc:self.team_status="GitHub 연결 재시도 대기 · "+outbox.detail(exc)
            finally:self.polling=False
        threading.Thread(target=check,daemon=True).start()

    def publish(self,approval,local=False):
        if not self.approval or not isinstance(approval,str) or not hmac.compare_digest(approval,self.approval):raise RequestError("현재 수정안 승인 정보가 일치하지 않습니다.",409)
        workspace,edit=self.workspace,self.edit
        def work():
            record=outbox.save(self.root,workspace,edit)
            with self.lock:
                self.saved_changes=outbox.pending(self.root);self.advance()
            if not local:
                self.set_status(self.integrate([record]));return
            else:
                label="로컬 커밋 저장 완료" if record["sha"] else "소스 및 Git 패치 저장 완료 · "+record.get("reason","Git 설치 후 업로드 가능")
                self.set_status(label+" · 업로드 대기")
        self.run("검토한 변경을 로컬에 저장 중…",work)

    def next_tab(self):
        if self.stopping or self.quit.is_set():return
        if self.tab_queue and self.busy and not self.side_tab and not self.pair_info and (self.pending or self.active_tab or self.batch_active) and getattr(self.runtime,"active_slots",1)==2 and self.runtime.is_alive():
            key,style,offline=self.tab_queue.pop(0)
            self.side_tab=key
            tab=self.tabs[key];port=self.runtime.port
            def parallel():
                try:
                    chat=tab["chat"]
                    chat.direct_answers=self.shared.direct_answers
                    chat.history_bytes=getattr(self.shared,"history_bytes",8400)
                    chat.request({"messages":[{"role":"user","content":tab["pending"]}]},port,style=style)
                except Exception as exc:
                    tab["error"]=dict(prompt=tab["pending"],message=batch_state.failure(exc))
                    self.journal.capture("chat",exc)
                finally:
                    with self.lock:tab["pending"]=None;self.side_tab=None;self.next_tab()
            threading.Thread(target=parallel,daemon=True).start()
            return
        if self.busy or not self.tab_queue or self.quit.is_set():return
        key,style,offline=self.tab_queue.pop(0)
        tab=self.tabs[key];chat=tab["chat"];prompt=tab["pending"]
        self.active_tab=key
        def answer():
            try:
                port=self.ensure_runtime(offline=True) if offline else self.ensure_runtime()
                with self.lock:self.next_tab()
                chat.history_bytes=getattr(self.shared,"history_bytes",8400)
                chat.direct_answers=self.shared.direct_answers
                self.infer(chat.request,{"messages":[{"role":"user","content":prompt}]},port,style=style)
                self.set_status("대화 탭 답변 완료")
            except Exception as exc:
                with self.lock:
                    tab["error"]=dict(prompt=prompt,message=batch_state.failure(exc))
                    self.status="대화 탭 실패 · "+tab["error"]["message"][:160]
                self.journal.capture("chat",exc)
            finally:
                with self.lock:tab["pending"]=None;self.active_tab=None
        previous=self.error
        self.run("대화 탭 답변 생성 중",answer)
        self.error=previous

    def tab_action(self,action,body):
        key=body.get("tab")
        if not isinstance(key,str) or not re.fullmatch("[a-f0-9]{16}",key):raise RequestError("대화 탭 ID 오류")
        if action=="tab-new":
            if key in self.tabs or len(self.tabs)>=7:raise RequestError("탭은 기본 대화 포함 8개까지 열 수 있습니다.")
            self.tabs[key]=dict(chat=SharedChat(self.model_chat),pending=None,error=None)
            return
        if key not in self.tabs:raise RequestError("닫힌 탭입니다.")
        tab=self.tabs[key]
        if tab["pending"]:raise RequestError("이 탭의 질문이 대기 또는 실행 중입니다.")
        if action=="tab-close":del self.tabs[key];return
        if action=="tab-save":self.conversations.save(tab["chat"].snapshot());return
        prompt=body.get("prompt");style=body.get("style","normal")
        if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=1000 or style not in STYLES:raise RequestError("질문은 1~1000자까지 입력하세요.")
        offline=body.get("offline") is True
        if not offline and not self.runtime.is_alive() and not self.model_cached() and body.get("download") is not True:
            raise RequestError(self.download_message(),409,consent="download")
        tab.update(pending=prompt.strip(),error=None)
        self.tab_queue.append((key,style,offline))
        self.next_tab()

    def action(self,body):
        with self.lock:self.dispatch(body)

    def dispatch(self,body):
        if not isinstance(body,dict):raise RequestError("잘못된 요청")
        action=body.get("action")
        if action in ("tab-new","tab-close","tab-chat","tab-save"):return self.tab_action(action,body)
        if action=="stop-work":
            if hasattr(self.render,"cancel"):self.render.cancel()
            if not (self.busy or self.side_tab or self.warming):return
            self.stopping=True;self.pause_requested=True
            for key,_,_ in self.tab_queue:
                tab=self.tabs[key];tab["error"]=dict(prompt=tab["pending"],message="대기 중지 · 다시 전송할 수 있습니다.");tab["pending"]=None
            self.tab_queue.clear()
            self.status="중지 요청 · 진행 중인 저장 및 Git 작업은 안전하게 마칩니다."
            if not self.pair_info and self.runtime.is_alive():
                self.next_health=time.monotonic()+60
                self.runtime.stop()
            if not self.busy:self.stopping=False;self.pause_requested=False
            return
        if self.side_tab and action in ("profile","cpu","quit","recover-engine","pair"):raise RequestError("다른 탭이 답변 중입니다.",409)
        if action=="keep-hot":
            if type(body.get("enabled")) is not bool:raise RequestError("설정 오류")
            if body["enabled"]:self.cold_flag.unlink(missing_ok=True)
            else:self.cold_flag.touch()
            self.next_health=0
            return
        if action=="video":
            seconds=body.get("seconds")
            if type(seconds) is not int or seconds not in (2,4,8):raise RequestError("영상 길이는 2/4/8초 중 선택하세요.")
            captions=body.get("captions")
            if captions:
                from video_engine.duel_movie import validate_captions
                self.render.submit(seconds,validate_captions(captions,seconds))
            else:self.render.submit(seconds)
            if not self.busy:self.status="영상 작업 시작 · 영상 탭에서 진행 상태 확인"
            return
        if action=="chat":
            self.chat(body.get("prompt"),body.get("mode","auto"),body.get("consent"),body.get("download"),body.get("style","normal"),body.get("offline") is True)
            return
        if action=="browser-error":
            now=time.monotonic()
            if self.browser_error_at is None or now-self.browser_error_at>60:
                self.journal.capture("web",RuntimeError("browser-ui"))
                self.browser_error_at=now
            return
        if action=="automatic-repair":
            if self.busy or type(body.get("enabled")) is not bool:raise RequestError("설정 변경 불가",409)
            if body["enabled"]:self.no_repair.unlink(missing_ok=True)
            else:self.no_repair.touch()
            return
        if action=="repair":
            enabled=body.get("enabled")
            if self.busy or type(enabled)!=bool or (enabled and body.get("confirmed") is not True):raise RequestError("재작성 설정 확인 필요")
            if enabled:self.repair_flag.touch()
            else:self.repair_flag.unlink(missing_ok=True)
            return
        if action=="share-errors":
            if type(body.get("enabled"))!=bool:raise RequestError("설정 오류")
            self.journal.enable(body["enabled"]);return
        if action=="send-errors":
            if body.get("confirmed") is not True:raise RequestError("로그 전송 선택 필요")
            self.journal.tick(manual=True);return
        if action in ("auto-sync","auto-launch"):
            enabled=body.get("enabled")
            if self.busy or type(enabled)!=bool or (enabled and body.get("confirmed") is not True):raise RequestError("설정 확인 필요",409)
            if action=="auto-launch" and not self.sync_flag.exists():raise RequestError("자동 전송을 먼저 켜세요.")
            flag=self.sync_flag if action=="auto-sync" else self.boot_flag
            if enabled:
                flag.touch()
                if action=="auto-sync":self.watch_flag.touch();self.next_read=0
            else:
                flag.unlink(missing_ok=True);self.boot_flag.unlink(missing_ok=True);self.pending_build.unlink(missing_ok=True)
            self.next_poll=0
            if action=="auto-sync" and not enabled:
                self.batch_tickets.clear()
                if self.remaining or self.failed_goals:self.save_batch()
                for row in outbox.pending(self.root):
                    if row.pop("sync_ticket",None):outbox.persist(outbox.path_for(self.root,row["id"]),row)
            self.team_status="공유 소스 확인 대기" if self.sync_flag.exists() else "자동 전송 꺼짐"
            return
        if action=="watch-source":
            if type(body.get("enabled")) is not bool:raise RequestError("설정 오류")
            if body["enabled"]:self.watch_flag.touch()
            else:self.watch_flag.unlink(missing_ok=True)
            self.next_read=0;self.read_notice=""
            return
        if action=="refresh-source":
            def refresh_source():
                self.catalog=team.catalog(self.root)
                self.read_notice=time.strftime("%H:%M:%S")+" 확인"
                self.saved_changes=outbox.pending(self.root);self.sent=outbox.sent_history(self.root)
                self.set_status("공유 소스 확인 완료 · "+self.catalog["sha"][:12])
            self.run("GitHub 최신 소스와 기록 확인 중",refresh_source);return
        if action=="merge-check":return self.check_merge()
        if action=="publish-all":return self.publish_all(body)
        if action=="merge-local":
            rows=[r for r in outbox.pending(self.root) if r["id"]==body.get("id") and r["diff"]==body.get("diff")]
            if len(rows)!=1 or not rows[0]["diff"] or body.get("confirmed") is not True:raise RequestError("전송할 패치를 다시 확인하세요.")
            self.run("병합 중",lambda:self.set_status(self.integrate(rows)));return
        if action=="auto-develop":
            if self.busy or type(body.get("enabled")) is not bool:raise RequestError("설정 변경 불가",409)
            path=self.root/"review-before-save.enabled"
            if body["enabled"]:path.unlink(missing_ok=True)
            else:path.touch(exist_ok=True)
            self.auto_develop=body["enabled"]
            self.status="자동 개발 · 검사 후 로컬 저장" if self.auto_develop else "검토 후 저장 모드"
            return
        if action=="direct-answers":
            if self.busy or type(body.get("enabled")) is not bool:raise RequestError("설정 변경 불가",409)
            path=self.root/"direct-answers.enabled"
            if body["enabled"]:path.touch(exist_ok=True)
            else:path.unlink(missing_ok=True)
            self.shared.direct_answers=body["enabled"]
            self.status="다음 답변부터 핵심 답변 규칙 적용" if body["enabled"] else "기본 응답 규칙 복원"
            return
        if action=="pause-batch":
            if not self.batch_active:raise RequestError("진행 중인 개선 작업이 없습니다.",409)
            self.pause_requested=True;return
        if action=="clear-batch":
            if self.busy or body.get("confirmed") is not True:raise RequestError("목록 삭제 확인 필요",409)
            (self.batch_root/"last-run.json").unlink(missing_ok=True)
            batch_state.write(self.batch_root,[],[],False)
            self.batch_counts["completed"]=0
            self.run_rows=[];self.failed_goals=[];self.remaining=[];self.batch_tickets.clear();self.batch_warning=""
            self.status="미완료 목록만 비웠습니다. 검토 중인 수정안과 로컬 저장본은 유지됩니다."
            return
        if action=="local-check":
            def check():
                result=outbox.local_check(self.root)
                with self.lock:
                    self.saved_changes=outbox.pending(self.root)
                    self.github="\n".join(result+["원격 권한은 연결 확인에서 검사하세요."])
                self.set_status("로컬 저장 점검 완료")
            self.run("로컬 저장 점검 중…",check);return
        if action=="login":
            if body.get("confirmed") is not True:raise RequestError("로그인 승인 필요")
            self.run("GitHub 로그인 준비 중…",lambda:self.connect_github("GitHub 로그인",True));return
        if action=="sync":
            if body.get("confirmed") is not True:raise RequestError("업로드 승인 필요")
            row=next((r for r in self.saved_changes if r["id"]==body.get("id")),None)
            if not row or row["diff"]!=body.get("diff"):raise RequestError("검토한 패치 불일치")
            self.run("GitHub 전송 준비…",lambda:self.set_status(self.integrate([row])));return
        if action=="publish":
            if body.get("confirmed") is not True:raise RequestError("변경 내용 승인 필요")
            self.publish(body.get("approval"),body.get("local") is True);return
        if action=="cpu":
            percent,context=body.get("percent"),body.get("context")
            if type(percent)!=int or percent not in (25,50,75,100) or type(context)!=int or context not in (4096,8192,16384,32768):
                raise RequestError("CPU 또는 문맥 범위를 확인하세요.")
            if self.pair_info:raise RequestError("S24 연결을 종료한 뒤 변경하세요.")
            def tune():
                with self.engine_guard:
                    batch_state.atomic_json(self.root/"cpu.json",dict(percent=percent,context=context))
                    self.runtime.stop()
                    self.runtime.cpu_percent=percent;self.runtime.quality_context=context
                    self.next_health=0
                self.set_status("설정 저장 완료 · 다음 엔진 시작부터 적용")
            self.run("CPU 설정 저장 중",tune);return
        if action=="profile":
            new=body.get("profile")
            if new not in MODELS or body.get("confirmed") is not True:raise RequestError("모델 선택 승인 필요")
            def switch():
                check_capacity(self.root/"models",new)
                with self.engine_guard:self.bridge.stop();self.runtime.stop()
                with self.lock:
                    self.pair_info=None;self.profile=new;self.runtime.profile=new
                    (self.root/"model-profile.txt").write_text(new,encoding="ascii")
                self.set_status("모델 선택 완료 · 다음 질문에서 준비합니다")
            self.run("AI 모델 전환 중…",switch);return
        if action=="start":
            if not self.runtime.is_alive() and not self.model_cached() and body.get("download") is not True:raise RequestError(self.download_message(),409,consent="download")
            self.run("로컬 AI 시작 중…",lambda:(self.ensure_runtime(),self.set_status("AI 준비 완료")))
            return
        if action=="diagnose":
            def work():
                result=inspect_installation(self.root)
                with self.lock:self.diagnostic=result
                self.set_status("로컬 환경 점검 완료")
            self.run("로컬 설치 상태 검사 중…",work);return
        if action=="update":
            def work():
                result=latest_release(VERSION)
                with self.lock:self.release=asdict(result) if result else {"current":True}
                self.set_status("업데이트 확인 완료")
            self.run("GitHub 검증된 릴리스 조회 중…",work);return
        if action=="pair":
            if body.get("confirmed") is not True:raise RequestError("S24 연결 승인 필요")
            host,peer,key=body.get("host"),body.get("peer"),body.get("key")
            if not all(isinstance(x,str) and 1<=len(x)<=1000 for x in (host,peer,key)):raise RequestError("PC IP, S24 IP, 기기 공개키를 모두 입력하세요.")
            if not self.runtime.is_alive():raise RequestError("먼저 로컬 AI를 시작하세요.")
            def work():
                url,pin=self.bridge.start(self.root/"pairing",host,key,self.render,self.runtime.port,self.shared,allowed_peer=peer)
                with self.lock:self.pair_info={"url":url,"pin":pin,"peer":peer}
                self.set_status("S24 연결 대기 · 등록된 IP만 허용")
            self.run("S24 보안 연결 준비 중…",work);return
        if action=="unpair":
            def work():
                self.bridge.stop()
                with self.lock:self.pair_info=None
                self.set_status("S24 연결 종료")
            self.run("S24 연결 종료 중…",work);return
        if action=="new":
            def work():
                self.shared.clear()
                with self.lock:self.error=None;self.sources=[];self.status="새 대화 시작"
            self.run("새 대화 준비 중…",work);return
        if action=="load":
            ident=self.ident(body)
            def work():
                self.shared.replace(self.conversations.load(ident))
                with self.lock:self.error=None;self.sources=[];self.status="저장 대화 열기 완료"
            self.run("저장 대화 열기 중…",work);return
        with self.lock:
            if self.busy or self.quit.is_set():raise RequestError("작업이 실행 중입니다.",409)
            if action=="save":
                self.conversations.save(self.shared.snapshot());self.status="이 PC에 대화 저장 완료"
            elif action=="delete":
                self.conversations.delete(self.ident(body));self.status="저장 대화 삭제 완료"
            elif action=="discard":
                if self.approval is None:raise RequestError("폐기할 수정안이 없습니다.")
                if self.workspace and self.workspace.committed:raise RequestError("이미 커밋된 소스는 푸시 재시도할 수 있습니다. 작업 폴더는 보관됩니다.")
                self.advance();self.status="수정안 폐기 · 원본 변경 없음"
            elif action=="quit":
                if body.get("confirmed") is not True:raise RequestError("종료 승인 필요")
                if any(x["state"] in ("queued","running") for x in self.render.snapshot()):raise RequestError("영상 생성이 진행 중입니다.",409)
                self.quit.set()
            else:raise RequestError("지원하지 않는 작업")
    @staticmethod
    def ident(body):
        value=body.get("id")
        if type(value) is not int or value<1:raise RequestError("항목 ID 오류")
        return value
    def close(self):
        self.quit.set()
        with self.engine_guard:self.bridge.stop();self.runtime.stop()
        if self.instance:self.instance.unlink(missing_ok=True)
        self.render.close()

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,app):
        super().__init__(("127.0.0.1",0),Handler)
        self.app=app;self.token=secrets.token_urlsafe(32)
        self.origin=f"http://127.0.0.1:{self.server_port}"
    @property
    def url(self):return self.origin+"/#"+self.token

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def setup(self):
        super().setup();self.connection.settimeout(15)
    def response(self,code,data,mime="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' blob: data:; media-src blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass
    def json(self,code,data):
        self.response(code,json.dumps(data,ensure_ascii=False).encode("utf-8"))
    def valid_host(self):
        return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
    def authorized(self):
        if not self.valid_host():return False
        auth=self.headers.get("Authorization","")
        if not auth.isascii() or not hmac.compare_digest(auth,"Bearer "+self.server.token):return False
        origin=self.headers.get("Origin")
        return not origin or origin==self.server.origin
    def do_GET(self):
        if not self.valid_host():self.json(403,{"error":"허용되지 않은 호스트"});return
        path=urlsplit(self.path).path
        files={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8")}
        if path in files:
            name,mime=files[path];self.response(200,(WEB_ROOT/name).read_bytes(),mime);return
        if path=="/favicon.ico":
            self.response(200,Path(__file__).with_name("kimho.ico").read_bytes(),"image/x-icon");return
        if not self.authorized():self.json(403,{"error":"로컬 브라우저 세션 인증 필요"});return
        try:
            if path=="/api/state":self.json(200,self.server.app.state())
            elif path=="/api/backup-all":
                self.response(200,outbox.backup_all(self.server.app.root),"application/zip")
            elif re.fullmatch(r"/api/backup/[0-9]{8}-[0-9a-f]{8}",path):
                self.response(200,outbox.backup(self.server.app.root,path.rsplit("/",1)[-1]),"application/zip")
            elif re.fullmatch(r"/api/video/[a-f0-9-]{1,64}",path):
                self.response(200,self.server.app.render.video(path.rsplit("/",1)[-1]),"video/mp4")
            else:self.json(404,{"error":"경로 없음"})
        except Exception as exc:self.json(400,{"error":str(exc)[:500]})
    def do_POST(self):
        if not self.authorized() or self.headers.get("Origin")!=self.server.origin:
            self.json(403,{"error":"허용되지 않은 요청"});return
        if self.path!="/api/action":self.json(404,{"error":"경로 없음"});return
        try:
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":raise RequestError("JSON 요청 필요")
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=MAX_REQUEST:raise RequestError("요청 크기 오류")
            body=json.loads(self.rfile.read(length))
            self.server.app.action(body);self.json(200,{"ok":True})
        except RequestError as exc:self.json(exc.code,{"error":str(exc),**exc.extra})
        except Exception as exc:self.json(400,{"error":str(exc)[:500] or "요청 실패"})

def serve(root,*,test_url_file=None,open_browser=True):
    # Delayed import to share existing verified FFmpeg and avoid duplicating the S24/video backend.
    from kimho_pc.desktop import setup_ffmpeg
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    try:setup_ffmpeg(root)
    except Exception:pass
    app=BrowserApp(root,session=not test_url_file);server=LocalServer(app)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        if test_url_file:
            received=handoff.receive(app)
            if received:
                marker,revision=received
                marker.write_text(revision)
            Path(test_url_file).write_text(server.url,encoding="utf-8")
            while not app.quit.wait(.25):pass
        else:
            # A small native launcher is retained ONLY for reopening the browser or
            # explicitly stopping the local service, not for chat input.
            import tkinter as tk
            from tkinter import ttk,messagebox
            received=handoff.receive(app)
            window=tk.Tk();window.title("Kimho AI · 브라우저 연결");window.geometry("440x250");window.resizable(False,False)
            ttk.Label(window,text="Kimho AI PC",font=("맑은 고딕",18,"bold")).pack(pady=(18,4))
            ttk.Label(window,text="브라우저에서 로컬 AI를 사용하세요.\n이 창을 닫으면 연결도 종료됩니다.",justify="center").pack(pady=8)
            ttk.Button(window,text="브라우저 열기",command=lambda:webbrowser.open(server.url)).pack(pady=5)
            def copy_url():
                window.clipboard_clear();window.clipboard_append(server.url);messagebox.showinfo("주소 복사","개인 연결 주소를 복사했습니다. 브라우저 주소창에 붙여넣으세요.")
            ttk.Button(window,text="브라우저 주소 복사",command=copy_url).pack(pady=2)
            def close():
                try:app.action({"action":"quit","confirmed":True})
                except RequestError as exc:messagebox.showinfo("작업 중",str(exc));return
                window.destroy()
            ttk.Button(window,text="Kimho AI 종료",command=close).pack()
            window.protocol("WM_DELETE_WINDOW",close)
            def poll():
                if app.quit.is_set():window.destroy()
                else:
                    app.tick_local();app.journal.tick();app.tick_team();app.tick_sources();app.tick_engine()
                    window.after(1000,poll)
            window.after(250,poll)
            def open_session():
                opened=webbrowser.open(server.url)
                if received and opened:
                    marker,revision=received
                    marker.write_text(revision)
                    app.next_poll=time.monotonic()+90
            if open_browser:window.after(100,open_session)
            window.mainloop()
    finally:
        server.shutdown();server.server_close();app.close()
