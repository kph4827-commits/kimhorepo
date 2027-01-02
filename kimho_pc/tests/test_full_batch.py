import unittest, tempfile
from pathlib import Path
from unittest.mock import Mock
from urllib.error import URLError
from kimho_pc import commands,quality,inference,github_sync,research
from kimho_pc.web_app import BrowserApp
from kimho_pc.merge_text import disjoint
from kimho_pc.conversations import ConversationStore
from kimho_android.bridge.server import RenderQueue

class BatchChecks(unittest.TestCase):
    def test_chat(self):
        self.assertIn("강제 푸시",quality.guidance("병합 오류","short"))
        self.assertEqual(commands.parse("연속개션 전체"),commands.parse("연속개선 전체"))
        self.assertIsNone(commands.parse("연속개션 전체 하지마"))
        correction="정정 "+"가"*400+"최종값"
        history=[dict(role="user",content=correction),dict(role="assistant",content="ok")]
        recent=quality.recent(history,300)
        self.assertTrue(recent[0]["content"].endswith("최종값"))
        self.assertLessEqual(sum(len(m["content"].encode()) for m in recent),300)
        with self.assertRaisesRegex(ValueError,"빈 메시지"):
            inference.local_chat({"messages":[dict(role="user",content=" \u200b ")]},1234)
    def test_engine(self):
        with tempfile.TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                app.runtime.healthy=Mock(side_effect=TimeoutError())
                app.runtime.is_alive=Mock(return_value=True)
                self.assertFalse(app.responsive())
                for value,expected in ((-1,0),(102,100),(float("nan"),None)):
                    app.progress=value
                    self.assertEqual(app.state()["progress"],expected)
                app.download_progress("AI 모델",0,0)
                self.assertIsNone(app.progress)
                self.assertNotIn("준비 완료",app.status)
            finally:app.close()
    def test_git(self):
        self.assertEqual(disjoint("x\na\n","a\n","b\n"),"x\nb\n")
        self.assertIsNone(disjoint("x\na\n","a\n","y\na\n"))
        self.assertIsNone(disjoint("x\n","a\n","y\n"))
        with self.assertRaisesRegex(TimeoutError,"시간 초과"):
            github_sync.ci_status("a"*40,Mock(side_effect=URLError(TimeoutError())))
    def test_sources(self):
        def wiki(*args):
            return [research.Source("a","b","https://example.org/"+s,"wiki") for s in ("one","one","two")]
        self.assertEqual(len(research.research("test",wiki=wiki).sources),2)
    def test_records(self):
        with tempfile.TemporaryDirectory() as d:
            db=ConversationStore(Path(d)/"c.db")
            db.save([dict(role=r,content=s) for s in ("\u200b","두번째") for r in ("user","assistant")])
            self.assertEqual(db.list()[0][1],"두번째")
            q=RenderQueue(Path(d))
            try:
                q.jobs["id"]={"state":"failed"}
                self.assertTrue(q.status("id")["finished"])
                self.assertFalse(q.status("id")["ready"])
                self.assertNotIn("ready",q.jobs["id"])
            finally:q.close()
