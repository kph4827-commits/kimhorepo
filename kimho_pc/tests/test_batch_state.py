import json,threading,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from kimho_pc import batch_state,outbox
from kimho_pc.web_app import BrowserApp,RequestError
from kimho_pc.shared import SharedChat

class BatchTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def app(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        app.ensure_runtime=Mock(return_value=1);app.runtime.is_alive=Mock(return_value=True)
        return app
    def test_pause_restart_resume(self):
        app=self.app();started=threading.Event();finish=threading.Event();calls=[]
        def draft(root,plan,goal,*_,**kw):
            calls.append(goal);started.set();finish.wait(4);raise RuntimeError("test")
        with patch("kimho_pc.web_app.make_draft",side_effect=draft):
            app.action(dict(action="chat",mode="develop",prompt="스토리 1\n영상 2\n카메라 3",offline=True,download=True))
            self.assertTrue(started.wait(3));app.action(dict(action="pause-batch"));finish.set();app.worker.join(4)
            self.assertEqual(calls,["스토리 1"])
            self.assertEqual(app.state()["remaining"],["영상 2","카메라 3"])
            other=self.app()
            self.assertTrue(other.batch_offline)
            self.assertEqual(other.failed_goals,["스토리 1"])
            with self.assertRaises(RequestError):other.action(dict(action="chat",mode="develop",offline=True,download=True,prompt="영상 4"))
            other.action(dict(action="chat",mode="develop",prompt="영상 2\n카메라 3",offline=True,download=True))
            other.worker.join(4)
            self.assertEqual(calls,["스토리 1","영상 2","카메라 3"])
            self.assertEqual(batch_state.load(self.root),([],calls,True))
            with self.assertRaises(RequestError):other.action(dict(action="clear-batch"))
            other.action(dict(action="clear-batch",confirmed=True))
            self.assertFalse((self.root/"unfinished.json").exists())
    def test_reconsent(self):
        batch_state.write(self.root,["영상 2"],[],False)
        app=self.app();app.auto_develop=False
        with self.assertRaises(RequestError) as err:app.action(dict(action="chat",mode="develop",prompt="영상 2"))
        self.assertEqual(err.exception.extra["consent"],"public")
        app.ensure_runtime.assert_not_called()
    def test_corrupt(self):
        for value in ("{","null",'{"remaining":["x"],"failed":[],"offline":"false"}'):
            (self.root/"unfinished.json").write_text(value)
            self.assertEqual(batch_state.load(self.root),([],[],False))
    def test_failed_upload_history(self):
        key="20270101-12345678";folder=outbox.path_for(self.root,key);folder.mkdir(parents=True)
        row=dict(state="patch",id=key,file="kimho_pc/quality.py",base="b"*64,diff="ok")
        outbox.persist(folder,row)
        app=self.app()
        with patch("kimho_pc.team.send",side_effect=RuntimeError("unable to connect")):
            app.integrate([row])
        self.assertEqual(outbox.pending(self.root)[0]["attempts"],1)
        row.update(state="sent",sha="a"*64);outbox.persist(folder,row)
        self.assertEqual(outbox.sent_history(self.root)[0]["sha"],row["sha"])
        self.assertFalse(outbox.pending(self.root))
    def test_echo_and_web_sources(self):
        same="테스트 답변 A "*10
        relay=Mock(side_effect=[{"choices":[{"message":{"content":x}}]} for x in (same,"새 설명")])
        chat=SharedChat(relay);chat.append_tool_exchange("앞 질문",same.strip())
        chat.request(dict(messages=[dict(role="user",content="예시도 보여줘")]),1,reference="웹 자료",sources=["위키백과: 참고"])
        self.assertIn("새 설명",chat.snapshot()[-1]["content"])
        self.assertIn("최신 질문",relay.call_args.args[0]["messages"][-1]["content"])
