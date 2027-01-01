import io,json,zipfile,unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from kimho_pc import intent,batch_state,outbox
from kimho_pc.devtools import Workspace
from kimho_pc.web_app import BrowserApp
from kimho_pc.quality import goals_for
from kimho_pc.chat_development import Draft
from kimho_pc.research import Research

class BulkTests(unittest.TestCase):
    def test_korean(self):
        for mode in ("auto","chat","develop"):
            kind,goal=intent.command("그리고 대용량 기능개선 시작해줘",mode,[])
            self.assertEqual(kind,"develop")
            self.assertEqual(len(set((p.relative,p.preferred) for _,p in goals_for(goal))),14)
        self.assertEqual(intent.command("대용량 기능개선 하지 마","auto",[])[0],"chat")
    def test_limits(self):
        with self.assertRaises(ValueError):goals_for("영상"+"가"*499)
        with self.assertRaises(ValueError):goals_for("\n".join("영상 "+str(i)+"가"*300 for i in range(50)))
        with self.assertRaisesRegex(ValueError,"2, 4"):goals_for("영상\n???\n채팅\n???2")
    def test_50_records(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            items=["스토리 시간 오류 검사 "+str(i)+"가"*205 for i in range(50)]
            batch_state.write(root,items,[],True)
            self.assertEqual(batch_state.load(root)[0],items)
            app=BrowserApp(root)
            def make(*args,**kw):
                index=items.index(args[2]);key="20270101-"+str(index).zfill(8)
                repo=root/"dev-worktrees"/key
                path=repo/"video_engine/storyboard.py";path.parent.mkdir(parents=True)
                path.write_bytes(b"def shot_at(t):\n    return t\n")
                return Draft(Research(()),Workspace(repo,"kimho-pc-improve/"+key,"a"*64),("video_engine/storyboard.py",1,2),"def shot_at(t):\n    return max("+str(index)+",t)",True)
            try:
                with patch.object(app.runtime,"is_alive",return_value=True),patch.object(app.runtime,"healthy",return_value=True),patch("kimho_pc.web_app.make_draft",side_effect=make),patch("kimho_pc.outbox.upload") as push:
                    app.action(dict(action="chat",mode="develop",prompt="\n".join(items),offline=True))
                    app.worker.join(90)
                    self.assertFalse(app.busy);self.assertIsNone(app.error)
                    self.assertEqual(len(app.saved_changes),50,app.failed_goals[:1])
                    push.assert_not_called()
                self.assertFalse((root/"unfinished.json").exists())
                with zipfile.ZipFile(io.BytesIO(outbox.backup_all(root))) as z:
                    self.assertIsNone(z.testzip());self.assertEqual(len(z.namelist()),101)
                    self.assertEqual(len(json.loads(z.read("index.json"))),50)
                    self.assertTrue(all("record.json" not in x for x in z.namelist()))
            finally:app.close()
