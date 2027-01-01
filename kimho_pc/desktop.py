"""Kimho AI Windows companion. Start offline inference and pair one S24."""
from __future__ import annotations
import os, sys, queue, threading, time, socket, shutil, tempfile, subprocess, webbrowser
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kimho_pc.runtime import LocalRuntime, missing_vc_runtime, VC_REDIST_URL, sha, bundled_crt, MODEL_SIZE, ENGINE_SIZE
from kimho_pc.updates import latest_release, download_release
from kimho_pc.conversations import ConversationStore
from kimho_pc.developer_ui import DeveloperPanel
from kimho_pc.research import classify,plan_for,research,source_text
from kimho_pc.knowledge import KnowledgeStore, lookup_wikipedia, references
from kimho_pc.diagnostics import inspect_installation
from kimho_pc.shared import SharedChat, PairingBridge, private_ipv4
from kimho_android.bridge.server import RenderQueue
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

VERSION="0.3.0"
ROOT=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"KimhoAI"
BG="#f7fafc";INK="#203543";ACCENT="#286b77";SIDEBG="#eaf2f5";PAPER="#ffffff"
def setup_ffmpeg(root):
    import imageio_ffmpeg
    source=Path(imageio_ffmpeg.get_ffmpeg_exe())
    target=root/"tools"/"ffmpeg.exe";target.parent.mkdir(parents=True,exist_ok=True)
    digest=sha(source)
    if target.is_symlink() or not target.is_file() or sha(target)!=digest:
        fd,tmp=tempfile.mkstemp(prefix=".ffmpeg-",dir=target.parent)
        os.close(fd)
        try:
            shutil.copyfile(source,tmp)
            if sha(tmp)!=digest:raise RuntimeError("FFmpeg 복사 SHA-256 불일치")
            os.replace(tmp,target)
        finally:Path(tmp).unlink(missing_ok=True)
    os.environ["PATH"]=str(target.parent)+os.pathsep+os.environ.get("PATH","")
    os.environ["KIMHO_FFMPEG_EXE"]=str(target.resolve())
    return target

def local_ips():
    candidates=[]
    try:candidates.extend(x[4][0] for x in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET))
    except OSError:pass
    # UDP connect selects the usual LAN route without sending application data.
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(("192.168.0.1",9));candidates.insert(0,s.getsockname()[0])
    except OSError:pass
    result=[]
    for value in candidates:
        try:
            if not private_ipv4(value).is_loopback and value not in result:result.append(value)
        except ValueError:pass
    return result

class Desktop:
    def __init__(self,ui):
        self.ui=ui;ROOT.mkdir(parents=True,exist_ok=True);self.runtime=LocalRuntime(ROOT/"models")
        self.shared=SharedChat();self.bridge=PairingBridge();self.events=queue.Queue();self.render=RenderQueue(ROOT/"renders")
        self.knowledge=KnowledgeStore(ROOT/"knowledge.sqlite3");self.wiki_results=[];self.wiki_busy=False;self.inspecting=False;self.updating=False;self.recovery_used=False;self.auto_recover=tk.BooleanVar(value=True);self.last_diagnostics="";self.use_notes=tk.BooleanVar(value=True)
        self.starting=False;self.sending=False;self.pending_chat=None;self.failed_chat=None;self.ready_action=None;self.ready_error=None;self.dev_inference=False;self.pairing=False;self.conversations=ConversationStore(ROOT/"conversations.sqlite3");self.last_history=None;self.last_jobs=None
        self.status=tk.StringVar(value="질문을 입력하세요 · 첫 전송 시 AI 자동 준비")
        self.link=tk.StringVar(value="연결 전");self.url=tk.StringVar();self.pin=tk.StringVar();self.pair_key=tk.StringVar();self.peer=tk.StringVar();self.firewall_status=tk.StringVar(value="방화벽: 외부 연결 닫힘")
        ips=local_ips();self.host=tk.StringVar(value=ips[0] if ips else "")
        ui.title("Kimho AI PC "+VERSION)
        width=max(640,min(1100,ui.winfo_screenwidth()-60));height=max(460,min(760,ui.winfo_screenheight()-100))
        ui.geometry(f"{width}x{height}");ui.minsize(min(720,width),min(480,height));ui.configure(bg=BG)
        try:ui.iconbitmap(str(Path(__file__).with_name("kimho.ico")))
        except tk.TclError:pass
        style=ttk.Style(ui);style.theme_use("clam")
        style.configure(".",font=("맑은 고딕",10),background=BG,foreground=INK)
        style.configure("TButton",padding=(10,7),background="#edf3f6",borderwidth=0)
        style.map("TButton",background=[("active","#d8e9ef")])
        style.configure("Primary.TButton",background=ACCENT,foreground="white",padding=(12,8));style.map("Primary.TButton",background=[("active","#1c5862"),("disabled","#a7c2c8")])
        style.configure("Side.TFrame",background=SIDEBG)
        style.configure("Side.TLabel",background=SIDEBG,foreground=INK)
        style.configure("Side.TButton",background=SIDEBG,foreground=INK,anchor="w",padding=(14,11))
        style.configure("Selected.Side.TButton",background="#cce5eb",foreground="#174d58",anchor="w",padding=(14,11),font=("맑은 고딕",10,"bold"))
        style.map("Side.TButton",background=[("active","#d8e8ee")])
        style.configure("PageTitle.TLabel",font=("맑은 고딕",16,"bold"),foreground=INK)
        shell=ttk.Frame(ui);shell.pack(fill="both",expand=True)
        sidebar=ttk.Frame(shell,width=160,padding=(13,18),style="Side.TFrame");sidebar.pack(side="left",fill="y");sidebar.pack_propagate(False)
        ttk.Label(sidebar,text="KIMHO AI",font=("맑은 고딕",19,"bold"),style="Side.TLabel").pack(anchor="w",padx=8)
        ttk.Label(sidebar,text="나만의 PC AI",style="Side.TLabel").pack(anchor="w",padx=8,pady=(2,20))
        ttk.Button(sidebar,text="＋ 새 대화",style="Primary.TButton",command=self.new_chat).pack(fill="x",pady=(0,12))
        main=ttk.Frame(shell,padding=(18,11));main.pack(side="left",fill="both",expand=True)
        head=ttk.Frame(main);head.pack(fill="x",pady=(2,10))
        self.page_title=tk.StringVar(value="AI 대화")
        ttk.Label(head,textvariable=self.page_title,style="PageTitle.TLabel").pack(side="left",anchor="w")
        ttk.Button(head,text="C++ 설치",command=self.install_runtime).pack(side="right")
        self.start_button=ttk.Button(head,text="PC AI 시작",style="Primary.TButton",command=self.start_ai);self.start_button.pack(side="right",padx=7)
        ttk.Label(main,textvariable=self.status,wraplength=840,foreground="#52727d").pack(fill="x",pady=(0,3))
        self.bar=ttk.Progressbar(main,maximum=100);self.bar.pack(fill="x",pady=(0,10))
        pages=ttk.Frame(main);pages.pack(fill="both",expand=True)
        chat=ttk.Frame(pages,padding=(6,5));knowledge=ttk.Frame(pages,padding=(6,5));improve=ttk.Frame(pages,padding=(6,5))
        develop=ttk.Frame(pages,padding=(6,5));pair=ttk.Frame(pages,padding=(6,5));video=ttk.Frame(pages,padding=(6,5))
        self.chat_tab=chat;self.knowledge_tab=knowledge;self.develop_tab=develop;self.nav={}
        self.page_names={chat:"AI 대화",knowledge:"지식 · 정보조회",improve:"자체 복구",develop:"소스 개발",pair:"S24 연결",video:"영상 제작"}
        for page,name in self.page_names.items():
            page.place(relwidth=1,relheight=1)
            button=ttk.Button(sidebar,text=name,style="Side.TButton",command=lambda p=page:self.open_page(p))
            button.pack(fill="x",pady=2);self.nav[page]=button
        ttk.Label(sidebar,text="저장한 대화",style="Side.TLabel",font=("맑은 고딕",10,"bold")).pack(anchor="w",padx=8,pady=(18,6))
        self.saved_list=tk.Listbox(sidebar,height=7,background="#f4f9fa",foreground=INK,relief="flat",highlightthickness=0,selectbackground="#cce5eb",selectforeground=INK,font=("맑은 고딕",9),exportselection=False)
        self.saved_list.pack(fill="both",expand=True,padx=5)
        self.saved_list.bind("<Double-Button-1>",lambda _:self.open_saved())
        row=ttk.Frame(sidebar,style="Side.TFrame");row.pack(fill="x",pady=(4,0))
        ttk.Button(row,text="열기",command=self.open_saved).pack(side="left",expand=True,fill="x")
        ttk.Button(row,text="삭제",command=self.delete_saved).pack(side="right",expand=True,fill="x",padx=(3,0))
        ttk.Label(sidebar,text="v"+VERSION+" · 로컬 AI",style="Side.TLabel",foreground="#52727d").pack(anchor="w",padx=7,pady=(10,0))
        self.refresh_saved()
        self.open_page(chat)
        # Chat-first layout. Separate colors and spacing for user and assistant.
        chat.columnconfigure(0,weight=1);chat.rowconfigure(1,weight=1)
        top=ttk.Frame(chat);top.grid(row=0,column=0,sticky="ew",pady=(0,7))
        ttk.Label(top,text="AI 대화",foreground="#52727d").pack(side="left")
        ttk.Button(top,text="대화 저장",command=self.save_chat).pack(side="right")
        ttk.Button(top,text="TXT 저장",command=self.export_chat).pack(side="right",padx=5)
        ttk.Button(top,text="＋ 웹검색",command=lambda:self.command_prefix("웹검색: ")).pack(side="right",padx=3)
        ttk.Button(top,text="＋ 기능개선",command=lambda:self.command_prefix("기능개선: ")).pack(side="right",padx=3)
        transcript_frame=ttk.Frame(chat);transcript_frame.grid(row=1,column=0,sticky="nsew")
        self.transcript=tk.Text(transcript_frame,height=1,width=1,wrap="word",state="disabled",background=PAPER,foreground=INK,relief="flat",padx=24,pady=16,font=("맑은 고딕",11),spacing1=2,spacing3=5)
        self.transcript.pack(side="left",fill="both",expand=True)
        scroll=ttk.Scrollbar(transcript_frame,command=self.transcript.yview);scroll.pack(side="right",fill="y");self.transcript.configure(yscrollcommand=scroll.set)
        self.transcript.tag_config("user_name",foreground="#235d71",font=("맑은 고딕",10,"bold"),spacing1=10)
        self.transcript.tag_config("ai_name",foreground="#197d70",font=("맑은 고딕",10,"bold"),spacing1=10)
        self.transcript.tag_config("user_body",background="#eaf4f8",lmargin1=12,lmargin2=12,rmargin=12,spacing1=6,spacing3=8)
        self.transcript.tag_config("ai_body",lmargin1=12,lmargin2=12,rmargin=12,spacing1=4,spacing3=8)
        self.transcript.tag_config("welcome",justify="center",font=("맑은 고딕",16,"bold"),foreground="#355e70",spacing1=35)
        self.draft=tk.Text(chat,height=3,width=1,wrap="word",state="normal",background=PAPER,foreground=INK,relief="solid",borderwidth=1,highlightthickness=1,highlightbackground="#d2e1e7",highlightcolor=ACCENT,font=("맑은 고딕",11),padx=12,pady=9);self.draft.grid(row=2,column=0,sticky="ew",pady=(10,5))
        buttons=ttk.Frame(chat);buttons.grid(row=3,column=0,sticky="ew")
        self.send_button=ttk.Button(buttons,text="보내기",style="Primary.TButton",command=self.send);self.send_button.pack(side="right")
        ttk.Checkbutton(buttons,text="저장 지식 참고",variable=self.use_notes).pack(side="left")
        ttk.Button(buttons,text="답변 정정",command=self.correct_answer).pack(side="left",padx=5)
        ttk.Label(buttons,text="Enter 전송",foreground="#52727d").pack(side="right",padx=4)
        self.draft.bind("<Return>",self.enter_send)
        self.draft.bind("<Shift-Return>",lambda _:None)
        self.draft.bind("<Control-Return>",self.enter_send)
        self.ui.after(100,self.draft.focus_set)
        self.build_knowledge(knowledge);self.build_improve(improve)
        self.dev_panel=DeveloperPanel(self,develop,ROOT)
        ttk.Label(pair,text="갤럭시 S24와 같은 Wi-Fi에서 연결",font=("맑은 고딕",15,"bold")).pack(anchor="w",pady=(0,8))
        ttk.Label(pair,text="1. 휴대폰 Kimho AI Local → 설정 → 기기 공개키 복사.\n2. 신뢰하는 방법으로 공개키를 PC에 옮겨 붙여넣으세요.\n3. 연결 시작 후 주소와 인증서 지문을 휴대폰 설정에 입력하고 PC AI를 선택하세요.",wraplength=750,justify="left").pack(anchor="w",pady=8)
        ttk.Label(pair,text="PC LAN IPv4").pack(anchor="w")
        ttk.Combobox(pair,textvariable=self.host,values=ips).pack(fill="x",pady=(2,12))
        ttk.Label(pair,text="허용할 S24 Wi-Fi IPv4 (정확한 주소 1개)").pack(anchor="w")
        ttk.Entry(pair,textvariable=self.peer).pack(fill="x",pady=(2,8))
        ttk.Label(pair,text="S24 기기 공개키").pack(anchor="w")
        ttk.Entry(pair,textvariable=self.pair_key).pack(fill="x",pady=(2,8))
        row=ttk.Frame(pair);row.pack(fill="x")
        self.pair_button=ttk.Button(row,text="연결 시작",style="Primary.TButton",command=self.start_pair);self.pair_button.pack(side="left")
        ttk.Button(row,text="연결 종료",command=self.stop_pair).pack(side="left",padx=6)
        ttk.Label(pair,textvariable=self.link,wraplength=760).pack(anchor="w",pady=(8,2))
        ttk.Label(pair,textvariable=self.firewall_status,wraplength=760).pack(anchor="w",pady=(0,6))
        for title,var in [("PC HTTPS 주소",self.url),("인증서 SHA-256 지문",self.pin)]:
            ttk.Label(pair,text=title).pack(anchor="w");r=ttk.Frame(pair);r.pack(fill="x",pady=(2,8))
            ttk.Entry(r,textvariable=var,state="readonly").pack(side="left",fill="x",expand=True)
            ttk.Button(r,text="복사",command=lambda v=var:self.copy(v.get())).pack(side="right",padx=(6,0))
        ttk.Label(pair,text="PC 모드는 허용 IP·TLS·등록된 공개키 서명을 모두 검증합니다. Windows 방화벽의 TCP 8443 허용 대상도 해당 S24 IP로 제한하세요. IP가 변경되면 연결을 종료한 뒤 다시 등록하세요.",wraplength=730).pack(anchor="w",pady=6)
        ttk.Label(video,text="kimhorepo 격투 영상 엔진",font=("맑은 고딕",15,"bold")).pack(anchor="w")
        ttk.Label(video,text="PC와 휴대폰에서 요청한 미리보기 영상 작업을 관리합니다.").pack(anchor="w",pady=8)
        r=ttk.Frame(video);r.pack(fill="x")
        for sec in (2,4,8):ttk.Button(r,text=f"{sec}초 생성",command=lambda n=sec:self.new_video(n)).pack(side="left",padx=(0,6))
        self.tree=ttk.Treeview(video,columns=("id","seconds","state"),show="headings",height=8,selectmode="browse")
        for key,title,width in [("id","작업 ID",300),("seconds","초",60),("state","상태",150)]:self.tree.heading(key,text=title);self.tree.column(key,width=width)
        self.tree.pack(fill="both",expand=True,pady=12)
        row=ttk.Frame(video);row.pack(fill="x")
        ttk.Button(row,text="영상 재생",command=self.open_video).pack(side="left")
        ttk.Button(row,text="MP4 다른 이름으로 저장",command=self.save_video).pack(side="left",padx=8)
        try:setup_ffmpeg(ROOT)
        except Exception as e:messagebox.showwarning("영상 엔진",f"FFmpeg 준비 실패. 영상 기능이 제한됩니다.\n{e}")
        self.ui.protocol("WM_DELETE_WINDOW",self.close);self.poll()
    def open_page(self,page):
        page.tkraise()
        self.page_title.set(self.page_names[page])
        for p,button in self.nav.items():button.configure(style="Selected.Side.TButton" if p is page else "Side.TButton")
        if page is self.chat_tab and hasattr(self,"draft"):self.draft.focus_set()
    def enter_send(self,event):
        if event.state & 1:return None
        self.send();return "break"
    def refresh_saved(self):
        self.saved_rows=self.conversations.list()
        self.saved_list.delete(0,"end")
        for _,title,_ in self.saved_rows:self.saved_list.insert("end",title)
    def new_chat(self):
        if self.sending or self.dev_inference:return
        if self.shared.snapshot() and not messagebox.askyesno("새 대화","현재 공유 대화를 비웁니다. 필요하면 먼저 대화 저장을 선택하세요."):return
        self.pending_chat=None;self.failed_chat=None
        self.run(self.shared.clear,lambda _,err:self.status.set(err or "새 대화 시작"))
        self.open_page(self.chat_tab)
    def save_chat(self):
        if self.sending:messagebox.showinfo("대기","응답 생성이 끝난 뒤 저장하세요.");return
        if not messagebox.askokcancel("대화 저장","현재 최근 공유 대화를 이 PC에 별도 암호화 없이 저장합니다. GitHub에 업로드하지 않습니다."):return
        try:
            self.conversations.save(self.shared.snapshot());self.refresh_saved();self.status.set("대화 저장 완료")
        except Exception as exc:messagebox.showerror("대화 저장 실패",str(exc))
    def selected_chat(self):
        indices=self.saved_list.curselection()
        return self.saved_rows[indices[0]][0] if indices else None
    def open_saved(self):
        ident=self.selected_chat()
        if ident is None or self.sending or self.dev_inference:return
        if not messagebox.askyesno("대화 열기","현재 공유 대화를 선택한 저장 기록으로 바꿉니다. 연결된 S24에서도 공유될 수 있습니다."):return
        def work():self.shared.replace(self.conversations.load(ident))
        self.run(work,lambda _,err:self.status.set(err or "저장 대화 열기 완료"))
        self.open_page(self.chat_tab)
    def delete_saved(self):
        ident=self.selected_chat()
        if ident is not None and messagebox.askyesno("기록 삭제","선택한 로컬 저장 대화를 삭제할까요?"):
            try:self.conversations.delete(ident);self.refresh_saved()
            except Exception as exc:messagebox.showerror("삭제 실패",str(exc))
    def copy(self,value):
        if value:self.ui.clipboard_clear();self.ui.clipboard_append(value);self.ui.update()
    def run(self,fn,callback):
        def work():
            try:self.events.put((callback,fn(),None))
            except Exception as e:self.events.put((callback,None,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def install_runtime(self):
        if messagebox.askokcancel("공식 설치 파일","Microsoft Visual C++ x64 공식 설치 파일을 브라우저에서 다운로드합니다. 설치 또는 복구 후 Kimho AI를 다시 실행하세요."):
            if not webbrowser.open(VC_REDIST_URL):messagebox.showinfo("공식 다운로드",VC_REDIST_URL)
    def export_chat(self):
        history=self.shared.snapshot()
        if not history:messagebox.showinfo("내보내기","저장할 대화가 없습니다.");return
        if not messagebox.askokcancel("대화 내보내기","현재 공유 대화를 암호화되지 않은 TXT 파일로 저장합니다. 저장 위치를 확인하세요."):return
        dest=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("텍스트","*.txt")],initialfile="Kimho_AI_chat.txt")
        if not dest:return
        try:Path(dest).write_text("\n\n".join(("나" if m["role"]=="user" else "Kimho AI")+"\n"+m["content"] for m in history),encoding="utf-8");self.status.set("대화 내보내기 완료")
        except OSError as error:messagebox.showerror("내보내기 실패",str(error))
    def correct_answer(self):
        history=self.shared.snapshot()
        prompt=next((m["content"] for m in reversed(history) if m["role"]=="user"),"")
        if not prompt:messagebox.showinfo("정정","먼저 대화를 시작하세요.");return
        self.open_page(self.knowledge_tab)
        self.note_title.delete(0,"end");self.note_title.insert(0,prompt[:100])
        self.note_body.delete("1.0","end");self.note_body.focus_set()
        self.status.set("올바른 내용을 입력하고 저장하세요. 이후 관련 PC 질문에 참고합니다.")
    def build_improve(self,parent):
        ttk.Label(parent,text="자체 진단 및 개선 제안",font=("맑은 고딕",15,"bold")).pack(anchor="w")
        ttk.Label(parent,text="런타임·모델 무결성·지식 DB를 확인합니다. AI가 사용자 피드백과 진단을 바탕으로 개선안을 제안합니다. 코드를 자동 실행하거나 재학습하지 않습니다.",wraplength=720).pack(anchor="w",pady=5)
        row=ttk.Frame(parent);row.pack(fill="x",pady=5)
        self.inspect_button=ttk.Button(row,text="자체 진단 실행",style="Primary.TButton",command=self.diagnose);self.inspect_button.pack(side="left")
        self.update_button=ttk.Button(row,text="검증된 업데이트 확인",command=self.check_update);self.update_button.pack(side="left",padx=6)
        ttk.Checkbutton(row,text="AI 중단 시 오프라인 1회 복구",variable=self.auto_recover).pack(side="left",padx=4)
        self.health_text=tk.Text(parent,height=8,wrap="word",background="white",foreground=INK,state="disabled");self.health_text.pack(fill="both",expand=True)
        ttk.Label(parent,text="개선이 필요한 사항 (선택)").pack(anchor="w",pady=(8,3))
        self.improve_input=tk.Text(parent,height=3,wrap="word",background="white",foreground=INK);self.improve_input.pack(fill="x")
        ttk.Button(parent,text="AI 개선안 생성",command=self.propose_improvement).pack(anchor="e",pady=5)
    def check_update(self):
        if self.updating:return
        self.updating=True;self.update_button.configure(state="disabled");self.status.set("GitHub 공식 릴리스 조회 중")
        def done(release,err):
            self.updating=False;self.update_button.configure(state="normal")
            if err:messagebox.showerror("업데이트 확인 실패",err);self.status.set("업데이트 조회 실패");return
            if release is None:messagebox.showinfo("업데이트","현재보다 높은 SHA-256 제공 PC 릴리스가 없습니다.");self.status.set("업데이트 확인 완료");return
            self.status.set("새 릴리스 확인: "+release.tag)
            if not messagebox.askyesno("새 버전",f"{release.tag} (약 {release.size/1e6:.1f}MB)\nGitHub 게시 SHA-256 대조 후 별도 EXE로 저장할까요? 자동 실행·설치하지 않습니다."):return
            dest=filedialog.asksaveasfilename(defaultextension=".exe",filetypes=[("EXE","*.exe")],initialfile="Kimho_AI_PC_v"+".".join(map(str,release.version))+".exe")
            if not dest:return
            self.updating=True;self.update_button.configure(state="disabled")
            def progress(n,total):self.events.put(("progress","새 버전",n,total))
            def saved(path,error):
                self.updating=False;self.update_button.configure(state="normal")
                if error:messagebox.showerror("업데이트 저장 실패",error)
                else:messagebox.showinfo("검증 완료",f"SHA-256 일치: {path}\n기존 앱을 종료하고 새 EXE를 실행하세요.")
                self.status.set(error or "새 EXE 저장 및 SHA-256 검증 완료")
            self.run(lambda:download_release(release,dest,progress),saved)
        self.run(lambda:latest_release(VERSION),done)
    def diagnose(self):
        if self.inspecting:return
        self.inspecting=True;self.inspect_button.configure(state="disabled")
        def done(result,err):
            self.inspecting=False;self.inspect_button.configure(state="normal")
            self.last_diagnostics=result or "";self.health_text.configure(state="normal");self.health_text.delete("1.0","end")
            self.health_text.insert("1.0",result or ("진단 오류: "+str(err)));self.health_text.configure(state="disabled")
        self.run(lambda:inspect_installation(ROOT,self.knowledge),done)
    def propose_improvement(self):
        if self.starting or not self.runtime.is_alive():messagebox.showinfo("안내","먼저 PC AI를 시작하고 준비가 완료될 때까지 기다리세요.");return
        if self.sending or self.dev_inference:return
        feedback=self.improve_input.get("1.0","end").strip()[:400]
        summary=self.last_diagnostics[:400]
        self.send_prompt("Kimho AI의 개선 우선순위와 안전한 해결 방법을 제안해 주세요. 코드가 실제로 수정되었다고 주장하지 마세요.\n진단: "+summary+"\n피드백: "+feedback,local_notes=False)
        self.open_page(self.chat_tab)
    def build_knowledge(self,parent):
        ttk.Label(parent,text="개인 지식 저장",font=("맑은 고딕",13,"bold")).pack(anchor="w")
        ttk.Label(parent,text="직접 저장한 내용만 PC에 보관합니다. 모델 재학습이 아니며, 데이터는 별도 암호화되지 않습니다.",wraplength=730).pack(anchor="w")
        row=ttk.Frame(parent);row.pack(fill="x",pady=(5,2))
        ttk.Label(row,text="제목").pack(side="left")
        self.note_title=ttk.Entry(row);self.note_title.pack(side="left",fill="x",expand=True,padx=6)
        ttk.Button(row,text="저장",command=self.save_note).pack(side="right")
        self.note_body=tk.Text(parent,height=3,wrap="word",background="white",foreground=INK);self.note_body.pack(fill="x")
        row=ttk.Frame(parent);row.pack(fill="x",pady=4)
        self.note_list=ttk.Treeview(row,columns=("title",),show="headings",height=3,selectmode="browse")
        self.note_list.heading("title",text="저장된 지식")
        self.note_list.pack(side="left",fill="both",expand=True)
        self.note_list.bind("<<TreeviewSelect>>",self.show_note)
        ttk.Button(row,text="선택 삭제",command=self.delete_note).pack(side="right",padx=5)
        ttk.Separator(parent).pack(fill="x",pady=7)
        ttk.Label(parent,text="위키백과 정보조회",font=("맑은 고딕",13,"bold")).pack(anchor="w")
        ttk.Label(parent,text="검색어만 위키백과에 전송합니다. 검색 결과는 공개 백과 자료이며 실시간 뉴스·시세 조회는 아닙니다.",wraplength=730).pack(anchor="w")
        row=ttk.Frame(parent);row.pack(fill="x",pady=5)
        self.wiki_query=ttk.Entry(row);self.wiki_query.pack(side="left",fill="x",expand=True)
        self.wiki_language=ttk.Combobox(row,values=("ko","en"),state="readonly",width=4);self.wiki_language.set("ko");self.wiki_language.pack(side="left",padx=5)
        self.wiki_button=ttk.Button(row,text="조회",command=self.search_wiki);self.wiki_button.pack(side="left")
        self.wiki_ask=ttk.Button(row,text="AI로 요약",command=self.ask_wiki,state="disabled");self.wiki_ask.pack(side="left",padx=(5,0))
        self.wiki_text=tk.Text(parent,height=5,wrap="word",state="disabled",background="white",foreground=INK);self.wiki_text.pack(fill="both",expand=True)
        self.wiki_query.bind("<Return>",lambda _:self.search_wiki())
        self.refresh_notes()
    def refresh_notes(self):
        self.note_list.delete(*self.note_list.get_children())
        for item in self.knowledge.list():
            self.note_list.insert("","end",iid=str(item.id),values=(item.title,))
    def show_note(self,_event=None):
        selection=self.note_list.selection()
        if selection:
            for item in self.knowledge.list():
                if str(item.id)==selection[0]:
                    self.note_title.delete(0,"end");self.note_title.insert(0,item.title)
                    self.note_body.delete("1.0","end");self.note_body.insert("1.0",item.body);break
    def save_note(self):
        try:
            self.knowledge.add(self.note_title.get(),self.note_body.get("1.0","end"))
            self.refresh_notes();self.note_title.delete(0,"end");self.note_body.delete("1.0","end")
            self.status.set("개인 지식 저장 완료")
        except Exception as e:messagebox.showerror("저장 오류",str(e))
    def delete_note(self):
        selected=self.note_list.selection()
        if selected and messagebox.askyesno("삭제","선택한 개인 지식을 삭제할까요?"):
            try:
                self.knowledge.delete(int(selected[0]));self.refresh_notes();self.note_title.delete(0,"end");self.note_body.delete("1.0","end")
            except Exception as e:messagebox.showerror("삭제 오류",str(e))
    def set_wiki_text(self,value):
        self.wiki_text.configure(state="normal");self.wiki_text.delete("1.0","end");self.wiki_text.insert("1.0",value);self.wiki_text.configure(state="disabled")
    def search_wiki(self):
        if self.wiki_busy:return
        query=self.wiki_query.get().strip();lang=self.wiki_language.get()
        if not 1<=len(query)<=200:messagebox.showinfo("검색","검색어를 1~200자로 입력하세요.");return
        if not messagebox.askokcancel("인터넷 조회","입력한 검색어를 위키백과에 보냅니다. 개인정보는 입력하지 마세요. 계속할까요?"):return
        self.wiki_busy=True;self.wiki_results=[];self.wiki_button.configure(state="disabled");self.wiki_ask.configure(state="disabled");self.set_wiki_text("검색 중…")
        def done(result,err):
            self.wiki_busy=False;self.wiki_button.configure(state="normal")
            if err:self.set_wiki_text("조회를 완료하지 못했습니다: "+err);return
            self.wiki_results=result;self.last_wiki_query=query
            if not result:self.set_wiki_text("관련 자료를 찾지 못했습니다.");return
            self.set_wiki_text("\n\n".join(f"{r.title}\n{r.excerpt}\n출처: {r.url} (CC BY-SA)" for r in result))
            self.wiki_ask.configure(state="normal")
        self.run(lambda:lookup_wikipedia(query,lang),done)
    def ask_wiki(self):
        if not self.wiki_results:return
        if self.starting or not self.runtime.is_alive():messagebox.showinfo("안내","먼저 PC AI를 시작하고 준비가 완료될 때까지 기다리세요.");return
        if self.sending or self.dev_inference:return
        self.send_prompt(f"{self.last_wiki_query}에 대해 조회한 자료를 바탕으로 한국어로 요약해 주세요.",tuple(self.wiki_results))
        self.open_page(self.chat_tab)
    def start_ai(self):
        if self.starting or self.sending or self.pairing or self.runtime.is_alive():return
        self.ensure_ai()
    def ensure_ai(self,on_ready=None,on_error=None):
        if self.runtime.is_alive():
            if on_ready:on_ready()
            return
        if self.starting:
            if on_ready:self.ready_action=on_ready;self.ready_error=on_error
            return
        if not bundled_crt().is_dir() and missing_vc_runtime():
            reason="Windows C++ 런타임 누락. 공식 설치 후 다시 보내기를 누르세요."
            self.status.set(reason)
            if on_error:on_error(reason)
            self.install_runtime();return
        files=((self.runtime.root/"llama-b13638.zip",ENGINE_SIZE),(self.runtime.root/"qwen3-06b-q4km.gguf",MODEL_SIZE))
        try:cached=all(path.is_file() and path.stat().st_size==size for path,size in files)
        except OSError:cached=False
        if not cached and not messagebox.askokcancel("최초 AI 준비","무료 AI 모델과 엔진 약 425MB를 공식 사이트에서 다운로드합니다. 질문 내용은 PC 밖으로 전송하지 않습니다. 준비되면 질문을 자동 처리합니다. 계속할까요?"):
            if on_error:on_error("AI 준비가 취소되었습니다. 다시 보내기를 누르세요.")
            return
        self.recovery_used=False
        self.launch_ai(offline=False,on_ready=on_ready,on_error=on_error)
    def launch_ai(self,offline=False,on_ready=None,on_error=None):
        self.ready_action=on_ready;self.ready_error=on_error
        self.starting=True;self.start_button.configure(text="AI 복구 중" if offline else "AI 준비 중",state="disabled")
        self.status.set("AI 엔진 준비 중 · 준비되면 질문을 자동 처리합니다");self.bar.configure(mode="indeterminate");self.bar.start(15)
        last=[0.0]
        def progress(name,n,total):
            now=time.monotonic()
            if now-last[0]<.15 and n!=total:return
            last[0]=now;self.events.put(("progress",name,n,total))
        def done(port,err):
            self.starting=False;self.bar.stop();self.bar.configure(mode="determinate")
            ready=self.ready_action;failure=self.ready_error;self.ready_action=None;self.ready_error=None
            if err:
                self.status.set("AI 준비/복구 실패: "+err);self.start_button.configure(text="PC AI 다시 시작",state="normal")
                if failure:failure(err)
            else:
                self.status.set("PC AI 준비 완료 · 로컬 대화 가능");self.start_button.configure(text="PC AI 실행 중",state="disabled");self.bar["value"]=100
                if ready:ready()
        def start():
            self.bridge.stop()
            return self.runtime.start(progress,offline=offline)
        self.url.set("");self.pin.set("");self.link.set("연결 전")
        self.run(start,done)
    def command_prefix(self,prefix):
        current=self.draft.get("1.0","end").strip()
        self.draft.delete("1.0","end");self.draft.insert("1.0",prefix+current);self.draft.focus_set();self.draft.mark_set("insert","end-1c")
    def web_from_chat(self,prompt,query):
        if not 1<=len(query)<=200:
            messagebox.showinfo("웹검색","웹검색: 검색어 (1~200자) 형식으로 입력하세요.");return
        if not messagebox.askokcancel("공개 웹 조회",f"입력한 검색어를 위키백과·GitHub 공개 검색 API에 전송합니다.\n검색어: {query}\n개인정보나 비밀 키는 입력하지 마세요."):
            return
        self.sending=True;self.send_button.configure(state="disabled");self.status.set("공개 웹 자료 조회 중…")
        def work():
            found=research(query,technical=True)
            response="공개 웹 조회 결과 · 실제 출처\n"+source_text(found)
            self.shared.append_tool_exchange(prompt,response[:16000])
            return found
        def done(result,err):
            self.sending=False;self.send_button.configure(state="normal")
            if err:self.show_chat_error(prompt,"웹 조회 오류: "+str(err));return
            if self.draft.get("1.0","end").strip()==prompt:self.draft.delete("1.0","end")
            self.status.set("웹 조회 완료 · 출처는 대화에 표시됨" if result.sources else "웹 자료 없음 또는 조회 제한")
        self.run(work,done)
    def send(self):
        if self.sending or self.dev_inference:return
        prompt=self.draft.get("1.0","end").strip()
        if not prompt:return
        if len(prompt)>1000:messagebox.showinfo("안내","질문은 1000자까지 입력하세요.");return
        mode,goal=classify(prompt)
        if mode=="web":self.web_from_chat(prompt,goal);return
        if mode in ("github_connect","github_status"):self.dev_panel.github_command(mode,prompt);return
        if mode=="develop":
            try:plan=plan_for(goal)
            except ValueError as exc:messagebox.showinfo("개선 대상",str(exc));return
            self.ensure_ai(lambda:self.dev_panel.start_from_chat(prompt,goal,plan),lambda reason:self.show_chat_error(prompt,reason));return
        self.send_prompt(prompt)
    def show_chat_error(self,prompt,reason):
        self.pending_chat=None;self.failed_chat=(prompt,str(reason)[:1200]);self.sending=False
        self.send_button.configure(text="다시 보내기",state="normal")
        self.status.set("응답하지 못했습니다 · 대화창에서 원인을 확인하세요");self.bar.stop();self.bar.configure(mode="determinate")
    def send_prompt(self,prompt,wiki=(),local_notes=True):
        if self.sending or self.dev_inference:return
        use_notes=local_notes and self.use_notes.get()
        self.sending=True;self.failed_chat=None;self.pending_chat=(prompt,"AI 준비 중…")
        self.send_button.configure(text="답변 대기 중",state="disabled")
        recovered=[False]
        def work():
            try:notes=self.knowledge.search(prompt) if use_notes and not wiki else []
            except Exception:notes=[]  # corrupted optional knowledge cannot block chat
            reference,sources=references(notes,wiki)
            return self.shared.request({"messages":[{"role":"user","content":prompt}]},self.runtime.port,reference=reference,sources=sources)
        def done(result,err):
            if err:
                if not self.runtime.is_alive() and not recovered[0]:
                    recovered[0]=True;self.pending_chat=(prompt,"AI 연결 끊김 · 검증된 엔진으로 복구 중…")
                    self.launch_ai(offline=True,on_ready=submit,on_error=lambda reason:self.show_chat_error(prompt,reason))
                else:self.show_chat_error(prompt,err)
                return
            self.pending_chat=None;self.failed_chat=None;self.sending=False
            self.bar.stop();self.bar.configure(mode="determinate",value=100)
            self.send_button.configure(text="보내기",state="normal")
            if self.draft.get("1.0","end").strip()==prompt:self.draft.delete("1.0","end")
            self.status.set("AI 답변 완료")
        def submit():
            self.pending_chat=(prompt,"로컬 AI가 답변을 생성하고 있습니다…")
            self.status.set("AI 응답 생성 중 · 느린 PC에서는 시간이 걸릴 수 있습니다");self.bar.configure(mode="indeterminate");self.bar.start(15)
            self.run(work,done)
        self.ensure_ai(submit,lambda reason:self.show_chat_error(prompt,reason))
    def clear(self):
        if messagebox.askyesno("대화 삭제","PC 공유 세션을 지울까요? 휴대폰에 저장된 기록은 삭제되지 않습니다."):
            self.run(self.shared.clear,lambda _,err:self.status.set(err or "PC 공유 세션 삭제 완료"))
    def start_pair(self):
        if self.starting or not self.runtime.is_alive():messagebox.showinfo("안내","먼저 PC AI를 시작하고 준비가 완료될 때까지 기다리세요.");return
        if self.pairing:return
        host=self.host.get().strip();key=self.pair_key.get().strip();peer=self.peer.get().strip()
        if not host or not key or not peer:messagebox.showinfo("안내","PC IPv4, S24 Wi-Fi IPv4, 휴대폰 공개키를 입력하세요.");return
        self.pairing=True;self.pair_button.configure(state="disabled")
        def done(result,err):
            self.pairing=False;self.pair_button.configure(state="normal")
            if err:self.link.set("연결 실패: "+err);self.url.set("");self.pin.set("")
            else:self.url.set(result[0]);self.pin.set(result[1]);self.link.set("연결 대기 중 · 휴대폰에서 PC 연결 확인");self.pair_key.set("")
        self.run(lambda:self.bridge.start(ROOT/"pairing",host,key,self.render,self.runtime.port,self.shared,allowed_peer=peer),done)
    def stop_pair(self):
        if self.pairing:return
        self.pairing=True
        def done(_,err):
            self.pairing=False;self.link.set(err or "연결 종료");self.url.set("");self.pin.set("")
        self.run(self.bridge.stop,done)
    def new_video(self,seconds):
        try:self.render.submit(seconds)
        except Exception as e:messagebox.showinfo("영상 작업",str(e))
    def selected_video(self):
        rows=self.tree.selection()
        if not rows:return None
        ident=rows[0]
        try:
            if self.render.status(ident)["state"]=="done":return ROOT/"renders"/(ident+".mp4")
        except KeyError:pass
        messagebox.showinfo("영상","완료된 작업을 선택하세요.");return None
    def open_video(self):
        path=self.selected_video()
        if path:
            try:os.startfile(str(path))
            except OSError as e:messagebox.showerror("재생 실패",str(e))
    def save_video(self):
        path=self.selected_video()
        if path:
            dest=filedialog.asksaveasfilename(defaultextension=".mp4",filetypes=[("MP4","*.mp4")],initialfile="Kimho_AI_video.mp4")
            if dest:
                try:shutil.copyfile(path,dest)
                except OSError as e:messagebox.showerror("저장 실패",str(e))
    def poll(self):
        while True:
            try:event=self.events.get_nowait()
            except queue.Empty:break
            if event[0]=="progress":
                _,name,n,total=event;self.bar.stop();self.bar.configure(mode="determinate");self.status.set(f"{name} 확인 · {n/1e6:.1f}/{total/1e6:.1f} MB");self.bar["value"]=100*n/total
                if name=="AI 모델" and n==total:self.bar.configure(mode="indeterminate");self.bar.start(15);self.status.set("모델 다운로드 완료 · AI 엔진 시작 중…")
            else:event[0](event[1],event[2])
        if not self.starting and not self.sending and not self.dev_inference and not self.pairing and self.runtime.port is not None and not self.runtime.is_alive():
            if self.auto_recover.get() and not self.recovery_used:
                self.recovery_used=True;self.status.set("AI 엔진 중단 감지 · 검증된 파일로 1회 복구 중")
                self.launch_ai(offline=True)
            else:
                self.runtime.stop()
                self.start_button.configure(text="PC AI 다시 시작",state="normal")
                self.status.set("AI 엔진이 중단되었습니다. 다시 시작하세요.")
                self.stop_pair()
        hist=self.shared.snapshot();view=(hist,self.pending_chat,self.failed_chat)
        if view!=self.last_history:
            self.last_history=view;self.transcript.configure(state="normal");self.transcript.delete("1.0","end")
            if not hist:self.transcript.insert("end","무엇을 도와드릴까요?\n",("welcome",));self.transcript.insert("end","질문을 보내면 AI가 자동 준비됩니다.\n웹검색: 검색어   ·   기능개선: 개선할 기능\n/github 연결   ·   /github 상태\n")
            for msg in hist:
                is_user=msg["role"]=="user"
                self.transcript.insert("end",("나" if is_user else "Kimho AI")+"\n",("user_name" if is_user else "ai_name",))
                self.transcript.insert("end",msg["content"]+"\n\n",("user_body" if is_user else "ai_body",))
            if self.pending_chat or self.failed_chat:
                question,detail=self.pending_chat or self.failed_chat
                self.transcript.insert("end","나\n",("user_name",));self.transcript.insert("end",question+"\n\n",("user_body",))
                self.transcript.insert("end",("시스템 오류" if self.failed_chat else "Kimho AI · 진행 중")+"\n",("ai_name",))
                self.transcript.insert("end",detail+"\n"+("입력 내용은 유지됩니다. 다시 보내기를 누르세요.\n" if self.failed_chat else ""),("ai_body",))
            self.transcript.configure(state="disabled");self.transcript.see("end")
        jobs=self.render.snapshot()
        if jobs!=self.last_jobs:
            select=self.tree.selection();self.tree.delete(*self.tree.get_children())
            for j in reversed(jobs):self.tree.insert("","end",iid=j["id"],values=(j["id"],j["seconds"],j["state"]))
            if select and self.tree.exists(select[0]):self.tree.selection_set(select[0])
            self.last_jobs=jobs
        firewall=self.bridge.firewall_snapshot()
        if firewall is None:self.firewall_status.set("방화벽: 외부 연결 닫힘")
        else:
            blocked=sum(firewall[k] for k in ("peer_blocked","rate_blocked","capacity_blocked","tls_failed","auth_failed","invalid_request","request_deadline"))
            self.firewall_status.set(f"방화벽 활성 · 등록 IP만 허용 · 기록된 차단/거부 {blocked}건")
        self.ui.after(300,self.poll)
    def close(self):
        if self.starting or self.pairing or self.sending or self.wiki_busy or self.inspecting or self.updating or self.dev_panel.busy or any(j["state"] in ("queued","running") for j in self.render.snapshot()):
            messagebox.showinfo("종료","현재 실행 중인 작업을 마친 뒤 종료하세요.");return
        self.bridge.stop();self.runtime.stop();self.render.close();self.ui.destroy()

def self_test():
    import traceback
    from kimho_android.bridge.server import render_duel
    print("Starting packaged MP4 self-test",flush=True)
    with tempfile.TemporaryDirectory() as d:
        store=KnowledgeStore(Path(d)/"notes.sqlite3")
        store.add("Kimho AI","local knowledge")
        assert store.search("Kimho AI")[0].body=="local knowledge"
        print("Packaged knowledge SQLite self-test passed",flush=True)
        sessions=ConversationStore(Path(d)/"conversations.sqlite3")
        ident=sessions.save([{"role":"user","content":"hello"},{"role":"assistant","content":"world"}])
        assert sessions.load(ident)[1]["content"]=="world"
        print("Packaged saved conversation self-test passed",flush=True)
        path=setup_ffmpeg(Path(d))
        # Same-size corruption must be repaired from the bundled executable.
        original=sha(path)
        with path.open("r+b") as file:
            first=file.read(1);file.seek(0);file.write(bytes([first[0]^0xff]))
        if sha(path)==original:raise RuntimeError("Tampering test failed")
        path=setup_ffmpeg(Path(d))
        if sha(path)!=original:raise RuntimeError("FFmpeg recovery failed")
        print("Packaged FFmpeg integrity recovery self-test passed",flush=True)
        print("Checking bundled FFmpeg",flush=True)
        subprocess.run([str(path),"-version"],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        def checked_render(target,seconds):
            try:
                return render_duel(target,seconds)
            except Exception:
                traceback.print_exc()
                raise
        print("Rendering 2-second MP4",flush=True)
        queue=RenderQueue(Path(d)/"out",render=checked_render)
        try:
            job=queue.submit(2)
            for _ in range(600):
                result=queue.status(job["id"])
                if result["state"] in ("done","failed"):break
                time.sleep(.25)
            result=queue.status(job["id"])
            print("Render result:",result,flush=True)
            if result["state"]!="done":raise RuntimeError(str(result))
            if queue.video(job["id"])[4:8]!=b"ftyp":raise RuntimeError("Invalid video")
        finally:
            queue.close()
    print("Packaged MP4 self-test passed",flush=True)

def self_test_ui():
    # Build the full window, switch through every page, verify chat storage UI,
    # and close. No model download or real GitHub update is triggered.
    global ROOT
    with tempfile.TemporaryDirectory() as d:
        ROOT=Path(d)
        window=tk.Tk()
        desktop=Desktop(window)
        try:
            for page in desktop.page_names:
                desktop.open_page(page);window.update_idletasks()
                assert desktop.page_title.get()==desktop.page_names[page]
            desktop.open_page(desktop.chat_tab)
            for size in ("900x660","760x500"):
                window.geometry(size);window.update()
                assert desktop.draft.winfo_ismapped() and desktop.draft.winfo_height()>=40, "Chat input clipped"
                assert desktop.send_button.winfo_ismapped() and desktop.send_button.winfo_height()>15, "Send button clipped"
                assert desktop.bar.winfo_ismapped() and desktop.bar.winfo_height()>5, "Progress bar clipped"
            desktop.draft.focus_force();window.update()
            desktop.draft.event_generate("<KeyPress>",keysym="a");desktop.draft.event_generate("<KeyRelease>",keysym="a");window.update()
            assert desktop.draft.get("1.0","end-1c")=="a", "Tk keyboard input not received"
            desktop.draft.delete("1.0","end")
            print("Packaged visible chat composer keyboard and send controls passed",flush=True)
            assert desktop.dev_panel.workspace is None
            print("Packaged desktop UI navigation self-test passed",flush=True)
        finally:desktop.close()

def self_test_ai():
    """Exercise real, verified first-run provisioning and local server health."""
    global ROOT
    import re,urllib.request
    from unittest.mock import patch
    from kimho_pc.inference import local_chat as relay_chat
    with tempfile.TemporaryDirectory() as d:
        ROOT=Path(d);window=tk.Tk();desktop=Desktop(window);runtime=desktop.runtime
        last={}
        def progress(name,n,total):
            pct=n*100//total
            bucket=pct//10
            if last.get(name)!=bucket:
                print(f"{name}: {pct}% ({n}/{total})",flush=True)
                last[name]=bucket
        try:
            # Exactly the shipped chat composer and Send callback. Do not call
            # the server health endpoint directly as a substitute for UI chat.
            prompt="안녕하세요. 한국어로 안녕하세요라고 짧게 답해 주세요."
            desktop.draft.insert("1.0",prompt)
            with patch.object(messagebox,"askokcancel",return_value=True):
                desktop.send_button.invoke()
                deadline=time.monotonic()+300
                while desktop.sending and time.monotonic()<deadline:
                    window.update();time.sleep(.03)
                window.update()
            if desktop.failed_chat:raise RuntimeError("First-send UI chat failed: "+str(desktop.failed_chat))
            if desktop.sending:raise RuntimeError("First-send UI chat timed out")
            history=desktop.shared.snapshot()
            if len(history)!=2 or history[0]["content"]!=prompt or not re.search(r"[가-힣]",history[1]["content"]):
                raise RuntimeError("Actual Korean assistant answer missing")
            transcript=desktop.transcript.get("1.0","end")
            if prompt not in transcript or history[1]["content"] not in transcript:raise RuntimeError("AI answer not displayed in actual chat transcript")
            if not runtime.is_alive():raise RuntimeError("Local AI not running")
            from kimho_pc.runtime import CRT_REQUIRED
            engine=next((runtime.root/"llama-b13638").rglob("llama-server.exe")).parent
            assert all((engine/name).is_file() for name in CRT_REQUIRED),"App-local CRT not staged"
            print("Packaged app-local C++ runtime verification passed",flush=True)
            print("Packaged actual first-send Korean chat UI self-test passed",flush=True)
            port=runtime.port
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            # Actual local model generates a bounded source replacement with research context.
            from kimho_pc.devtools import propose,candidate
            fixture=Path(d)/"draft-fixture";source=fixture/"video_engine"/"camera.py"
            source.parent.mkdir(parents=True);source.write_text("def camera_view():\n    return 1\n",encoding="utf-8")
            raw=propose(fixture,"video_engine/camera.py",1,2,
                        "Change return 1 to return 2. Return only the complete function def camera_view(): followed by indented return 2.",
                        port,relay_chat,"Reference data: Python functions return a value.")
            if not raw.strip():raise RuntimeError("Local source draft returned no text")
            try:
                edit=candidate(fixture,"video_engine/camera.py",1,2,raw)
                print("Packaged local research-aware source draft syntax passed",flush=True)
            except (SyntaxError,ValueError):
                print("Packaged local research-aware draft returned text; invalid draft blocked",flush=True)
            if source.read_text(encoding="utf-8")!="def camera_view():\n    return 1\n":raise RuntimeError("Draft modified source without approval")
            print("Packaged local research-aware draft safety self-test passed",flush=True)
            # Connect the actual packaged command pipeline to live docs, public Git and local inference.
            from kimho_pc.research import plan_for
            from kimho_pc.chat_development import make_draft
            plan=plan_for("스토리 시간 검증")
            draft=make_draft(Path(d)/"integrated",plan,
                "Keep the same function signature and original logic. Improve the ValueError message 'Negative time' to 'Time must be nonnegative'. Return only the whole function.",
                port,relay_chat,progress=lambda m:print(m,flush=True))
            if not draft.workspace or not draft.target or not draft.research.sources:
                raise RuntimeError("Integrated GitHub/research pipeline did not reach source editing")
            for item in draft.research.sources:print(f"Research source: {item.kind} {item.url}",flush=True)
            draft.workspace.clean()
            if draft.workspace.committed:raise RuntimeError("Unapproved source commit")
            if not draft.valid:raise RuntimeError("Integrated local AI draft failed validation: "+draft.error)
            print("Packaged live research GitHub and local AI draft self-test passed",flush=True)
            # Exercise the same offline recovery used by the desktop after a crash.
            runtime.process.kill()
            runtime.process.wait(timeout=10)
            if runtime.is_alive():raise RuntimeError("Crash detection failed")
            recovered=runtime.start(progress,offline=True)
            if not runtime.is_alive():raise RuntimeError("Offline recovery failed")
            with opener.open(f"http://127.0.0.1:{recovered}/health",timeout=10) as response:
                if response.status!=200:raise RuntimeError("Recovered model unhealthy")
            print("Packaged offline recovery self-test passed",flush=True)
            print("Packaged HTTPS provisioning and local AI self-test passed",flush=True)
        finally:
            runtime.stop();desktop.bridge.stop();desktop.render.close();window.destroy()

def self_test_main():
    # PyInstaller --windowed programs have no console streams. Capture diagnostics
    # and handle failures without an interactive error dialog in unattended CI.
    import traceback
    log_path=Path(os.environ.get("KIMHO_SELF_TEST_LOG",str(Path.cwd()/"kimho-self-test.log")))
    with log_path.open("w",encoding="utf-8",buffering=1) as log, open(os.devnull,"r") as empty:
        old_streams=sys.stdin,sys.stdout,sys.stderr
        sys.stdin,sys.stdout,sys.stderr=empty,log,log
        try:
            if "--self-test-ai" in sys.argv:self_test_ai()
            elif "--self-test-ui" in sys.argv:self_test_ui()
            else:self_test()
            return 0
        except Exception:
            traceback.print_exc(file=log)
            return 1
        finally:
            sys.stdin,sys.stdout,sys.stderr=old_streams

if __name__=="__main__":
    if "--self-test" in sys.argv or "--self-test-ai" in sys.argv or "--self-test-ui" in sys.argv:sys.exit(self_test_main())
    elif "--legacy" in sys.argv:Desktop(tk.Tk()).ui.mainloop()
    elif "--web-test" in sys.argv:
        from kimho_pc.web_app import serve
        test_root=os.environ.get("KIMHO_WEB_TEST_ROOT");url_file=os.environ.get("KIMHO_WEB_TEST_URL_FILE")
        if not test_root or not url_file:sys.exit(2)
        serve(Path(test_root),test_url_file=url_file,open_browser=False)
    else:
        from kimho_pc.web_app import serve
        try:serve(ROOT)
        except Exception as exc:
            try:
                from kimho_pc.error_log import record
                record(ROOT,VERSION,"startup",exc)
            except Exception:pass
            raise
