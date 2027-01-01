import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from kimho_pc import review_cache as cache
from kimho_pc.devtools import Workspace,automatic_candidate
from kimho_pc.chat_development import Draft
from kimho_pc.research import Research
from kimho_pc.web_app import BrowserApp,RequestError
from kimho_pc.quality import recent,repeated_answer,guidance
from kimho_pc.shared import SharedChat

class Recovery(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def checkpoint(self,n):
        key="20270101-"+str(n).zfill(8)
        work=self.root/"dev-worktrees"/key;w=Workspace(work,"kimho-pc-improve/"+key,"a"*64)
        rel="video_engine/storyboard.py";path=work/rel;path.parent.mkdir(parents=True)
        path.write_bytes(b"def shot_at(t):\n    return t\n")
        replacement="def shot_at(t):\n    return max(0, t)"
        edit=automatic_candidate(work,rel,1,2,replacement)
        cache.remember(self.root,Draft(Research(()),w,(rel,1,2),replacement,True),edit,"스토리 시간 "+str(n))
        return path
    def test_restart_and_stale_approval(self):
        self.checkpoint(1);self.checkpoint(2)
        app=BrowserApp(self.root);old=app.approval;self.assertIsNotNone(old,app.status);app.close()
        app=BrowserApp(self.root);self.addCleanup(app.close)
        self.assertNotEqual(old,app.approval)
        self.assertEqual(len(app.queue),1)
        with self.assertRaises(RequestError):app.publish(old)
        app.action({"action":"discard"})
        self.assertEqual(app.preview["goal"],"스토리 시간 2")
        app.action({"action":"publish","confirmed":True,"local":True,"approval":app.approval})
        app.worker.join(5)
        self.assertEqual(len(app.saved_changes),1)
        self.assertEqual(cache.restore(self.root),([],0))
    def test_changed_original(self):
        self.checkpoint(1).write_bytes(b"def shot_at(t):\n    return t+2\n")
        self.assertEqual(cache.restore(self.root),([],1))
    def test_retry_scope(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        app.auto_develop=False
        with patch.object(app,"ensure_runtime",side_effect=RuntimeError("forced")):
            app.action(dict(action="chat",prompt="채팅 응대",mode="develop",offline=True,download=True,consent=True,style="detail"))
            app.worker.join(5)
        retry=app.error["retry"]
        self.assertTrue(retry["offline"]);self.assertEqual(retry["mode"],"develop")
        self.assertNotIn("consent",retry);self.assertNotIn("download",retry)
    def test_utf8_tail(self):
        messages=recent([dict(role="user",content="앞"+"본문"*600+"마지막 정정"),dict(role="assistant",content="답")])
        self.assertTrue(messages[0]["content"].endswith("마지막 정정"))
        self.assertIn("모델 삭제",guidance("WinError 183","normal"))
    def test_routing(self):
        from kimho_pc.research import plan_for
        self.assertEqual(plan_for("웹브라우징해서 영상 보간 개선").relative,"video_engine/interpolation.py")
        self.assertEqual(plan_for("웹검색 자료 중복 줄이기").relative,"kimho_pc/research.py")
    def test_answer_retry(self):
        bad="동일한 문장을 여러 번 계속 반복하고 있습니다. "*4
        self.assertTrue(repeated_answer(bad));self.assertFalse(repeated_answer("```"+bad+"```"))
        relay=Mock(side_effect=[{"choices":[{"message":{"content":s}}]} for s in (bad,"정상 답변")])
        chat=SharedChat(relay);chat.request({"messages":[dict(role="user",content="안녕")]},1)
        self.assertEqual(len(chat.snapshot()),2)
        self.assertEqual(chat.snapshot()[-1]["content"],"정상 답변")
    def test_batch_single_fetch(self):
        from kimho_pc import outbox
        first=Workspace(self.root,"a","1"*64);second=Workspace(self.root,"b","1"*64)
        batch=outbox.BatchSource(False)
        with patch.object(outbox,"prepare",return_value=first) as fetch,patch.object(outbox,"managed_repo",return_value=self.root),patch.object(outbox,"workspace_from_base",return_value=second):
            self.assertIs(batch(self.root),first)
            self.assertIs(batch(self.root),second)
            self.assertEqual(fetch.call_count,1)
            second.base="2"*64
            with self.assertRaises(ValueError):batch(self.root)
    def test_opencv_target(self):
        from kimho_pc.library_refs import augment
        def read(_):return b'<div class="memitem"><td class="memname">void cv::remap</td><p>This function transforms image coordinates using the supplied maps.</p></div>'
        result=augment(Research(()),"영상 보간 경계값","import cv2","cv2.remap()",read)
        self.assertIn("cv2.remap",[x.title for x in result.sources])
    def test_equivalent_root(self):
        self.checkpoint(1)
        child=self.root/"child";child.mkdir()
        recovered,errors=cache.restore(child/"..")
        self.assertEqual(errors,0)
        self.assertEqual(len(recovered),1)
