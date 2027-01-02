from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,Mock
from unittest import TestCase
import shutil
from kimho_pc import intent,maintenance,team,batch_state
from kimho_pc.web_app import BrowserApp
from kimho_pc.devtools import Workspace
from kimho_pc.quality import goals_for
from kimho_pc.inference import TransportError

class SelfTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.app=BrowserApp(self.root);self.addCleanup(self.app.close)
    def send(self,text):
        self.app.action(dict(action="chat",prompt=text,offline=True))
        self.app.worker.join(8)
        self.assertFalse(self.app.busy)
        self.assertIsNone(self.app.error)
    def source(self,root):
        key="20270102-"+str(len(list(self.root.glob("dev-worktrees/*")))).zfill(8)
        w=root/"dev-worktrees"/key
        (w/"kimho_pc").mkdir(parents=True)
        for f in ("quality.py","phrasing.py","web_app.py"):
            shutil.copyfile(Path(__file__).resolve().parents[1]/f,w/"kimho_pc"/f)
        return Workspace(w,"kimho-pc-improve/"+key,"a"*64)
    def test_run(self):
        with patch("kimho_pc.outbox.BatchSource",return_value=self.source),patch.object(self.app,"ensure_runtime") as boot,patch.object(self.app,"integrate") as push:
            self.send("자체 기능개선 실행")
            self.assertIn("실패 0건",self.app.status,self.app.shared.snapshot())
            old=[x["id"] for x in self.app.saved_changes]
            self.send("자체 기능개선 실행")
            self.assertEqual(old,[x["id"] for x in self.app.saved_changes])
            self.assertIn("중복 3건",self.app.status)
            boot.assert_not_called();push.assert_not_called()
    def test_switches(self):
        self.send("자체 기능개선 꺼줘")
        self.assertFalse(self.app.auto_develop)
        self.send("/인식 자체 기능개선 활성화조치")
        self.assertFalse(self.app.auto_develop)
        self.send("자체 기능개선 활성화조치")
        self.assertTrue(self.app.auto_develop)
        self.assertFalse(self.app.sync_flag.exists())
        self.assertFalse((self.root/"review-before-save.enabled").exists())
        self.send("자체 기능개선 상태?")
        self.assertIn("켜짐",self.app.status)
    def test_combined_request(self):
        text="""1.자동적으로 푸쉬시 병합오류가안나게 전체를 수정해서라도 하는부분
2.채팅 인식 및 AI엔진 가동률을 최대치로올려줘
3.푸쉬할때 GITHUB 에있는소스가안맞으면 전체를 수정해서 마출수있도록
4.그리고 전반적으로 간소화 및 기능개선 적용
5.채팅인식기능 고도화
6.자체 기능개선 활성화조치"""
        self.send("자체 기능개선 비활성화")
        self.send("/인식 "+text)
        self.assertFalse(self.app.auto_develop)
        kind,goals=intent.command(text,"auto",[])
        self.assertEqual(kind,"develop")
        self.assertEqual(len(goals_for(goals)),4)
        with patch.object(self.app,"run") as run:
            self.app.action(dict(action="chat",prompt=text,offline=True))
            self.assertTrue(self.app.auto_develop);run.assert_called_once()
        self.assertEqual(intent.command("자체 기능개선 활성화할 수 있어?","auto",[])[0],"chat")
    def test_counters(self):
        app=self.app
        def recover(**kw):
            app.restarts+=1
            return 9999
        with patch.object(app,"ensure_runtime",side_effect=recover):
            self.assertEqual(app.infer(Mock(side_effect=[TransportError("drop"),"ok"]),{},1200),"ok")
            with self.assertRaises(TransportError):app.infer(Mock(side_effect=TransportError("down")),{},1200)
        self.assertIn("1/2",app.health_summary())
        self.assertIn("복구 성공 1회",app.health_summary())
    def test_named_merge(self):
        a="def f():return draw(size=10, color='red')\n"
        b="def f():return draw(speed=2, color='blue', size=10)\n"
        self.assertEqual(team.combine(b,a,a.replace("10","12")),b.replace("10","12"))
        with self.assertRaises(team.Conflict):team.combine(b.replace("10","15"),a,a.replace("10","12"))
    def test_resumed_integrity(self):
        r=dict(id="1",file="kimho_pc/quality.py",base="a"*64,diff="ok",automatic=True)
        batch_state.write(self.root,["채팅"],[],False,tickets={"1":team.fingerprint(r)})
        tickets={}
        batch_state.load(self.root,tickets=tickets)
        with patch("kimho_pc.outbox.pending",return_value=[r]):
            self.assertEqual(team.resumed_rows(self.root,tickets),[r])
            r["diff"]="changed"
            with self.assertRaises(team.Conflict):team.resumed_rows(self.root,tickets)
