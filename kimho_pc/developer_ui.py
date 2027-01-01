"""Tk developer panel; previews and explicitly approved Git sync."""
from __future__ import annotations
import os
import webbrowser
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
from kimho_pc.devtools import ALLOWED_FILES,prepare_workspace,read_source,selection,candidate,propose,function_ranges
from kimho_pc.inference import local_chat as relay_chat
from kimho_pc.chat_development import make_draft,report
from kimho_pc.research import DOCS
from kimho_pc.github_sync import ci_status,SHA

class DeveloperPanel:
    def __init__(self, host, parent, app_root):
        self.host=host;self.root=app_root;self.workspace=None;self.busy=False;self.compare_url=None
        self.state=tk.StringVar(value="개선 작업공간 없음")
        ttk.Label(parent,text="PC 소스 개발",style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(parent,text="로컬 AI가 선택한 코드 범위의 수정안을 만듭니다. 검토한 변경만 전용 Git 브랜치로 커밋·푸시합니다.",wraplength=760).pack(anchor="w",pady=(2,7))
        row=ttk.Frame(parent);row.pack(fill="x")
        self.prepare=ttk.Button(row,text="GitHub 소스 받기",style="Primary.TButton",command=lambda:self.start_workspace());self.prepare.pack(side="left")
        self.select_repo=ttk.Button(row,text="기존 Git 폴더",command=self.choose_repo);self.select_repo.pack(side="left",padx=5)
        self.open_folder=ttk.Button(row,text="작업 폴더",command=self.open_worktree,state="disabled");self.open_folder.pack(side="left")
        self.retry=ttk.Button(row,text="푸시 재시도",command=self.retry_push,state="disabled");self.retry.pack(side="right")
        self.compare=ttk.Button(row,text="GitHub 변경 보기",command=lambda:self.compare_url and webbrowser.open(self.compare_url),state="disabled");self.compare.pack(side="right",padx=5)
        sync=ttk.Frame(parent);sync.pack(fill="x",pady=(3,0))
        self.connect=ttk.Button(sync,text="GitHub 연결 확인",command=lambda:self.github_command("github_connect","GitHub 연결 확인"));self.connect.pack(side="left")
        self.check=ttk.Button(sync,text="CI 테스트 결과",command=lambda:self.github_command("github_status","GitHub 테스트 결과"));self.check.pack(side="left",padx=5)
        ttk.Label(parent,textvariable=self.state,wraplength=760).pack(anchor="w",pady=4)
        row=ttk.Frame(parent);row.pack(fill="x",pady=3)
        self.file=ttk.Combobox(row,values=ALLOWED_FILES,state="readonly",width=38);self.file.set(ALLOWED_FILES[0]);self.file.pack(side="left",fill="x",expand=True)
        self.file.bind("<<ComboboxSelected>>",lambda _:self.show_source())
        ttk.Label(row,text="줄").pack(side="left",padx=(8,3))
        self.first=ttk.Entry(row,width=5);self.first.insert(0,"1");self.first.pack(side="left")
        ttk.Label(row,text="~").pack(side="left")
        self.last=ttk.Entry(row,width=5);self.last.insert(0,"12");self.last.pack(side="left")
        self.view=ttk.Button(row,text="선택 보기",command=self.show_selection,state="disabled");self.view.pack(side="left",padx=5)
        row=ttk.Frame(parent);row.pack(fill="x",pady=(0,3))
        ttk.Label(row,text="함수 선택").pack(side="left")
        self.function=ttk.Combobox(row,values=(),state="readonly");self.function.pack(side="left",fill="x",expand=True,padx=5)
        self.function.bind("<<ComboboxSelected>>",lambda _:self.pick_function())
        self.ranges={}
        source_frame=ttk.Frame(parent);source_frame.pack(fill="both",expand=True,pady=(0,4))
        self.source=tk.Text(source_frame,height=6,wrap="none",font=("Consolas",10),state="disabled",background="#f7fafc",foreground="#203543",relief="flat",padx=8,pady=6)
        self.source.pack(side="left",fill="both",expand=True)
        scroll=ttk.Scrollbar(source_frame,command=self.source.yview);scroll.pack(side="right",fill="y");self.source.configure(yscrollcommand=scroll.set)
        row=ttk.Frame(parent);row.pack(fill="x",pady=4)
        ttk.Label(row,text="개선 목표").pack(side="left")
        self.goal=ttk.Entry(row);self.goal.pack(side="left",fill="x",expand=True,padx=6)
        self.generate=ttk.Button(row,text="AI 수정안 생성",command=self.generate_edit,state="disabled");self.generate.pack(side="right")
        ttk.Label(parent,text="수정될 코드 · 직접 편집 가능").pack(anchor="w")
        self.replacement=tk.Text(parent,height=5,wrap="word",font=("Consolas",10),background="white",foreground="#203543",relief="solid",borderwidth=1,padx=8,pady=6);self.replacement.pack(fill="both",expand=True)
        row=ttk.Frame(parent);row.pack(fill="x",pady=(5,0))
        ttk.Label(row,text="로컬 검사는 Python 문법·변경 범위만 확인합니다.").pack(side="left")
        self.preview=ttk.Button(row,text="검사 · 차이 확인",style="Primary.TButton",command=self.preview_edit,state="disabled");self.preview.pack(side="right")
    def set_busy(self,busy):
        self.busy=busy
        state="disabled" if busy else "normal"
        self.prepare.configure(state=state);self.select_repo.configure(state=state);self.connect.configure(state=state);self.check.configure(state=state)
        self.file.configure(state="disabled" if busy else "readonly");self.function.configure(state="disabled" if busy else "readonly")
        can_edit=not busy and self.workspace is not None and not self.workspace.committed
        for widget in (self.view,self.generate,self.preview):
            widget.configure(state="normal" if can_edit else "disabled")
        self.open_folder.configure(state="normal" if not busy and self.workspace else "disabled")
        self.retry.configure(state="normal" if not busy and self.workspace and self.workspace.committed and not self.compare_url else "disabled")
        self.compare.configure(state="normal" if not busy and self.compare_url else "disabled")
    def choose_repo(self):
        folder=filedialog.askdirectory(title="기존 kimhorepo Git 저장소 루트")
        if folder:self.start_workspace(folder)
    def start_workspace(self,existing=None):
        if self.busy:return
        if self.workspace and not messagebox.askyesno("새 작업","현재 작업 폴더는 보관하고 새로운 개선 브랜치를 만들까요?"):return
        if not messagebox.askokcancel("소스 받기","GitHub의 공개 kimhorepo 최신 소스를 내려받아 별도 작업 폴더를 만듭니다. 기존 체크아웃은 수정하지 않습니다. Git for Windows 설치가 필요합니다."):return
        self.set_busy(True);self.state.set("GitHub 공개 소스 가져오는 중…")
        def done(result,err):
            if err:self.state.set("소스 준비 실패: "+err);self.set_busy(False);return
            self.workspace=result;self.compare_url=None;self.state.set("작업 브랜치: "+result.branch)
            self.set_busy(False);self.show_source()
        self.host.run(lambda:prepare_workspace(self.root,existing),done)
    def open_worktree(self):
        if self.workspace:
            try:os.startfile(str(self.workspace.root))
            except OSError as exc:messagebox.showerror("폴더 열기",str(exc))
    def set_source(self,value):
        self.source.configure(state="normal");self.source.delete("1.0","end");self.source.insert("1.0",value);self.source.configure(state="disabled")
    def show_source(self):
        if not self.workspace or self.busy:return
        try:
            source=read_source(self.workspace.root,self.file.get())
            self.set_source("\n".join(f"{i:4d}  {line}" for i,line in enumerate(source.splitlines(),1)))
            self.replacement.delete("1.0","end")
            self.ranges={name:(first,last) for name,first,last in function_ranges(source)}
            self.function.configure(values=tuple(self.ranges))
            if self.ranges:self.function.set(next(iter(self.ranges)));self.pick_function()
        except Exception as exc:self.state.set(str(exc))
    def pick_function(self):
        if self.function.get() in self.ranges:
            first,last=self.ranges[self.function.get()]
            self.first.delete(0,"end");self.first.insert(0,str(first))
            self.last.delete(0,"end");self.last.insert(0,str(last))
            self.show_selection()
    def bounds(self):
        return self.file.get(),int(self.first.get()),int(self.last.get())
    def show_selection(self):
        if not self.workspace or self.busy:return
        try:
            relative,first,last=self.bounds()
            code=selection(read_source(self.workspace.root,relative),first,last)
            self.replacement.delete("1.0","end");self.replacement.insert("1.0",code)
            self.source.see(f"{first}.0")
        except Exception as exc:messagebox.showerror("코드 선택",str(exc))
    def start_from_chat(self,prompt,goal,plan):
        if self.busy or self.host.sending or self.host.dev_inference:return
        if self.host.starting or not self.host.runtime.is_alive():
            messagebox.showinfo("AI 준비","기능개선에는 로컬 AI가 필요합니다. 먼저 PC AI 시작을 누르세요.");return
        if not 1<=len(goal)<=500:messagebox.showinfo("개선 목표","개선 목표는 1~500자로 입력하세요.");return
        if not messagebox.askokcancel("채팅 기반 기능개선",f"전송할 공개 검색어: {plan.query}\n조회처: GitHub 공개 저장소·README, 위키백과, 공식 기술 문서\n공식 문서: {DOCS.get(plan.relative,'없음')}\n대상: {plan.relative}\n최신 kimhorepo를 별도 작업공간에 수신하고 로컬 AI 수정안을 만듭니다. 기존 작업은 보관하며 커밋·푸시는 별도 승인합니다. 계속할까요?"):
            return
        self.set_busy(True);self.host.dev_inference=True;self.host.send_button.configure(state="disabled")
        self.state.set("웹 조사 → GitHub 소스 수신 → AI 수정안 생성 중…")
        self.host.status.set("웹 조사 및 소스 분석 중 · 커밋 전 검토 필요")
        port=self.host.runtime.port
        def work():
            def progress(label):
                self.host.events.put((lambda value,err:self.host.status.set(value),label,None))
            draft=make_draft(self.root,plan,goal,port,relay_chat,progress=progress)
            self.host.shared.append_tool_exchange(prompt,report(draft))
            return draft
        def done(draft,err):
            self.host.dev_inference=False;self.host.send_button.configure(state="normal");self.set_busy(False)
            if err:
                self.host.status.set("개선 요청 실패: "+str(err));return
            if self.host.draft.get("1.0","end").strip()==prompt:self.host.draft.delete("1.0","end")
            if not draft.workspace:
                self.host.status.set(draft.error or "조사 완료 · 소스 수정 없음")
                return
            self.workspace=draft.workspace;self.compare_url=None;self.set_busy(False)
            self.host.open_page(self.host.develop_tab)
            if draft.target:
                relative,first,last=draft.target
                self.file.set(relative);self.show_source()
                self.first.delete(0,"end");self.first.insert(0,str(first));self.last.delete(0,"end");self.last.insert(0,str(last))
                for name,bounds in self.ranges.items():
                    if bounds==(first,last):self.function.set(name);break
                self.replacement.delete("1.0","end");self.replacement.insert("1.0",draft.replacement)
                self.goal.delete(0,"end");self.goal.insert(0,goal)
            self.state.set("웹 조사 완료 · "+("문법·함수 계약 검사 통과, 승인 전 미적용" if draft.valid else "수정안 확인 필요: "+draft.error))
            self.host.status.set("웹 조사 결과는 AI 대화에 저장됨 · "+("검토 필요" if draft.valid else "자동 적용 중단"))
            if draft.valid:self.preview_edit()
        self.host.run(work,done)
    def generate_edit(self):
        if self.busy or not self.workspace:return
        if self.host.starting or not self.host.runtime.is_alive():
            messagebox.showinfo("AI 준비","먼저 PC AI를 시작하세요.");return
        if self.host.sending:messagebox.showinfo("대기","현재 AI 채팅 응답을 기다려 주세요.");return
        try:
            relative,first,last=self.bounds()
            selection(read_source(self.workspace.root,relative),first,last)
            goal=self.goal.get().strip()
            if not 1<=len(goal)<=500:raise ValueError("개선 목표를 1~500자로 입력하세요.")
        except Exception as exc:messagebox.showerror("코드 선택",str(exc));return
        workspace=self.workspace;port=self.host.runtime.port
        self.set_busy(True);self.state.set("로컬 모델이 수정안 생성 중…")
        self.host.dev_inference=True
        def done(result,err):
            self.host.dev_inference=False;self.set_busy(False)
            if err:self.state.set("AI 수정안 실패: "+err);return
            self.replacement.delete("1.0","end");self.replacement.insert("1.0",result)
            self.state.set("AI 수정안 생성 완료 · 아직 미적용. 검사 · 차이 확인을 선택하세요.")
        self.host.run(lambda:propose(workspace.root,relative,first,last,goal,port,relay_chat),done)
    def preview_edit(self):
        if self.busy or not self.workspace:return
        try:
            relative,first,last=self.bounds()
            edit=candidate(self.workspace.root,relative,first,last,self.replacement.get("1.0","end-1c"))
        except Exception as exc:messagebox.showerror("수정 검사 실패",str(exc));return
        dialog=tk.Toplevel(self.host.ui);dialog.title("소스 변경 검토");dialog.geometry("820x530");dialog.transient(self.host.ui);dialog.grab_set()
        ttk.Label(dialog,text="문법 검사 통과 · 직접 검토 후 적용할 변경",font=("맑은 고딕",13,"bold")).pack(anchor="w",padx=15,pady=10)
        text=tk.Text(dialog,wrap="none",background="#f7fafc",font=("Consolas",10),padx=8,pady=8)
        text.pack(fill="both",expand=True,padx=15)
        text.tag_config("add",foreground="#12633c",background="#e4f6ea");text.tag_config("del",foreground="#a52b39",background="#fdecef")
        for line in edit.diff.splitlines(keepends=True):text.insert("end",line,("add",) if line.startswith("+") else ("del",) if line.startswith("-") else ())
        text.configure(state="disabled")
        row=ttk.Frame(dialog,padding=10);row.pack(fill="x")
        ttk.Button(row,text="취소",command=dialog.destroy).pack(side="left")
        def approve():
            if not messagebox.askyesno("커밋 및 푸시","검토한 코드만 전용 브랜치에 저장하고 GitHub에 공개합니다. 생성 코드는 PC에서 실행하지 않으며 자동 병합하지 않습니다. GitHub CI에서 검증됩니다. 계속할까요?",parent=dialog):return
            dialog.destroy();self.commit_push(edit)
        ttk.Button(row,text="승인 · 커밋 및 푸시",style="Primary.TButton",command=approve).pack(side="right")
    def commit_push(self,edit):
        if self.busy or not self.workspace:return
        workspace=self.workspace;self.set_busy(True);self.state.set("승인한 변경 커밋 및 전용 브랜치 동기화 중…")
        def work():
            workspace.apply_commit(edit)
            return self.push_and_record(workspace)
        self.host.run(work,self.pushed)
    def retry_push(self):
        if self.busy or not self.workspace or not self.workspace.committed:return
        if not messagebox.askyesno("푸시 재시도","이전에 승인 및 커밋한 변경만 GitHub 전용 브랜치에 다시 푸시합니다."):return
        workspace=self.workspace;self.set_busy(True)
        self.host.run(lambda:self.push_and_record(workspace),self.pushed)
    def push_and_record(self,workspace):
        result=workspace.push()
        try:(self.root/"last-github-sync.txt").write_text(workspace.committed,encoding="ascii")
        except OSError:pass
        return result
    def github_command(self,mode,prompt):
        if self.busy or self.host.sending or self.host.dev_inference:return
        workspace=self.workspace
        if mode=="github_status":
            sha=(workspace.committed or workspace.base) if workspace else ""
            if not sha:
                try:sha=(self.root/"last-github-sync.txt").read_text(encoding="ascii").strip()
                except OSError:pass
            if not SHA.fullmatch(sha):
                messagebox.showinfo("GitHub 상태","먼저 GitHub 연결 확인 또는 기능개선을 실행하세요.");return
            if not messagebox.askokcancel("CI 상태","공개 kimhorepo의 선택한 커밋에 대한 GitHub Actions 결과를 조회합니다."):return
        else:
            if not messagebox.askokcancel("GitHub 연결","kimhorepo 공개 소스와 전용 브랜치에 대한 푸시 모의 검사를 실행합니다. 원격 소스는 변경하지 않습니다. 기존 Git 로그인 정보만 사용합니다."):return
        self.set_busy(True);self.host.dev_inference=True;self.host.send_button.configure(state="disabled")
        self.host.status.set("GitHub 연결 또는 CI 조회 중…")
        def work():
            current=workspace
            try:
                if mode=="github_connect":
                    if not current:current=prepare_workspace(self.root)
                    try:answer=current.check_connection()
                    except Exception:
                        answer="공개 GitHub 소스 수신 성공. 푸시 모의 검사 실패: Git for Windows의 GitHub 로그인/권한 또는 네트워크를 확인하세요. 원격 변경 없음."
                else:answer=ci_status(sha)
            except Exception:answer="GitHub 조회 실패: 네트워크, Git 설치 및 호출 한도를 확인하세요. 성공으로 간주하지 않습니다."
            self.host.shared.append_tool_exchange(prompt,answer)
            return current,answer
        def done(result,err):
            self.host.dev_inference=False;self.host.send_button.configure(state="normal");self.set_busy(False)
            if err:self.host.status.set("GitHub 조회 실패");return
            current,answer=result
            if current and current is not self.workspace:
                self.workspace=current;self.compare_url=None;self.set_busy(False);self.show_source()
            if self.host.draft.get("1.0","end").strip()==prompt:self.host.draft.delete("1.0","end")
            self.state.set(answer[:1000]);self.host.status.set("GitHub 결과를 대화에 표시했습니다.");self.host.open_page(self.host.chat_tab)
        self.host.run(work,done)
    def pushed(self,result,err):
        if err:
            self.state.set("작업 실패: "+err+"\n작업 폴더는 보관됩니다. Git 로그인/작성자 설정 및 변경 내용을 확인하세요.")
        else:
            self.compare_url=result;self.state.set("GitHub 동기화 완료 · 자동 병합되지 않음 · CI 확인 필요")
            self.host.shared.append_tool_exchange("승인한 변경 GitHub 동기화","GitHub 전용 브랜치 푸시 완료. CI 테스트 통과 여부는 아직 확인하지 않았습니다.\n커밋: "+self.workspace.committed+"\n"+result+"\n채팅에서 /github 상태 를 입력해 실제 테스트 결과를 확인하세요.")
        self.set_busy(False)
