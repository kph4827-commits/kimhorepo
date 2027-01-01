import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile
from kimho_pc.quality import recent,goals_for,guidance
from kimho_pc.web_app import BrowserApp,RequestError
from kimho_pc.devtools import Workspace
from kimho_pc.chat_development import Draft
from kimho_pc.research import Research

class QualityTests(unittest.TestCase):
    def test_context(self):
        hist=[{"role":role,"content":str(i)} for i in range(10) for role in ("user","assistant")]
        self.assertEqual(recent(hist),hist[-12:])
        self.assertIn("예시",guidance("오류","detail"))
        self.assertIn("세 문장",guidance("안녕","short"))
    def test_scope(self):
        self.assertEqual(len(goals_for("스토리 시간 검증\n채팅 답변 개선")),2)
        self.assertEqual(len(goals_for("채팅;영상;스토리;화면;위키;검색")),6)
        self.assertEqual(len(goals_for("채팅;채팅")),1)
        self.assertEqual(len(goals_for(";".join("영상 "+str(i) for i in range(10)))),10)
        self.assertEqual(len(goals_for(";".join("영상 "+str(i) for i in range(50)))),50)
        with self.assertRaises(ValueError):goals_for(";".join("영상 "+str(i) for i in range(51)))
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=BrowserApp(tmp);app.auto_develop=False;app.runtime.is_alive=Mock(return_value=True);app.runtime.healthy=Mock(return_value=True)
            def draft(*args,**kwargs):
                task=args[2];root=Path(tmp)/task
                path=root/"video_engine/storyboard.py";path.parent.mkdir(parents=True)
                path.write_text("def test():\n    return 1\n")
                return Draft(Research(()),Workspace(root,task,"a"*64),("video_engine/storyboard.py",1,2),"def test():\n    return 2",True)
            with patch("kimho_pc.web_app.make_draft",side_effect=draft):
                app.action({"action":"chat","mode":"develop","prompt":"스토리 시간\n스토리 검증","consent":True})
                app.worker.join(5)
            self.assertEqual(app.state()["waiting"],1)
            token=app.approval
            app.action({"action":"discard"})
            self.assertEqual(app.preview["goal"],"스토리 검증")
            with self.assertRaises(RequestError):app.publish(token)
            app.action({"action":"discard"})
            self.assertIsNone(app.preview)
            app.close()
