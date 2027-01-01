from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest,shutil
from kimho_pc.web_app import BrowserApp,RequestError
from kimho_pc.devtools import Workspace
from kimho_pc.intent import command,DEFAULT,CHAT

class AutoDev(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def source(self,root):
        key="20270101-"+str(len(list(self.root.glob("dev-worktrees/*")))).zfill(8)
        work=self.root/"dev-worktrees"/key
        (work/"kimho_pc").mkdir(parents=True)
        (work/"kimho_pc/quality.py").write_bytes(b"def guidance(prompt,style):\n    text = str(prompt) + style\n    return text\n")
        return Workspace(work,"kimho-pc-improve/"+key,"a"*64)
    def test_local_automatic_without_push_or_model(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        with patch("kimho_pc.outbox.BatchSource",return_value=self.source),patch("kimho_pc.outbox.upload") as push,patch.object(app,"ensure_runtime") as engine:
            for mode in ("chat","auto","develop"):
                app.action(dict(action="chat",mode=mode,prompt="채팅 기능개선좀 해줘",offline=True))
                app.worker.join(5)
                self.assertEqual(len(app.saved_changes),1,app.shared.snapshot())
                self.assertIsNone(app.preview)
                self.assertTrue(app.shared.direct_answers)
                self.assertTrue(app.saved_changes[0]["automatic"])
            self.assertIn("중복 1건",app.status);push.assert_not_called();engine.assert_not_called()
    def test_public_keyword_consent_scope(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        with patch.object(app,"run") as run:
            app.action(dict(action="chat",prompt="채팅 기능개선좀 해줘"))
            run.assert_called_once()
            with self.assertRaises(RequestError):app.action(dict(action="chat",mode="web",prompt="my private query"))
            with self.assertRaises(RequestError):app.action(dict(action="sync",id="test"))
        app.action(dict(action="auto-develop",enabled=False))
        other=BrowserApp(self.root);self.addCleanup(other.close)
        self.assertFalse(other.auto_develop)
        with self.assertRaises(RequestError):other.action(dict(action="chat",prompt="채팅 기능개선좀 해줘"))
    def test_plan(self):
        self.assertEqual(command("기능개선 계속 실행","develop",[]),("develop",DEFAULT))
        self.assertEqual(command("채팅답변 품질 향상","develop",[]),("develop",CHAT))
