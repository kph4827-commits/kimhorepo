import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
from kimho_pc import intent,maintenance,quality,team
from kimho_pc.web_app import BrowserApp

class Adaptive(unittest.TestCase):
    def test_mixed_request(self):
        text="""푸시 전에 병합 오류를 자동으로 수정해 주세요.
AI 엔진 및 채팅 인식 성능을 극대화하세요.
3.GitHub 소스가 일치하지 않으면 병합 절차를 수정할 수 있습니다.
4.그리고 전반적으로 단순화와 기능 개선이 적용됩니다.
5.채팅 인식 기능의 고도화
6.기능 자체 개선을 활성화하기 위한 조치
7.화면 UI 변경을 적용하세요"""
        kind,goals=intent.command(text,"auto",[])
        self.assertEqual(kind,"develop")
        self.assertTrue(maintenance.activates(text))
        self.assertEqual(len(quality.goals_for(goals)),5)
        for suffix in (" 실행하지 마"," 방법 알려줘","?"):
            self.assertEqual(intent.command(text+suffix,"auto",[])[0],"chat")
        self.assertEqual(intent.command("/인식 "+text,"auto",[])[0],"inspect")
        self.assertEqual(intent.command("기능 자체 개선을 활성화하기 위한 조치","auto",[])[0],"self_on")
        self.assertEqual(intent.command("자체 기능개선 끄기","auto",[])[0],"self_off")
    def test_threads(self):
        from kimho_pc.runtime import LocalRuntime
        for cpus in (1,8,24,64,128):
            with patch.object(LocalRuntime,"available_cpus",return_value=cpus):
                self.assertEqual(LocalRuntime.worker_threads(),cpus)
                self.assertEqual(LocalRuntime.worker_threads(50),max(1,cpus//2))
    def test_reordered_dictionary(self):
        old="def f(): return {'a': 10, 'b': 20}\n"
        live="def f(): return {'extra': 5, 'b': 25, 'a': 10}\n"
        self.assertEqual(team.combine(live,old,old.replace("10","12")),live.replace("10","12"))
        with self.assertRaises(team.Conflict):team.combine(live,old,old.replace("20","21"))
        with self.assertRaises(team.Conflict):team.combine(live.replace("'extra'","'a'"),old,old.replace("10","12"))
    def test_engine_and_settings(self):
        with TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                self.assertTrue(app.state()["automatic_repair"])
                app.action(dict(action="automatic-repair",enabled=False))
                self.assertFalse(app.state()["automatic_repair"])
                self.assertFalse(app.sync_flag.exists())
                self.assertFalse(app.repair_flag.exists())
                app.runtime.is_alive=Mock(return_value=True)
                app.runtime.healthy=Mock(side_effect=[TimeoutError(),True])
                app.runtime.port=9144
                with patch.object(app.runtime,"start") as start:
                    self.assertEqual(app.ensure_runtime(),9144)
                    start.assert_not_called()
            finally:app.close()
    def test_rebuild_if_remote_changed_during_conflict(self):
        old=Mock(base="a"*64)
        new=Mock(base="b"*64)
        row={"file":"file.py","id":"local","base":old.base}
        with patch.object(team,"fresh",side_effect=[old,new]) as fresh,patch.object(team.realign,"Sources"),patch.object(team,"stage",side_effect=[team.Conflict("outdated"),team.Conflict("still unresolved")]),patch.object(team,"tip",return_value=new.base),patch.object(team.time,"sleep"):
            with self.assertRaisesRegex(team.RevisionConflict,"still unresolved") as ctx:
                team.send(".",[row])
            self.assertEqual(ctx.exception.revision,new.base)
            self.assertEqual(fresh.call_count,2)
