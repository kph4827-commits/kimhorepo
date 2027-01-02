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

class OrderedSync(unittest.TestCase):
    def test_order_and_cycle(self):
        import hashlib
        with TemporaryDirectory() as d:
            rel="kimho_pc/quality.py"
            def record(n,before,after):
                row=dict(id=f"20270102-{n:08d}",file=rel,original_sha256=hashlib.sha256(before.encode()).hexdigest())
                path=outbox.path_for(d,row["id"])/rel
                path.parent.mkdir(parents=True)
                path.write_bytes(after.encode())
                return row
            a=record(1,"x=0","x=1")
            b=record(2,"x=1","x=2")
            c=record(3,"x=2","x=0")
            self.assertEqual(team.ordered_changes(d,[b,a]),[a,b])
            with self.assertRaises(team.Conflict):team.ordered_changes(d,[c,b,a])
    def test_new_revision_unblocks_complete_group(self):
        a=dict(id="1",base="a"*64,file="kimho_pc/quality.py",diff="a",sync_size=2,sync_group="both",blocked_at="b"*64,attempts=6,sync_index=0)
        b=dict(a,id="2",sync_index=1)
        for r in (a,b):r["sync_ticket"]=team.fingerprint(r)
        with patch.object(outbox,"pending",return_value=[b,a]):
            self.assertFalse(team.retry_rows(".","b"*64))
            self.assertEqual(team.retry_rows(".","c"*64),[a,b])
            b["diff"]="other"
            self.assertFalse(team.retry_rows(".","c"*64))
    def test_optimize_and_preview(self):
        with TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                for k in ("auto-develop","keep-hot","automatic-repair","direct-answers"):
                    app.action(dict(action=k,enabled=False))
                app.action(dict(action="chat",prompt="/인식 자체개선 최적화"))
                app.worker.join(5)
                self.assertFalse(app.auto_develop)
                app.action(dict(action="chat",prompt="자체개선 최적화"))
                s=app.state()
                for k in ("auto_develop","automatic_repair","keep_hot","direct_answers"):self.assertTrue(s[k])
                self.assertFalse(s["auto_sync"])
                self.assertFalse(s["auto_launch"])
            finally:app.close()
        for t in ("연속개션 전부","전체 연속개선","연속 개선 모두 실행"):
            self.assertEqual(intent.command(t,"auto",[]),intent.command("연속개선 전체","auto",[]))
        self.assertEqual(len(intent.command("깃허브 연속개선","auto",[])[1].splitlines()),2)
        for t in ("자체 개선 최적화하지마","자체 개선 최적화해도 돼?"):
            self.assertEqual(intent.command(t,"auto",[])[0],"chat")
    def test_busy_engine_reuse(self):
        from urllib.error import HTTPError
        with TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                exc=TransportError("busy")
                exc.__cause__=HTTPError("http://127.0.0.1",503,"busy",{},None)
                request=Mock(side_effect=[exc,"ok"])
                app.runtime.port=9998
                with patch.object(app,"responsive",return_value=True),patch.object(app,"ensure_runtime") as boot:
                    self.assertEqual(app.infer(request,{},9998),"ok")
                    boot.assert_not_called()
                    self.assertEqual(request.call_count,2)
            finally:app.close()
    def test_push_reversed_dependent_patches(self):
        from kimho_pc.devtools import workspace_from_base
        with TemporaryDirectory() as d:
            root=Path(d)
            remote=root/"remote";remote.mkdir()
            seed=root/"seed";seed.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            git(seed,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py"
            src=seed/rel;src.parent.mkdir()
            src.write_bytes(b"def result():\n    return 1\n")
            git(seed,"add",".")
            git(seed,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-m","base")
            git(seed,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+team.REF)
            def redirect(repo,*args,**kwargs):
                if args[0] not in ("fetch","ls-remote","push"):return git(repo,*args,**kwargs)
                return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kwargs)
            with patch.object(team,"git",side_effect=redirect):
                w=team.fresh(root)
                first=outbox.save(root,w,automatic_candidate(w.root,rel,1,2,"def result():\n    return 2"),automatic=True)
                repo=team.managed_repo(root)
                w=workspace_from_base(repo,root/"dev-worktrees",first["sha"])
                second=outbox.save(root,w,automatic_candidate(w.root,rel,1,2,"def result():\n    return 3"),automatic=True)
                revision,pushed=team.send(root,[second,first])
                self.assertTrue(pushed)
                self.assertEqual(git(remote,"rev-parse",team.REF),revision)
                self.assertEqual(git(remote,"show",revision+":"+rel),"def result():\n    return 3")
                self.assertFalse(outbox.pending(root))
    def test_crash_after_push_then_upstream_edit(self):
        with TemporaryDirectory() as d:
            root=Path(d);remote=root/"remote";remote.mkdir();seed=root/"seed";seed.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            git(seed,"init","--object-format=sha256",".")
            rel="kimho_pc/quality.py";src=seed/rel;src.parent.mkdir()
            src.write_bytes(b"def result():\n    return 1\n")
            def publish():
                git(seed,"add",".")
                git(seed,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-m","revision")
                git(seed,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+team.REF)
            publish()
            pushes=[]
            def redirect(repo,*args,**kwargs):
                if args[0] not in ("fetch","ls-remote","push"):return git(repo,*args,**kwargs)
                if args[0]=="push":pushes.append(args)
                return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kwargs)
            with patch.object(team,"git",side_effect=redirect):
                w=team.fresh(root)
                row=outbox.save(root,w,automatic_candidate(w.root,rel,1,2,"def result():\n    return 2"),automatic=True)
                with patch.object(team,"mark_sent",side_effect=OSError("power loss after push")):
                    with self.assertRaises(OSError):team.send(root,[row])
                pending=outbox.pending(root)
                pushed=pending[0]["publish_candidate"]
                self.assertEqual(git(remote,"rev-parse",team.REF),pushed)
                git(seed,"-c","protocol.file.allow=always","fetch",str(remote),team.REF)
                git(seed,"merge","--ff-only","FETCH_HEAD")
                src.write_bytes(b"def result():\n    return 9\n")
                publish()
                head=git(remote,"rev-parse",team.REF)
                self.assertEqual(team.send(root,pending),(head,False))
                self.assertEqual(len(pushes),1)
                self.assertEqual(git(remote,"show",team.REF+":"+rel),"def result():\n    return 9")
                self.assertEqual(outbox.sent_history(root)[0]["sha"],pushed)
                self.assertFalse(outbox.pending(root))
    def test_partial_receipt_group_can_resume(self):
        with TemporaryDirectory() as d:
            for i,state in enumerate(("sent","patch")):
                row=dict(id=f"20270102-{i:08d}",file="kimho_pc/quality.py",state=state,base="c"*64,diff="change",sync_group="group",sync_size=2,sync_index=i)
                row["sync_ticket"]=team.fingerprint(row)
                folder=outbox.path_for(d,row["id"]);folder.mkdir(parents=True)
                outbox.persist(folder,row)
            self.assertEqual(len(team.retry_rows(d,"a"*64)),1)
