from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
from kimho_pc import team,outbox,realign,intent
from kimho_pc.devtools import git,automatic_candidate

class Realignment(unittest.TestCase):
    def test_moved_file_function_and_consumers(self):
        with TemporaryDirectory() as d:
            root=Path(d);src=root/"seed";remote=root/"bare";remote.mkdir();src.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            git(src,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py"
            p=src/rel;p.parent.mkdir()
            p.write_bytes(b"# retain this important module description and existing unrelated logic\ndef calc(x):\n    return x*3\n\ndef other():\n    return 88\n")
            consumer=src/"kimho_pc/user.py"
            consumer.write_bytes(b"from .quality import calc as original\nvalue=original(3)\n")
            def publish():
                git(src,"add","-A")
                team.commit_source(src,"shared update")
                git(src,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+team.REF)
            publish()
            def route(repo,*args,**kw):
                if args[0] in {"ls-remote","fetch","push"}:
                    return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kw)
                return git(repo,*args,**kw)
            with patch.object(team,"git",side_effect=route):
                w=team.fresh(root)
                edit=automatic_candidate(w.root,rel,2,3,"def calc(x):\n    return x*4")
                row=outbox.save(root,w,edit)
                dest=p.with_name("metrics.py")
                p.rename(dest);dest.write_bytes(dest.read_bytes().replace(b"calc(",b"score("))
                publish()
                sha,changed=team.send(root,[row])
                self.assertTrue(changed)
                self.assertIn("def score(x):\n    return x*4",git(remote,"show",sha+":kimho_pc/metrics.py"))
                self.assertIn("from kimho_pc.metrics import score as original",git(remote,"show",sha+":kimho_pc/user.py"))
                self.assertEqual(len(git(remote,"diff","--name-only",sha+"^",sha).splitlines()),2)
                self.assertFalse(outbox.pending(root))

    def test_ambiguous(self):
        with TemporaryDirectory() as d:
            root=Path(d);git(root,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py"
            p=root/rel;p.parent.mkdir()
            old="def calc(x):\n    return x*3\n"
            p.write_bytes((old.replace("calc","one")+old.replace("calc","two")).encode())
            git(root,"add",".")
            with self.assertRaisesRegex(team.Conflict,"후보 2개"):
                realign.relocate(root,rel,old,old.replace("*3","*5"),realign.Sources(root),"a"*64)

    def test_renamed_import(self):
        with TemporaryDirectory() as d:
            root=Path(d);rel="kimho_pc/research.py";git(root,"init","--object-format=sha256",".")
            f=root/rel;f.parent.mkdir()
            f.write_bytes(b"from .quality import old, stay  # note\n")
            git(root,"add",".")
            realign.fix_imports(root,{rel},{("kimho_pc/quality.py","old","kimho_pc/quality.py","new")})
            self.assertEqual(f.read_bytes(),b"from .quality import new as old, stay  # note\n")

    def test_parameters(self):
        old="def calc(x):\n    return x*2\n"
        new=old.replace("*2","*3")
        live=old.replace("x","amount")
        self.assertEqual(realign.adapt_parameters(old,new,live),(live,live.replace("*2","*3")))
        self.assertIsNone(realign.adapt_parameters(old,new,live.replace("*2","*7")))

    def test_chat_commands(self):
        for phrase,kind in [("ＡＩ 엔진 가동률?","engine_status"),("엔진 복구해줘","recover_engine"),
                            ("전송 대기 목록 보여줘","queue_status"),("전체 병합 후 푸시","publish_queue"),
                            ("github 전체 소스 병합해서 푸쉬해줘","publish_queue"),("푸쉬 하지마","chat")]:
            self.assertEqual(intent.command(phrase,"auto",[])[0],kind,phrase)

    def test_queue_approval(self):
        from kimho_pc.web_app import BrowserApp,RequestError
        with TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                with patch.object(outbox,"pending",return_value=[dict(id="local",file="kimho_pc/quality.py",diff="a")]):
                    with self.assertRaises(RequestError) as ctx:app.action(dict(action="chat",prompt="전체 병합 후 푸시"))
                    self.assertEqual(ctx.exception.extra["consent"],"bundle")
                    self.assertEqual(len(ctx.exception.extra["token"]),64)
                    with self.assertRaisesRegex(RequestError,"오프라인"):app.action(dict(action="chat",prompt="전체 병합 후 푸시",offline=True))
            finally:app.close()
