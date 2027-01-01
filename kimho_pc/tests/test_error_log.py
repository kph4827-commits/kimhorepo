from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,time,unittest
from kimho_pc import error_log as log
from kimho_pc.devtools import git
from kimho_pc.web_app import BrowserApp,RequestError

class LogTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def test_public_fields_only(self):
        raw=r"WinError 183 C:\Users\somebody\secret ghp_fake_token private prompt"
        event=log.record(self.root,"0.2.9","engine",RuntimeError(raw))
        self.assertEqual(event["code"],"folder-exists")
        self.assertEqual(set(event),{"id","area","code","utc","version"})
        self.assertNotIn("secret",json.dumps(event))
        path=self.root/"error-queue"/(event["id"]+".json")
        event["raw"]=raw;path.write_text(json.dumps(event))
        self.assertFalse(log.pending(self.root))
    def test_github_isolated_two_syncs(self):
        remote=self.root/"test.git";remote.mkdir()
        git(remote,"init","--bare","--object-format=sha256",".")
        def sandbox(repo,*args,**kw):
            args=list(args)
            if args[0] in ("fetch","push","ls-remote"):
                args[args.index("origin")]=str(remote)
                return git(repo,"-c","protocol.file.allow=always",*args,**kw)
            return git(repo,*args,**kw)
        with patch.object(log,"git",side_effect=sandbox):
            for i in (1,2):
                event=log.record(self.root,"0.2.9","github-read",RuntimeError("fatal: not a git repository"))
                n,sha=log.send(self.root)
                self.assertEqual(n,1)
                self.assertEqual(git(remote,"rev-parse",log.REF),sha)
                files=git(remote,"ls-tree","-r","--name-only",log.REF).splitlines()
                self.assertEqual(len(files),i)
                self.assertTrue(all(f.startswith("logs/pc/") for f in files))
                self.assertEqual(json.loads(git(remote,"show",sha+":logs/pc/"+event["id"]+".json")),event)
                self.assertFalse(log.pending(self.root))
    def test_queue_retry_no_public_by_default(self):
        j=log.Journal(self.root,"0.2.9");j.capture("chat",RuntimeError("401"))
        with patch.object(log,"send",side_effect=RuntimeError("network")) as fn:
            j.tick();fn.assert_not_called()
            j.enable(True);j.tick()
            for _ in range(200):
                if not j.running:break
                time.sleep(.01)
            j.tick();fn.assert_called_once()
        j=log.Journal(self.root,"0.2.9")
        self.assertTrue(j.enabled);self.assertEqual(j.state()["count"],1)
        j.enable(False);self.assertFalse(j.enabled)
    def test_real_worker_failure(self):
        app=BrowserApp(self.root);self.addCleanup(app.close)
        with patch.object(app,"ensure_runtime",side_effect=RuntimeError("WinError 183 llama-b13638.tmp private-path")):
            app.action(dict(action="chat",mode="chat",prompt="secret question",download=True))
            app.worker.join(4)
        j=app.state()["journal"]
        self.assertEqual(j["events"][0]["area"],"engine")
        self.assertNotIn("private",json.dumps(j));self.assertNotIn("secret",json.dumps(j))
        with self.assertRaises(RequestError):app.action(dict(action="send-errors"))
