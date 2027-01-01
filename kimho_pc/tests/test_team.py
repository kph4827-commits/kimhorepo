from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,Mock
import unittest
from kimho_pc import team,handoff,outbox
from kimho_pc.devtools import git,ORIGIN,BASE_REF,automatic_candidate
from kimho_pc.runtime import LocalRuntime
from kimho_pc.web_app import BrowserApp,RequestError

class TeamTests(unittest.TestCase):
    def test_merge(self):
        self.assertEqual(team.combine("A\nb\nc\nd\n","a\nb\nc\nd\n","a\nb\nc\nD\n"),"A\nb\nc\nD\n")
        with self.assertRaises(team.Conflict):team.combine("B\n","A\n","C\n")

    def test_two_clients_and_duplicate(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);remote=root/"remote";remote.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            seed=root/"seed";seed.mkdir()
            git(seed,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py";file=seed/rel;file.parent.mkdir()
            file.write_bytes(b"def a():\n    return 1\n\n\ndef b():\n    return 2\n")
            git(seed,"add",".");git(seed,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","seed")
            git(seed,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+BASE_REF)
            def fake(repo,*args,**kw):
                if args[0] in ("fetch","push","ls-remote"):
                    return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kw)
                return git(repo,*args,**kw)
            with patch.object(team,"git",side_effect=fake):
                rows=[]
                for i,(name,line,n) in enumerate([("a",1,3),("b",5,4),("a",1,5),("b",5,4)]):
                    base=root/str(i);base.mkdir()
                    w=team.fresh(base)
                    edit=automatic_candidate(w.root,rel,line,line+1,f"def {name}():\n    return {n}")
                    rows.append(outbox.save(base,w,edit,automatic=True))
                    self.assertEqual(rows[-1]["state"],"commit")
                for i in (0,1):
                    sha,changed=team.send(root/str(i),[rows[i]])
                    self.assertTrue(changed)
                    self.assertEqual(sha,git(remote,"rev-parse",team.REF))
                src=git(remote,"show",team.REF+":"+rel)
                self.assertIn("return 3",src);self.assertIn("return 4",src)
                with self.assertRaises(team.Conflict):team.send(root/"2",[rows[2]])
                self.assertEqual(len(outbox.pending(root/"2")),1)
                self.assertEqual(team.send(root/"3",[rows[3]]),(sha,False))

    def test_flags(self):
        with TemporaryDirectory() as tmp:
            app=BrowserApp(Path(tmp))
            try:
                self.assertFalse(app.state()["auto_sync"])
                with self.assertRaises(RequestError):app.action(dict(action="auto-sync",enabled=True))
                for flag in ["auto-sync","auto-launch"]:app.action(dict(action=flag,enabled=True,confirmed=True))
                app.action(dict(action="auto-sync",enabled=False))
                self.assertFalse(app.state()["auto_launch"])
            finally:app.close()

    def test_4b(self):
        engine=LocalRuntime(Path("."));engine.profile="quality"
        with patch.object(engine,"prepare",return_value=("exe","gguf")),patch.object(engine,"_boot",side_effect=[TimeoutError(),9999]) as boot:
            self.assertEqual(engine.start(Mock()),9999)
            self.assertEqual([x.args[-2:] for x in boot.call_args_list],[(4096,360),(2048,240)])

    def test_build(self):
        sha="a"*64;tag="kimho-build-"+sha
        job=dict(head_sha=sha,head_branch="kimho-pc-sync/live",event="push",path=".github/workflows/kimho-pc-build.yml",status="completed",conclusion="success")
        url=f"https://github.com/{handoff.REPO}/releases/download/{tag}/Kimho_AI_PC.exe"
        asset=dict(state="uploaded",browser_download_url=url,size=100,digest="sha256:"+"b"*64)
        release=dict(target_commitish=sha,tag_name=tag,draft=False,assets=[asset])
        def get(path):return release if path.startswith("releases") else dict(workflow_runs=[job])
        self.assertEqual(handoff.artifact(sha,get),(url,100,"b"*64))
        release["target_commitish"]="c"*64
        with self.assertRaises(ValueError):handoff.artifact(sha,get)
        job["conclusion"]="failure"
        with self.assertRaises(ValueError):handoff.artifact(sha,get)
        job["head_sha"]="d"*64
        self.assertIsNone(handoff.artifact(sha,get))
