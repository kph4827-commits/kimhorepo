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
            other="scripts/verify_mp4.py"
            (seed/other).parent.mkdir()
            (seed/other).write_bytes(b"def c():\n    return 1\n")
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
                    self.assertEqual(git(remote,"log","-1","--format=%an",team.REF),"Kimho AI PC")
                src=git(remote,"show",team.REF+":"+rel)
                self.assertIn("return 3",src);self.assertIn("return 4",src)
                with self.assertRaises(team.Conflict):team.send(root/"2",[rows[2]])
                self.assertEqual(len(outbox.pending(root/"2")),1)
                self.assertEqual(team.send(root/"3",[rows[3]]),(sha,False))
                client=root/"2"
                w=team.fresh(client)
                edit=automatic_candidate(w.root,other,1,2,"def c():\n    return 9")
                extra=outbox.save(client,w,edit,automatic=True)
                head=git(remote,"rev-parse",team.REF)
                report=team.preview_merge(client,[rows[2],extra])
                self.assertIn("확인 필요 · "+rel,report)
                self.assertIn("적용 가능 · "+other,report)
                self.assertEqual(head,git(remote,"rev-parse",team.REF))
                self.assertEqual(len(outbox.pending(client)),2)
                _,changed=team.send(client,[rows[2],extra],repair=Mock(side_effect=RuntimeError("model offline")),isolate=True)
                self.assertTrue(changed)
                self.assertEqual([x["file"] for x in outbox.pending(client)],[rel])
                self.assertEqual(git(remote,"show",team.REF+":"+rel),src)
                self.assertIn("return 9",git(remote,"show",team.REF+":"+other))

    def test_indent_math(self):
        with TemporaryDirectory() as d:
            root=Path(d);rel="video_engine/storyboard.py"
            path=root/rel;path.parent.mkdir()
            old="class Story:\n    def check(self, x):\n        return x\n    def next(self):\n        return 1\n"
            path.write_bytes(old.encode())
            fixed=automatic_candidate(root,rel,2,3,"def check(self, x):\n    return math.isfinite(x)")
            self.assertIn("        import math",fixed.result)
            self.assertTrue(fixed.result.endswith("    def next(self):\n        return 1\n"))
            with self.assertRaises(ValueError):automatic_candidate(root,rel,2,3,"def check(self, x):\n    return missing(x)")
    def test_merge_details(self):
        from kimho_pc import error_log
        exc=RuntimeError("Git [push] 종료 코드 128: failure token=secretcode")
        self.assertNotIn("secretcode",outbox.detail(exc))
        self.assertIn("128",outbox.detail(exc))
        self.assertEqual(error_log.classify(exc),"git-push")
    def test_local_preimage(self):
        from kimho_pc import align
        import hashlib
        with TemporaryDirectory() as d:
            saved=Path(d)/"original.txt"
            saved.write_bytes(b"prior edit")
            row=dict(original_sha256=hashlib.sha256(saved.read_bytes()).hexdigest())
            self.assertEqual(align.original(Path(d),row,"next edit",lambda:"base"),"prior edit")
            saved.write_bytes(b"tampered")
            with self.assertRaises(ValueError):align.original(Path(d),row,"next edit",lambda:"base")
    def test_high_context_fallback(self):
        engine=LocalRuntime(Path("."));engine.profile="quality";engine.quality_context=32768
        with patch.object(engine,"prepare",return_value=("exe","gguf")),patch.object(engine,"_boot",side_effect=[TimeoutError(),9999]) as boot:
            self.assertEqual(engine.start(Mock()),9999)
            self.assertEqual([x.args[-2:] for x in boot.call_args_list],[(32768,600),(4096,480)])
            self.assertEqual(engine.active_profile,"quality")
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

    def test_verified_fast_fallback(self):
        from kimho_pc.runtime import MODELS
        with TemporaryDirectory() as d:
            engine=LocalRuntime(Path(d));engine.profile="quality"
            with patch.object(engine,"prepare",return_value=("exe","quality")),patch("kimho_pc.runtime.valid",return_value=True),patch.object(engine,"_boot",side_effect=[TimeoutError(),1234]) as boot:
                self.assertEqual(engine.start(Mock()),1234)
                self.assertEqual(boot.call_args.args[1],Path(d)/MODELS["fast"][0])
                self.assertEqual((engine.active_profile,engine.profile),("fast","quality"))

    def test_publish_all_bound_to_snapshot(self):
        with TemporaryDirectory() as d:
            root=Path(d);app=BrowserApp(root)
            self.addCleanup(app.close)
            key="20270101-01234567";folder=outbox.path_for(root,key);folder.mkdir(parents=True)
            row=dict(state="patch",id=key,file="kimho_pc/quality.py",base="a"*64,diff="old")
            outbox.persist(folder,row)
            app.saved_changes=[row]
            w=Mock(branch="kimho-pc-improve/20270101-00001000",base="b"*64)
            e=Mock(relative="scripts/verify_mp4.py",diff="new")
            app.activate((w,e,"test"))
            token=app.state()["bundle"]["token"]
            with self.assertRaises(RequestError):app.action(dict(action="publish-all",token=token))
            with self.assertRaises(RequestError):app.action(dict(action="publish-all",confirmed=True,token="stale"))
            with patch.object(outbox,"save",return_value=dict(id="new")) as save,patch.object(app,"integrate",return_value="ok") as send,patch("kimho_pc.review_cache.forget"):
                app.action(dict(action="publish-all",confirmed=True,token=token))
                app.worker.join(5)
                save.assert_called_once()
                self.assertEqual([x["id"] for x in send.call_args.args[0]],[key,"new"])
                self.assertIsNone(app.approval)
                self.assertFalse(app.busy)

    def test_reject_bypassed_callback(self):
        with TemporaryDirectory() as d:
            rel="kimho_pc/research.py";p=Path(d)/rel;p.parent.mkdir()
            p.write_bytes(b"def search(q, provider=default):\n    return provider(q)\n")
            with self.assertRaisesRegex(ValueError,"provider"):
                automatic_candidate(Path(d),rel,1,2,"def search(q, provider=default):\n    return default(q)")

    def test_missing_module_reference(self):
        from kimho_pc.devtools import check_globals
        original="from math import isfinite\ndef ok(t): return isfinite(t)\n"
        with self.assertRaisesRegex(ValueError,"math"):
            check_globals(original,original.replace("return isfinite","return math.isfinite"),"test.py")
        check_globals(original,"import math\ndef ok(t): return math.isfinite(t)\n","test.py")

    def test_shot_time(self):
        from video_engine.storyboard import Shot,shot_at
        s=Shot("one",2)
        self.assertEqual(shot_at([s],1),(s,1))
        for t in (-1,float("inf"),float("nan")):
            with self.assertRaises(ValueError):shot_at([s],t)

    def test_targeted_message(self):
        from kimho_pc.chat_development import message_patch
        from kimho_pc.research import plan_for,pick_target
        from kimho_pc.devtools import read_source,selection
        root=Path(__file__).resolve().parents[2]
        goal="스토리 시간 검증: ValueError 메시지 'Negative or non-finite time' → 'Time must be finite and nonnegative'"
        rel,a,b=pick_target(root,plan_for(goal))
        src=selection(read_source(root,rel),a,b)
        change=message_patch(goal,src)
        self.assertIn("Time must be finite and nonnegative",change)
        automatic_candidate(root,rel,a,b,change)
        with self.assertRaises(ValueError):message_patch(goal,change)

    def test_source_repair_preserves_concurrent_change(self):
        with TemporaryDirectory() as d:
            root=Path(d);rel="kimho_pc/quality.py";path=root/rel;path.parent.mkdir()
            old="def f(x):\n    return x\n"
            new="def f(x):\n    return x+2\n"
            live="def f(x):\n    x = abs(x)\n    return x+1\n"
            path.write_bytes(live.encode())
            with self.assertRaises(team.Conflict):
                team.reconcile(root,rel,old,new,live,lambda *_:new)
            fixed,rebuilt=team.reconcile(root,rel,old,new,live,lambda *_:live.replace("return x+1","x += 2\n    return x+1"))
            self.assertTrue(rebuilt)
            self.assertIn("abs(x)",fixed)
            self.assertIn("x += 2",fixed)
            self.assertEqual(path.read_bytes(),live.encode())

    def test_syntax_repair_and_contract(self):
        with TemporaryDirectory() as d:
            root=Path(d);rel="kimho_pc/quality.py";path=root/rel;path.parent.mkdir()
            old="def calc(x):\n    return x\n"
            path.write_bytes(old.encode())
            for bad in ("return missing(x)","return x+"):
                fixed,rebuilt=team.reconcile(root,rel,old,old.replace("return x",bad),old,lambda *_:"def calc(x):\n    return x+1")
                self.assertTrue(rebuilt)
                self.assertIn("return x+1",fixed)
            with self.assertRaises(ValueError):
                team.reconcile(root,rel,old,old.replace("return x","return x+"),old,lambda *_:"def calc(y):\n    return y+1")

    def test_static_project_check_without_execution(self):
        with TemporaryDirectory() as d:
            root=Path(d);git(root,"init","--object-format=sha256",".")
            (root/"m.py").write_text("def actual(): pass\nraise RuntimeError()\n")
            (root/"use.py").write_text("from m import actual\n")
            git(root,"add",".")
            self.assertEqual(team.project_check(root),2)
            with self.assertRaises(team.Conflict):team.project_check(root,("use.py","from m import gone\n"))
            with self.assertRaises(team.Conflict):team.project_check(root,("m.py","def x(\n"))

    def test_model_capacity_and_repair_consent(self):
        from kimho_pc.runtime import check_capacity,MODELS,BOOT_LIMITS
        self.assertEqual(MODELS["max"][2],19762149024)
        self.assertEqual(MODELS["large"][2],5027783488)
        self.assertEqual(set(MODELS),set(BOOT_LIMITS))
        with TemporaryDirectory() as d:
            root=Path(d)
            with patch("kimho_pc.runtime.available_ram",return_value=4*2**30):
                with self.assertRaises(RuntimeError):check_capacity(root,"max")
            with patch("kimho_pc.runtime.available_ram",return_value=32*2**30),patch("kimho_pc.runtime.shutil.disk_usage",return_value=Mock(free=32*2**30)):
                check_capacity(root,"max")
            app=BrowserApp(root)
            with self.assertRaises(RequestError):app.action(dict(action="repair",enabled=True))
            app.action(dict(action="repair",enabled=True,confirmed=True))
            self.assertTrue(app.state()["repair"])
            app.close()
