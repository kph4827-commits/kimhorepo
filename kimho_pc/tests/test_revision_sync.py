import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch,Mock
from kimho_pc import team,realign,outbox,intent
from kimho_pc.inference import TransportError
from kimho_pc.web_app import BrowserApp
from kimho_pc.devtools import git,automatic_candidate

class SyncTests(unittest.TestCase):
    def test_consumer_preserves_multiline_import(self):
        src="from .old import (\n    run,  # keep this\n    other as alt,\n)\nprint(run())\n"
        data=realign.import_plan(src,"kimho_pc/main.py",{"kimho_pc.old":"kimho_pc.new"},
                                 {("kimho_pc.old","run"):("kimho_pc.new","execute")})
        self.assertEqual(data.decode(),src.replace(".old","kimho_pc.new").replace("    run,","    execute as run,"))

    def test_qualified_alias(self):
        src='from . import old as api\nprint("가",api.run())\n'
        data=realign.import_plan(src,"kimho_pc/main.py",{"kimho_pc.old":"kimho_pc.new"},
                                 {("kimho_pc.old","run"):("kimho_pc.new","execute")})
        self.assertEqual(data.decode(),src.replace("old as","new as").replace("api.run","api.execute"))
        with self.assertRaisesRegex(ValueError,"별칭"):
            realign.import_plan(src+"def f(api):return api.run()\n","kimho_pc/main.py",{"kimho_pc.old":"kimho_pc.new"},
                                 {("kimho_pc.old","run"):("kimho_pc.new","execute")})

    def test_moved_file_concurrent_edit(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"src";remote=root/"bare";src.mkdir();remote.mkdir()
            git(remote,"init","--bare","--object-format=sha256",".")
            git(src,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py"
            path=src/rel;path.parent.mkdir()
            path.write_bytes(b"def settings():\n    return (10, 20)\n\ndef unrelated():\n    return 'unchanged shared implementation'\n")
            caller=path.with_name("caller.py")
            caller.write_bytes(b"from .quality import (\n    settings,  # keep\n    unrelated,\n)\n")
            def publish():
                git(src,"add","-A");team.commit_source(src,"new source")
                git(src,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+team.REF)
            def redirect(repo,*args,**kwargs):
                if args[0] in ("push","fetch","ls-remote"):
                    return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kwargs)
                return git(repo,*args,**kwargs)
            publish()
            with patch.object(team,"git",side_effect=redirect):
                w=team.fresh(root)
                edit=automatic_candidate(w.root,rel,1,2,"def settings():\n    return (10, 22)")
                row=outbox.save(root,w,edit)
                new=path.with_name("reorganized.py")
                path.rename(new);new.write_bytes(new.read_bytes().replace(b"10,",b"11,"))
                publish()
                sha,pushed=team.send(root,[row])
                self.assertTrue(pushed)
                self.assertIn("(11, 22)",git(remote,"show",sha+":kimho_pc/reorganized.py"))
                self.assertIn("from kimho_pc.reorganized import (",git(remote,"show",sha+":kimho_pc/caller.py"))
                self.assertFalse(outbox.pending(root))

    def test_retry_only_changed_revision_and_intact_group(self):
        first=dict(id="1",base="c"*64,file="kimho_pc/quality.py",diff="edit",sync_size=2,sync_group="both",blocked_at="a"*64)
        first["sync_ticket"]=team.fingerprint(first)
        other=dict(first,id="2")
        with patch.object(outbox,"pending",return_value=[first,other]):
            self.assertFalse(team.retry_rows(".", "a"*64))
            self.assertFalse(team.retry_rows("."))
            self.assertEqual(team.retry_rows(".", "b"*64),[first,other])
            other["diff"]="tampered"
            self.assertFalse(team.retry_rows(".", "b"*64))

class Commands(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.app=BrowserApp(Path(tmp.name));self.addCleanup(self.app.close)
    def test_development_recovery(self):
        app=self.app
        app.runtime.is_alive=Mock(return_value=False)
        with patch("kimho_pc.web_app.local_chat",side_effect=[TransportError("timeout"),"ok"]) as relay,patch.object(app,"ensure_runtime",return_value=4321) as restart:
            self.assertEqual(app.code_relay({"messages":[]},1234),"ok")
            restart.assert_called_once_with(offline=True,force=True)
            self.assertEqual([c.args[1] for c in relay.call_args_list],[1234,4321])
        with patch("kimho_pc.web_app.local_chat",side_effect=TransportError("down")) as relay,patch.object(app,"ensure_runtime",return_value=4321):
            with self.assertRaises(TransportError):app.code_relay({},1234)
            self.assertEqual(relay.call_count,2)

    def test_select_preview(self):
        app=self.app
        for text in ("① 채팅 인식 개선 ② AI 엔진 가동률 올려줘","- 채팅 인식 개선\n- AI 엔진 가동률 올려줘"):
            app.action(dict(action="chat",prompt="/인식 "+text))
            app.worker.join(3)
            h=app.shared.snapshot()
            kind,goal=intent.command("미리보기 2번만 실행해줘","auto",h)
            self.assertEqual(kind,"develop")
            self.assertNotIn("채팅 인식",goal)
            self.assertIn("AI 엔진",goal)
            self.assertEqual(intent.command("미리보기 1,2번 실행","auto",h)[1].count("\n"),1)
            self.assertEqual(intent.command("미리보기 3번 실행","auto",h)[0],"selection_error")
            self.assertEqual(intent.command("미리보기 2번 실행하지마","auto",h)[0],"chat")
            self.assertEqual(intent.command("‘채팅 인식 개선’ 문구를 고쳐줘","auto",h)[0],"chat")
