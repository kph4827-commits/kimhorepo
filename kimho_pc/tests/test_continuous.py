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
    def test_help(self):
        app=self.app()
        app.action(dict(action="chat",prompt="/help"))
        self.assertIn("연속개선 멈춰",app.shared.snapshot()[-1]["content"])
        self.assertEqual(app.state()["commands"],commands.CATALOG)
        app.ensure_runtime.assert_not_called()
