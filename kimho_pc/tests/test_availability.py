import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
from kimho_pc import intent,team,quality
from kimho_pc.web_app import BrowserApp
from kimho_pc.inference import TransportError
from kimho_pc.shared import SharedChat

class Availability(unittest.TestCase):
    def test_literal_merge(self):
        base='def f(): return ("한국", 10, 20)\n'
        a=base.replace("10","11")
        b=base.replace("20","22")
        self.assertEqual(team.combine(a,base,b),a.replace("20","22"))
        for conflict in (base.replace("10","12"),b.rstrip()+" # new\n"):
            with self.assertRaises(team.Conflict):team.combine(a,base,conflict)

    def test_recognition(self):
        for text,kind in [("쳇팅 인식 좀 개선해줘","develop"),("깃헙 푸쉬 상태 확인해줘","github_status"),
                          ("채팅 개선하지 말아줘","chat"),("기능개선 할 수 있나요?","chat"),("AI엔진 상태 확인해줘","engine_status")]:
            self.assertEqual(intent.command(text,"auto",[])[0],kind,text)
        old="PC 프로그램 대용량 기능개선 또 시작해줘"
        follow=intent.command("한번 더 실행해줘","auto",[dict(role="user",content=old),dict(role="assistant",content="완료")])
        self.assertEqual(follow,("develop","\n".join(intent.BULK)))
        self.assertTrue(quality.repeated_answer("네, 셀팅 기능 개선할 수 있습니다."))

    def app(self,relay=None):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        app=BrowserApp(d.name,shared=SharedChat(relay))
        self.addCleanup(app.close)
        return app

    def test_offline_health(self):
        app=self.app()
        with patch.object(app.runtime,"start") as start:
            app.tick_engine()
            start.assert_not_called()
            app.action(dict(action="chat",prompt="AI 엔진 상태"))
            app.worker.join(4)
            self.assertIn("연결 대기",app.shared.snapshot()[-1]["content"])
            start.assert_not_called()
            app.runtime.is_alive=Mock(return_value=True)
            app.runtime.healthy=Mock(return_value=False)
            app.next_health=0
            app.tick_engine();app.monitor.join(4)
            self.assertEqual(start.call_args.kwargs,{"offline":True})
            self.assertEqual(app.restarts,1)
            app.action(dict(action="keep-hot",enabled=False))
            app.tick_engine()
            self.assertEqual(start.call_count,1)

    def test_transport_retry_once(self):
        relay=Mock(side_effect=[TransportError("timeout"),{"choices":[{"message":{"content":"복구 완료"}}]}])
        app=self.app(relay)
        app.runtime.port=2000
        app.runtime.is_alive=app.runtime.healthy=Mock(return_value=True)
        with patch.object(app.runtime,"start",return_value=2001) as start:
            app.action(dict(action="chat",prompt="안녕하세요"))
            app.worker.join(5)
            self.assertEqual(start.call_count,1)
            self.assertTrue(start.call_args.kwargs["offline"])
            self.assertEqual(len(app.shared.snapshot()),2)
            self.assertEqual(relay.call_count,2)
            self.assertEqual(app.shared.snapshot()[-1]["content"],"복구 완료")

    def test_push_race_before_and_after(self):
        from pathlib import Path
        from kimho_pc.devtools import git,automatic_candidate
        from kimho_pc import outbox
        with TemporaryDirectory() as d:
            root=Path(d)
            seed=root/"other";remote=root/"remote"
            seed.mkdir();remote.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            git(seed,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py"
            src=seed/rel;src.parent.mkdir()
            src.write_bytes(b"def settings():\n    return (10, 20)\n")
            def other(label):
                git(seed,"add",".")
                git(seed,"-c","user.name=PC","-c","user.email=pc@example.invalid","commit","-m",label)
                git(seed,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+team.REF)
            other("base")
            pushes=[]
            def send(repo,*args,**kw):
                if args[0] not in ("fetch","push","ls-remote"):return git(repo,*args,**kw)
                if args[0]=="push":
                    pushes.append(args)
                    if len(pushes)==1:
                        src.write_bytes(b"def settings():\n    return (11, 20)\n")
                        other("concurrent")
                result=git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kw)
                if args[0]=="push" and len(pushes)==2:
                    git(seed,"-c","protocol.file.allow=always","fetch",str(remote),team.REF)
                    git(seed,"merge","--ff-only","FETCH_HEAD")
                    (seed/"later.txt").write_bytes(b"another client\n")
                    other("later")
                return result
            with patch.object(team,"git",side_effect=send):
                w=team.fresh(root)
                edit=automatic_candidate(w.root,rel,1,2,"def settings():\n    return (10, 22)")
                row=outbox.save(root,w,edit,automatic=True)
                rev,changed=team.send(root,[row])
                self.assertTrue(changed)
                self.assertEqual(len(pushes),2)
                self.assertEqual(rev,git(remote,"rev-parse",team.REF+"~1"))
                self.assertIn("(11, 22)",git(remote,"show",team.REF+":"+rel))
