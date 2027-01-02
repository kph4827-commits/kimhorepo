import unittest,threading
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch,Mock
from kimho_pc import intent,commands
from kimho_pc.quality import goals_for
from kimho_pc.chat_development import Draft
from kimho_pc.research import Research,pick_target
from kimho_pc.web_app import BrowserApp,RequestError

class CommandCenter(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def app(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        app.ensure_runtime=Mock(return_value=1)
        return app
    def test_match(self):
        for text,count in (("연속개선",3),("/연속개선 7회",7),("연속 개선 전체 실행해줘",17),("채팅 연속개선",4),("영상 연속개선",4),("연속개선: 채팅 답변 개선; 영상 화질 개선",2)):
            kind,goal=intent.command(text,"auto",[])
            self.assertEqual(kind,"develop",text)
            plans=goals_for(goal)
            self.assertEqual(len(plans),count)
            for task,plan in plans:pick_target(Path(__file__).resolve().parents[2],plan)
        for text in ("연속개선 시작하지마","연속 개선 가능해?","연속개선: 채팅 개선하지마","연속개선 설명해줘"):
            self.assertEqual(intent.command(text,"auto",[])[0],"chat",text)
        for text in ("연속개선 0회","연속개선 18개"):
            self.assertEqual(intent.command(text,"auto",[])[0],"selection_error")
    def test_chat_pause_and_resume(self):
        app=self.app();started=threading.Event();finish=threading.Event();seen=[]
        def draft(root,plan,task,*a,**kw):
            seen.append(task)
            if len(seen)==1:
                started.set();finish.wait(4)
            return Draft(Research(()),already_applied=True)
        with patch("kimho_pc.web_app.make_draft",side_effect=draft):
            app.action(dict(action="chat",prompt="연속개선 시작",offline=True))
            self.assertTrue(started.wait(4))
            app.action(dict(action="chat",prompt="연속개선 상태"))
            self.assertIn("처리 0/3건",app.shared.snapshot()[-1]["content"])
            with self.assertRaises(RequestError):app.action(dict(action="chat",prompt="연속개선 5개"))
            app.action(dict(action="chat",prompt="멈춰"))
            finish.set();app.worker.join(5)
            self.assertEqual(len(seen),1)
            other=self.app()
            other.action(dict(action="chat",prompt="연속개선 상태"))
            self.assertIn("처리 1/3건",other.shared.snapshot()[-1]["content"])
            other.action(dict(action="chat",prompt="연속개선 재개"))
            other.worker.join(5)
            self.assertTrue(other.batch_offline)
            self.assertEqual(len(set(seen)),3)
            self.assertEqual(len(seen),3)
            self.assertEqual(other.remaining,[])
            other.action(dict(action="chat",prompt="연속개선 상태"))
            self.assertIn("처리 3/3건",other.shared.snapshot()[-1]["content"])
            other.ensure_runtime.assert_not_called()
    def test_retry_only_failed(self):
        app=self.app();seen=[]
        def draft(root,plan,task,*a,**kw):
            seen.append(task)
            if len(seen)==2:raise ValueError("failure")
            return Draft(Research(()),already_applied=True)
        with patch("kimho_pc.web_app.make_draft",side_effect=draft):
            app.action(dict(action="chat",prompt="연속개선",offline=True))
            app.worker.join(4)
            self.assertEqual(app.failed_goals,[seen[1]])
            other=self.app()
            other.action(dict(action="chat",prompt="실패만 재시도"))
            other.worker.join(4)
            self.assertEqual(seen[3:],[seen[1]])
            self.assertFalse(other.failed_goals)
            self.assertTrue(other.batch_offline)
    def test_reviewed_retry(self):
        from kimho_pc import maintenance,batch_state
        goals=list(maintenance.REVIEWED)
        batch_state.write(self.root,[],goals,True,completed=len(goals))
        app=self.app()
        w=Mock(root=Path(__file__).resolve().parents[2],base="a"*64,notice="")
        with patch("kimho_pc.outbox.BatchSource",return_value=Mock(return_value=w)):
            app.action(dict(action="chat",prompt="실패만 재시도"))
            app.worker.join(6)
        self.assertEqual(len(app.run_rows),12)
        self.assertEqual({r["status"] for r in app.run_rows},{"반영됨"})
        app.ensure_runtime.assert_not_called()
    def test_failure_backup(self):
        from kimho_pc import batch_state
        app=self.app()
        app.remaining=["test"]
        note=batch_state.failure(ValueError("ghp_secret timed out"))
        app.finish_item(["error"],"test",Mock(relative="a.py"),"실패",note)
        (self.root/"last-run.json").unlink()
        row=self.app().run_rows[0]
        self.assertTrue(row["time"])
        self.assertIn("timed out",row["note"])
        self.assertNotIn("secret",row["note"])
    def test_tab_queue(self):
        app=self.app();event=threading.Event()
        app.model_chat=lambda b,p:{"choices":[{"message":{"content":"테스트 답변"}}]}
        app.run("작업",lambda:event.wait(4))
        for key in ("a"*16,"b"*16):
            app.action(dict(action="tab-new",tab=key))
            app.action(dict(action="tab-chat",tab=key,prompt=key,offline=True))
        self.assertEqual(len(app.tab_queue),2)
        with self.assertRaises(RequestError):app.action(dict(action="tab-close",tab=key))
        event.set()
        for _ in range(3):app.worker.join(3)
        self.assertFalse(app.busy)
        self.assertFalse(app.shared.snapshot())
        for key,tab in app.state()["tabs"].items():
            self.assertEqual(tab["history"][0]["content"],key)
    def test_parallel_side_tab(self):
        app=self.app();event=threading.Event();reply=threading.Event()
        app.model_chat=lambda b,p:{"choices":[{"message":{"content":"추가 답변"}}]}
        app.runtime.active_slots=2;app.runtime.port=1011
        app.runtime.is_alive=Mock(return_value=True)
        app.run("작업",lambda:event.wait(6),"첫 대화")
        try:
            key="e"*16
            app.action(dict(action="tab-new",tab=key))
            app.action(dict(action="tab-chat",tab=key,prompt="다른 탭",offline=True))
            for _ in range(100):
                if not app.state()["tabs"][key]["pending"]:break
                reply.wait(.02)
            self.assertEqual(app.state()["tabs"][key]["history"][0]["content"],"다른 탭")
            self.assertTrue(app.busy)
            app.action(dict(action="stop-work"))
            self.assertTrue(app.stopping)
        finally:event.set();app.worker.join(5)
    def test_instance_sync(self):
        import time,json,os
        folder=self.root/"sessions";folder.mkdir()
        (folder/"12345678.json").write_text(json.dumps(dict(at=time.time(),busy=True)))
        app=BrowserApp(self.root,session=True);self.addCleanup(app.close)
        self.assertNotEqual(app.batch_root,self.root)
        self.assertTrue(app.state()["auto_sync"])
        self.assertTrue(app.state()["watch"])
        self.assertTrue(app.peers[0]["busy"])
        tmp=self.root/("cpu."+"a"*32+".tmp")
        tmp.touch();os.utime(tmp,(1,1))
        keep=self.root/"user.tmp";keep.touch();os.utime(keep,(1,1))
        app.tick_local();self.assertFalse(tmp.exists());self.assertTrue(keep.exists())
    def test_new_phrases(self):
        for prompt,expected in [("실패했던 작업들만 다시 실행해줘","retry"),("왜 실패했어?","failures"),("오류 메세지 좀 보여줘","failures"),("깃허브 빌드 결과 알려줘","github_status"),("로컬에서 만든 소스 깃허브에 합쳐서 올려줘","publish_queue"),("로컬에서 만든 파일 병합하지 마","chat")]:
            self.assertEqual(intent.command(prompt,"auto",[])[0],expected)
    def test_caption_limits(self):
        from video_engine.duel_movie import validate_captions
        cue=dict(start=0,end=1000,text="한글")
        data=dict(style="yellow",cues=[cue])
        self.assertEqual(validate_captions(data,2),data)
        for value in [dict(end=2100),dict(start=999),dict(text=" "),dict(start=True)]:
            with self.assertRaises(ValueError):validate_captions(dict(style="white",cues=[cue,dict(cue,start=1000,end=2000)|value]),2)
    def test_help(self):
        app=self.app()
        app.action(dict(action="chat",prompt="/help"))
        self.assertIn("연속개선 멈춰",app.shared.snapshot()[-1]["content"])
        self.assertEqual(app.state()["commands"],commands.CATALOG)
        app.ensure_runtime.assert_not_called()

    def test_live_order(self):
        app=self.app();started=threading.Event();finish=threading.Event();seen=[]
        def send(text):app.action(dict(action="chat",prompt=text,offline=True))
        def draft(root,plan,task,*a,**kw):
            seen.append(task)
            if len(seen)==1:
                started.set();finish.wait(10)
            return Draft(Research(()),already_applied=True)
        with patch("kimho_pc.web_app.make_draft",side_effect=draft):
            send("연속개선 시작")
            self.assertTrue(started.wait(5))
            try:
                first,second,third=app.remaining
                send("작업 추가: 영상 화질 개선; 채팅 답변 개선")
                send("작업 추가: 영상 화질 개선")
                send("대기 4번 먼저")
                send("대기 3번 제외")
                send("작업 목록")
                self.assertIn("2번 대기 · 영상 화질 개선",app.shared.snapshot()[-1]["content"])
                expected=[first,"영상 화질 개선",third,"채팅 답변 개선"]
                self.assertEqual(app.remaining,expected)
                for command in ("대기 1번 제외","대기 7번 먼저","작업 추가: 채팅 개선하지마","작업 추가: 채팅 개선?","작업 추가: "+";".join("영상 개선"+str(i) for i in range(49))):
                    with self.assertRaises(RequestError):send(command)
                with patch("kimho_pc.web_app.batch_state.write",side_effect=OSError()):
                    with self.assertRaises(RequestError):send("대기 3번 먼저")
                self.assertEqual(expected,app.remaining)
            finally:finish.set();app.worker.join(5)
            self.assertEqual(seen,expected)
            self.assertFalse(app.local_rules.exists())
            send("최근 결과")
            self.assertIn("영상 화질 개선",app.shared.snapshot()[-1]["content"])
            self.assertEqual(app.batch_counts["completed"],4)

    def test_paused_edit_restart(self):
        app=self.app()
        app.remaining=["채팅 인식 개선","영상 화질 개선"]
        app.batch_counts["completed"]=2
        app.batch_offline=True
        app.action(dict(action="chat",prompt="대기 4번 먼저"))
        app.action(dict(action="chat",prompt="작업 추가: 채팅 답변 개선"))
        other=self.app()
        self.assertEqual(other.remaining,["영상 화질 개선","채팅 인식 개선","채팅 답변 개선"])
        self.assertEqual(other.batch_counts["completed"],2)
        self.assertTrue(other.batch_offline)
        self.assertFalse(other.busy)
        self.assertEqual(commands.parse("채팅창에 할수있는 명령 기능 기타 등등 연속개선"),commands.parse("채팅 연속개선"))
        self.assertIsNone(commands.control("대기 3번 제외하지마"))

    def test_completed_report_restored_and_cleared(self):
        app=self.app()
        with patch("kimho_pc.web_app.make_draft",return_value=Draft(Research(()),already_applied=True)):
            app.action(dict(action="chat",prompt="연속개선 시작",offline=True))
            app.worker.join(5)
        self.assertFalse((self.root/"unfinished.json").exists())
        other=self.app()
        self.assertEqual(other.state()["completed"],3)
        self.assertEqual(other.state()["run_rows"],app.state()["run_rows"])
        self.assertEqual(other.batch,app.batch)
        other.action(dict(action="clear-batch",confirmed=True))
        third=self.app()
        self.assertEqual(third.state()["completed"],0)
        self.assertFalse(third.state()["run_rows"])
